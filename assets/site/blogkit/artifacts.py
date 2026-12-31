"""原稿を GitHub ではなく Cloudflare Artifacts に置くための道具（実験的）。git と npx（Node.js）を使う。先に requirements.txt の部品を入れておく。

    python -m blogkit.artifacts create my-blog         置き場所を作って、このブログとつなぐ / make the repository and connect this blog to it
    python -m blogkit.artifacts fetch                  置き場所の新しい状態を取ってくる / get the latest state
    python -m blogkit.artifacts save                   いまのブランチを預ける（公開はしない） / store the current branch without publishing
    python -m blogkit.artifacts publish                公開したときの違いを見せる（まだ送らない） / show what publishing would change; sends nothing
    python -m blogkit.artifacts publish --ok 1a2b3c4   運営者が了承したコミットを公開する / publish the commit the owner approved
    python -m blogkit.artifacts clone my-blog 写す場所  別のパソコンやAIで続きをする / continue on another computer or with another AI

Cloudflare には Wrangler のログイン（または CLOUDFLARE_API_TOKEN）で入る。git に渡す鍵は、動かすたびに10分だけのものを作り、どこにも残さない。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import BlogError
from .say import say, use_blog

ROOT = Path(__file__).resolve().parent.parent
WRANGLER = "wrangler@4.177.0"
NAMESPACE = "default"
REMOTE = re.compile(r"https://([0-9a-f]{32})\.(?:[\w-]+\.)?artifacts\.cloudflare\.net/git/([\w.-]+)/([\w.-]+?)(?:\.git)?/?")
KEY_SECONDS = 600
FREE_MB, WARN_MB = 32, 24                                     # 無料で1つの置き場所に入る量と、知らせ始める量


def wrangler(*args: str, account: str = "") -> dict:
    npx = shutil.which("npx")
    if not npx:
        raise BlogError([say("npx がありません。Node.js を入れてください", "npx was not found. Install Node.js")])
    env = {**os.environ, "NO_COLOR": "1", **({"CLOUDFLARE_ACCOUNT_ID": account} if account else {})}
    got = subprocess.run([npx, "--yes", WRANGLER, "artifacts", "repos", *args, "--namespace", NAMESPACE, "--json"], cwd=ROOT, env=env,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if got.returncode:
        raise BlogError([say("Cloudflare に断られました。ログインがまだなら `npx wrangler login`（ブラウザーを開けない所では `--device` を付ける）を動かしてください。前からログインしているなら、Artifacts の権限を足すために、もう一度ログインが要ることがあります。アカウントがいくつかあるなら、環境変数 CLOUDFLARE_ACCOUNT_ID で選びます：",
                             "Cloudflare refused. If you are not logged in, run `npx wrangler login` (add `--device` where no browser can open). If you logged in some time ago, you may have to log in again to add the Artifacts permission. If you have several accounts, choose one with the CLOUDFLARE_ACCOUNT_ID environment variable: ")
                         + (got.stderr + got.stdout).strip()[-1500:]])
    try:
        return json.loads(got.stdout[got.stdout.index("{"):])
    except ValueError:                                        # 中身は出さない。鍵が入っているかもしれない
        raise BlogError([say("Wrangler の返事を読めませんでした", "Could not read the answer from Wrangler")]) from None


def git(*args: str, env: dict | None = None, cwd: Path | None = None) -> str:
    got = subprocess.run(["git", *args], cwd=cwd or ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if got.returncode:
        raise BlogError([f"git {args[0]}: " + (got.stderr.strip() or got.stdout.strip())[-1500:]])
    return got.stdout.strip()


def has(ref: str) -> bool:
    return subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0


def parts(remote: str) -> tuple[str, str]:
    """置き場所の住所から、アカウントと名前を取り出す。ほかの住所には、鍵を作らない。"""
    m = REMOTE.fullmatch(remote)
    if not m or m[2] != NAMESPACE:
        raise BlogError([say(f"origin が Cloudflare Artifacts ではありません（{remote}）", f"origin is not Cloudflare Artifacts ({remote})")])
    return m[1], m[3]


def with_key(remote: str, scope: str) -> dict:
    """10分だけの鍵を、環境変数で git に渡す。設定・命令の文・住所には書かない。"""
    account, name = parts(remote)
    key = wrangler("issue-token", name, "--scope", scope, "--ttl", str(KEY_SECONDS), account=account)["plaintext"]
    settings = [(f"http.{remote}.extraHeader", f"Authorization: Bearer {key}"), ("credential.helper", "")]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": str(len(settings))}
    for i, (k, v) in enumerate(settings):
        env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"] = k, v
    return env


def origin() -> str:
    # config を直に読む。remote get-url は、書き換えの設定（insteadOf）があると別の住所を返す
    got = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=ROOT, capture_output=True, text=True)
    if got.returncode:
        raise BlogError([say("置き場所につながっていません。先に create を動かしてください", "This blog has no repository yet. Run create first")])
    return got.stdout.strip()


def clean() -> None:
    if git("status", "--porcelain"):
        raise BlogError([say("コミットしていない変更があります。コミットしてから、もう一度動かしてください", "There are uncommitted changes. Commit them and run this again")])


def fetch() -> None:
    remote = origin()
    git("fetch", "--prune", "origin", env=with_key(remote, "read"))


def create(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]*", name, re.ASCII):
        raise BlogError([say("置き場所の名前は、英数字で始め、英数字・ハイフン・_・. だけにしてください", "Start the repository name with a letter or digit and use only letters, digits, hyphens, _ and .")])
    if not (ROOT / ".git").exists():
        git("init", "-q", "-b", "main")
    if subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=ROOT, capture_output=True).returncode == 0:
        raise BlogError([say("このブログには、もう origin があります。何もしていません", "This blog already has an origin. Nothing was done")])
    remote = wrangler("create", name, "--default-branch", "main")["remote"]
    git("remote", "add", "origin", remote)
    return say(f"Cloudflare Artifacts に {name} を作って、つなぎました。まだ何も送っていません。次は publish です", f"Created {name} on Cloudflare Artifacts and connected this blog. Nothing has been sent yet. Next, run publish")


def clone(name: str, dest: Path) -> str:
    if dest.exists() and any(dest.iterdir()):
        raise BlogError([say(f"{dest} は空ではありません。何もしていません", f"{dest} is not empty. Nothing was done")])
    remote = wrangler("get", name)["remote"]
    git("clone", "-q", remote, str(dest), env=with_key(remote, "read"))
    return say(f"{dest} に写しました。そこの AGENTS.md を読んで続けてください", f"Copied to {dest}. Continue there, starting with AGENTS.md")


def room() -> list[str]:
    """写真が増えて無料の量を超える前に、気づけるようにする。"""
    sizes = dict(line.split(": ") for line in git("count-objects", "-v").splitlines())
    mb = (int(sizes["size"]) + int(sizes["size-pack"])) / 1024
    if mb < WARN_MB:
        return []
    return [say(f"原稿と写真の記録が約{mb:.0f}MBあります。無料プランで置けるのは、1つのブログで{FREE_MB}MBまでです（消した写真も、記録に残る分は数えます）",
                f"The history of posts and photos is about {mb:.0f} MB. The free plan holds up to {FREE_MB} MB per blog (deleted photos still count while they are in the history)")]


def save() -> str:
    branch = git("branch", "--show-current")
    if branch in ("", "main"):
        raise BlogError([say("main に送ると公開されます。`git switch -c 名前` で別のブランチを作ってから save を、公開するなら publish を使ってください",
                             "Sending main publishes the blog. Make another branch with `git switch -c name` before save, or use publish to publish")])
    git("push", "-q", "origin", f"HEAD:refs/heads/{branch}", env=with_key(origin(), "write"))
    return "\n".join([say(f"{branch} を預けました。公開はしていません", f"Stored {branch}. Nothing was published"), *room()])


def publish(ok: str = "") -> str:
    """マージの代わり。了承したコミットと、送るコミットが同じときだけ送る。"""
    from .changes import changes
    from .config import load_config
    from .output import build
    remote = origin()
    if not has("HEAD"):
        raise BlogError([say("まだコミットがありません", "There are no commits yet")])
    clean()
    fetch()
    head = git("rev-parse", "HEAD")
    first = not has("origin/main")
    if not first:
        if git("rev-parse", "origin/main") == head:
            return say("公開中のものと同じです。送るものはありません", "This is already what is published. There is nothing to send")
        if subprocess.run(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"], cwd=ROOT).returncode:
            raise BlogError([say("置き場所の main に、手元にない変更があります。`git merge origin/main` で取り込んでから、もう一度見せてください", "main in the repository has changes you do not have. Take them in with `git merge origin/main` and show the result again")])
    if ok and not (len(ok) >= 7 and head.startswith(ok)):
        raise BlogError([say(f"了承されたもの（{ok}）と、いまの状態（{head[:7]}）が違います。publish で違いを出し直し、もう一度了承を取ってください", f"What was approved ({ok}) is not the current state ({head[:7]}). Run publish again and ask for approval again")])
    made = build(load_config(ROOT), ROOT / "dist")
    if not ok:
        shown = say("初めての公開です。全部のページが新しく出ます", "This is the first time. Every page will be new") if first else changes(ROOT, "origin/main")
        return "\n".join([str(made), shown, *room(), say(f"まだ送っていません。運営者に見せて、了承が取れたら：python -m blogkit.artifacts publish --ok {head[:7]}",
                                                         f"Nothing was sent. Show this to the owner, and once they approve: python -m blogkit.artifacts publish --ok {head[:7]}")])
    git("push", "-q", "origin", f"{head}:refs/heads/main", env=with_key(remote, "write"))
    return "\n".join([say("main に送りました。Workers Builds につないであれば、1〜2分で公開されます。公開先を開いて確かめてください",
                          "Sent to main. If Workers Builds is connected, it goes live in a minute or two. Open the site and check"), *room()])


def main() -> int:
    use_blog(ROOT)
    ap = argparse.ArgumentParser(prog="python -m blogkit.artifacts", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("create").add_argument("name")
    sub.add_parser("fetch")
    sub.add_parser("save")
    sub.add_parser("publish").add_argument("--ok", default="", metavar="COMMIT")
    c = sub.add_parser("clone")
    c.add_argument("name")
    c.add_argument("dest", type=Path)
    args = ap.parse_args()
    try:
        done = {"create": lambda: create(args.name), "fetch": fetch, "save": save, "publish": lambda: publish(args.ok),
                "clone": lambda: clone(args.name, args.dest.expanduser().resolve())}[args.cmd]()
    except BlogError as err:
        print(*err.problems, sep="\n", file=sys.stderr)
        return 1
    print(done or say("取ってきました", "Done"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
