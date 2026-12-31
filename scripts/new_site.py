#!/usr/bin/env python3
"""ブログの一式を、新しいフォルダに作る。使うのは Python の標準ライブラリだけ。
Create a new blog in a new folder, using only the Python standard library.

    python new_site.py ~/my-blog --name "ブログの名前" --url https://blog.example.net --host cloudflare
    python new_site.py ~/my-blog --upgrade      作る仕組み（blog.py と blogkit/）だけを新しくする / update only the program
    python new_site.py ~/my-blog --name "My Blog" --language en --timezone America/New_York
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assets" / "site"))
from blogkit import VERSION  # noqa: E402
from blogkit.say import listing, say, use, use_blog  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
STARTERS = {"ja": "", "en": "en", "zh-CN": "en"}              # 選べる言語と、見本と設定に使う assets/site-<言語>/。空は assets/site/ のまま
HOSTS = ("cloudflare", "cloudflare-artifacts", "ftp", "github-pages", "none")
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "dist", "preview", ".build-*", ".wrangler", "node_modules")  # .wrangler には、前に使ったアカウントの控えが残る
GUIDE = "blogkit/guide"                                       # 手順書の写し。スキルを持たないAIに引き継いでも、ブログの中だけで読めるように
PROGRAM = ("blogkit", "blog.py", "requirements.txt")          # --upgrade で入れ替えるもの
RECORD = "blogkit/installed.json"                             # 入れたときの版と中身の控え。書き換えに気づくため
BEFORE_RECORD = {                                             # 控えを残していなかった版の、中身の印
    "174754fecb691bf9": "0.1.0",
    "b08210bdb82ce2a7": "0.2.0",
    "1b4edb07a06b4af8": "0.2.1",
    "706a8dd3674f48e6": "0.2.2",
}


def quoted(text: str) -> str:
    """blog.yaml の "" の中に書ける形にする。"""
    return " ".join(text.split()).replace("\\", "\\\\").replace('"', '\\"')


def fill(path: Path, values: dict[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"__([A-Z]+)__", lambda m: values.get(m[1], m[0]), text), encoding="utf-8")


def sums(root: Path) -> dict[str, str]:
    """仕組みのファイルごとの印。改行の違い（Windows）は、違いに数えない。"""
    files = [root / "blog.py", *(root / "blogkit").rglob("*.py")]
    return {f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in files if f.is_file()}


def record(root: Path) -> None:
    (root / RECORD).write_text(json.dumps({"version": VERSION, "files": sums(root)}, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def guides(root: Path) -> None:
    """手順書を、ブログの言語で写す。"""
    folder = say("references/ja/", "references/")
    (root / GUIDE).mkdir(parents=True, exist_ok=True)
    for f in sorted((ASSETS.parent / folder).glob("*.md")):
        (root / GUIDE / f.name).write_text(f.read_text(encoding="utf-8").replace(folder, GUIDE + "/"), encoding="utf-8")


def installed(dest: Path) -> tuple[str, list[str]]:
    """入っている版と、入れたあとに書き換えられたファイル。版がわからなければ "?"。"""
    now = sums(dest)
    try:
        was = json.loads((dest / RECORD).read_text(encoding="utf-8"))
        version, files = str(was["version"]), dict(was["files"])
    except (OSError, ValueError, KeyError, TypeError):
        whole = hashlib.sha256("".join(f"{k}\0{now[k]}" for k in sorted(now)).encode()).hexdigest()[:16]
        return (BEFORE_RECORD[whole], []) if whole in BEFORE_RECORD else ("?", sorted(now))
    return version, sorted(k for k in {*now, *files} if now.get(k) != files.get(k))


def committed(dest: Path) -> bool:
    """仕組みのファイルが全部 git に記録されていて、いつでも戻せるか。"""
    git = lambda *a: subprocess.run(["git", "-C", str(dest), *a, "--", *(p for p in PROGRAM if (dest / p).exists())], capture_output=True)
    try:
        return git("ls-files", "--error-unmatch").returncode == 0 and (s := git("status", "--porcelain")).returncode == 0 and not s.stdout.strip()
    except FileNotFoundError:
        return False


def numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def keep_newer(ours: Path, theirs: Path) -> None:
    """requirements.txt で、ブログのほうが新しい部品（Dependabot が上げたもの）と、足してある部品を残す。"""
    pin = re.compile(r"([\w.-]+)==([\w.]+)\s*")
    name = lambda line: re.split(r"[^\w.-]", line.strip(), maxsplit=1)[0].lower().replace("_", "-")
    old = {name(x): x for x in theirs.read_text(encoding="utf-8").splitlines() if name(x)}
    lines = []
    for line in ours.read_text(encoding="utf-8").splitlines():
        a, b = pin.fullmatch(line), pin.fullmatch(was := old.pop(name(line), ""))
        lines.append(was if a and b and numbers(b[2]) > numbers(a[2]) else line)
    ours.write_text("\n".join([*lines, *old.values()]) + "\n", encoding="utf-8")


def upgrade(dest: Path, discard: bool = False) -> None:
    if not (dest / "blog.yaml").exists() or not (dest / "blogkit").is_dir():
        raise SystemExit(say(f"{dest} は、このスキルで作ったブログではありません", f"{dest} is not a blog made with this skill"))
    use_blog(dest)
    was, edited = installed(dest)
    if numbers(was) > numbers(VERSION):
        raise SystemExit(say(f"ブログの仕組み（{was}）のほうが、このスキル（{VERSION}）より新しいです。スキルを新しくしてください。何も変えていません",
                             f"The blog's program ({was}) is newer than this skill ({VERSION}). Update the skill first. Nothing was changed"))
    if not committed(dest):
        raise SystemExit(say("いまの blogkit/・blog.py・requirements.txt が、git に記録されていません。前の状態に戻せるように、コミットしてからもう一度動かしてください。何も変えていません",
                             "blogkit/, blog.py and requirements.txt are not all committed to git. Commit them first so that you can go back, then run this again. Nothing was changed"))
    if edited and not discard:
        what = say("入れたときの控えがなく、書き換えたかどうかがわかりません", "There is no record of what was installed, so this cannot tell whether it was edited") if was == "?" else \
            say(f"このブログで書き換えたファイルがあります：{listing(edited)}", f"These files were edited in this blog: {', '.join(edited)}")
        raise SystemExit(what + say("。新しくすると、書き換えた分は消えます。theme/ か blog.yaml に移すか、消えてよければ --discard-edits を付けて動かしてください。何も変えていません",
                                    ". Updating removes those edits. Move them to theme/ or blog.yaml, or run again with --discard-edits if they can go. Nothing was changed"))
    with tempfile.TemporaryDirectory(prefix=".upgrade-", dir=dest) as tmp:
        new, old = Path(tmp) / "new", Path(tmp) / "old"
        old.mkdir()
        shutil.copytree(ASSETS / "site", new, ignore=SKIP)          # 全部写し終えてから入れ替える
        guides(new)
        record(new)
        if (dest / "requirements.txt").exists():
            keep_newer(new / "requirements.txt", dest / "requirements.txt")
        moved: list[str] = []
        try:
            for name in PROGRAM:
                if (dest / name).exists():
                    (dest / name).rename(old / name)
                moved.append(name)
                (new / name).rename(dest / name)
        except BaseException:                                       # Ctrl+C で止められたときも
            for name in moved:                                      # 途中で失敗したら、元に戻す
                if (old / name).exists():
                    if (dest / name).is_dir():
                        shutil.rmtree(dest / name)
                    (old / name).replace(dest / name)
            raise
    print(say(f"blog.py・blogkit/・requirements.txt を新しくしました（{was} → {VERSION}）。記事・設定・見た目（theme/）は、そのままです。\n"
              "部品が増えていることがあるので、次の順に動かして確かめてください：\n",
              f"Updated blog.py, blogkit/ and requirements.txt ({was} → {VERSION}). Your posts, settings and theme/ are unchanged.\n"
              "There may be new dependencies, so run these in order and check the result:\n") +
          f"  cd {dest}\n  python -m pip install -r requirements.txt\n  python blog.py changes\n  python blog.py preview")
    agents = dest / "AGENTS.md"
    if not agents.exists() or GUIDE not in agents.read_text(encoding="utf-8"):
        source = "assets/site/AGENTS.md" if say("ja", "en") == "ja" else "assets/site-en/AGENTS.md"
        print(say(f"AGENTS.md に、手順書（{GUIDE}/）の案内がありません。別のAIに引き継げるように、このスキルの {source} と見比べて、足りない行を写してください",
                  f"AGENTS.md does not mention the guides in {GUIDE}/. So that another AI can take over, compare it with {source} in this skill and copy the missing lines"))
    ignored = dest / ".gitignore"
    if ignored.exists() and {"dist/", "preview/"} & set(ignored.read_text(encoding="utf-8").split()):
        print(say(".gitignore の dist/ と preview/ は、/dist/ と /preview/ に直してください。いまのままだと、posts/preview/ のような名前の記事が git に入りません",
                  "In .gitignore, change dist/ and preview/ to /dist/ and /preview/. As they are, a post in a folder such as posts/preview/ is left out of git"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--name", default="")
    ap.add_argument("--tagline", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--url", default="https://example.com", help="公開するURL。決まっていなければ省く（公開の前に blog.yaml に書く） / public address; leave out if undecided")
    ap.add_argument("--host", choices=HOSTS, default="cloudflare")
    ap.add_argument("--language", choices=tuple(STARTERS), default="ja", help="ブログとメッセージの言語 / language of the blog and the messages")
    ap.add_argument("--timezone", default="Asia/Tokyo")
    ap.add_argument("--worker-name", default="", help="Cloudflare での名前。省くとURLから決める / name on Cloudflare; taken from the URL if left out")
    ap.add_argument("--no-samples", action="store_true", help="見本の記事を入れない / leave out the sample posts")
    ap.add_argument("--upgrade", action="store_true", help="前に作ったブログの、作る仕組みだけを新しくする / update the program of an existing blog")
    ap.add_argument("--discard-edits", action="store_true", help="--upgrade で、blogkit/ と blog.py に加えた変更を捨てる / with --upgrade, drop edits made to blogkit/ and blog.py")
    args = ap.parse_args()
    dest = args.dest.expanduser().resolve()
    if args.upgrade:
        return upgrade(dest, args.discard_edits)
    use(args.language)
    if not args.name.strip():
        raise SystemExit(say("--name にブログの名前を書いてください", "Give the blog a name with --name"))
    if dest.exists() and {p.name for p in dest.iterdir()} - {".git"}:
        raise SystemExit(say(f"{dest} は空ではありません。何も書いていません", f"{dest} is not empty. Nothing was written"))

    shutil.copytree(ASSETS / "site", dest, dirs_exist_ok=True, ignore=SKIP)
    if starter := STARTERS[args.language]:
        shutil.copytree(ASSETS / f"site-{starter}", dest, dirs_exist_ok=True, ignore=SKIP)
    if args.no_samples:
        shutil.rmtree(dest / "posts")
        (dest / "posts").mkdir()
        (dest / "posts" / ".gitkeep").touch()
    guides(dest)
    record(dest)
    host = "" if "example.com" in args.url else args.url.split("//")[-1].split("/")[0].lower()
    if host.endswith(".workers.dev"):   # workers.dev では、いちばん左の名前がそのまま Worker の名前になる
        host = host.split(".")[0]
    slug = re.sub(r"[^a-z0-9]+", "-", args.worker_name.lower() or host or dest.name.lower()).strip("-")[:54] or "my-blog"
    values = {k: quoted(v) for k, v in dict(NAME=args.name, TAGLINE=args.tagline, URL=args.url, AUTHOR=args.author or args.name).items()}
    values.update(LANGUAGE=args.language, TIMEZONE=args.timezone, SLUG=slug, TODAY=dt.date.today().isoformat())
    fill(dest / "blog.yaml", values)
    if args.host != "none":
        source = ASSETS / "hosting" / args.host
        if args.host == "cloudflare-artifacts":                     # GitHub を使わないので、.github/ は入れず、AGENTS.md で読み替えを伝える
            agents, own = dest / "AGENTS.md", say("## このブログの決まり", "## Decisions for this blog")
            text = agents.read_text(encoding="utf-8")
            assert own in text
            agents.write_text(text.replace(own, (source / say("AGENTS.ja.md", "AGENTS.en.md")).read_text(encoding="utf-8") + own), encoding="utf-8")
        else:
            flows = dest / ".github" / "workflows"
            flows.mkdir(parents=True)
            shutil.copyfile(source / "deploy.yml", flows / "deploy.yml")
            shutil.copyfile(ASSETS / "hosting" / "dependabot.yml", flows.parent / "dependabot.yml")
        if args.host.startswith("cloudflare"):
            shutil.copyfile(ASSETS / "hosting" / "cloudflare" / "wrangler.jsonc", dest / "wrangler.jsonc")
            fill(dest / "wrangler.jsonc", values)
            print(say(f"Cloudflare での名前（Worker）は {slug} です。同じ名前の Worker がもうあると、公開したときに上書きされます", f"The name on Cloudflare (Worker) is {slug}. If a Worker with this name already exists, publishing will overwrite it"))
    print(say(f"{dest} に作りました。次に動かすもの：", f"Created {dest}. Run next:") + f"\n  cd {dest}\n  python -m pip install -r requirements.txt\n  python blog.py preview")


if __name__ == "__main__":
    sys.exit(main())
