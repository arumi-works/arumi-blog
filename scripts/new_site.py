#!/usr/bin/env python3
"""ブログの一式を、新しいフォルダに作る。使うのは Python の標準ライブラリだけ。

    python new_site.py ~/my-blog --name "ブログの名前" --url https://blog.example.net --host cloudflare
    python new_site.py ~/my-blog --upgrade      作る仕組み（blog.py と blogkit/）だけを新しくする
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import sys
import tempfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
HOSTS = ("cloudflare", "ftp", "github-pages", "none")
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "dist", "preview", ".build-*")


def quoted(text: str) -> str:
    """blog.yaml の "" の中に書ける形にする。"""
    return " ".join(text.split()).replace("\\", "\\\\").replace('"', '\\"')


def fill(path: Path, values: dict[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"__([A-Z]+)__", lambda m: values.get(m[1], m[0]), text), encoding="utf-8")


def upgrade(dest: Path) -> None:
    if not (dest / "blog.yaml").exists() or not (dest / "blogkit").is_dir():
        raise SystemExit(f"{dest} は、このスキルで作ったブログではありません")
    names = ("blogkit", "blog.py", "requirements.txt")
    with tempfile.TemporaryDirectory(prefix=".upgrade-", dir=dest) as tmp:
        new, old = Path(tmp) / "new", Path(tmp) / "old"
        old.mkdir()
        shutil.copytree(ASSETS / "site", new, ignore=SKIP)          # 全部写し終えてから入れ替える
        moved: list[str] = []
        try:
            for name in names:
                if (dest / name).exists():
                    (dest / name).rename(old / name)
                moved.append(name)
                (new / name).rename(dest / name)
        except OSError:
            for name in moved:                                      # 途中で失敗したら、元に戻す
                if (old / name).exists():
                    if (dest / name).is_dir():
                        shutil.rmtree(dest / name)
                    (old / name).replace(dest / name)
            raise
    print("blog.py・blogkit/・requirements.txt を新しくしました。記事・設定・見た目（theme/）は、そのままです。\n"
          "部品が増えていることがあるので、次の順に動かして確かめてください：\n"
          f"  cd {dest}\n  python -m pip install -r requirements.txt\n  python blog.py preview")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--name", default="")
    ap.add_argument("--tagline", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--url", default="https://example.com", help="公開するURL。決まっていなければ省く（公開の前に blog.yaml に書く）")
    ap.add_argument("--host", choices=HOSTS, default="cloudflare")
    ap.add_argument("--language", choices=("ja", "en"), default="ja")
    ap.add_argument("--timezone", default="Asia/Tokyo")
    ap.add_argument("--worker-name", default="", help="Cloudflare での名前。省くとURLから決める")
    ap.add_argument("--no-samples", action="store_true", help="見本の記事を入れない")
    ap.add_argument("--upgrade", action="store_true", help="前に作ったブログの、作る仕組みだけを新しくする")
    args = ap.parse_args()
    dest = args.dest.expanduser().resolve()
    if args.upgrade:
        return upgrade(dest)
    if not args.name.strip():
        raise SystemExit("--name にブログの名前を書いてください")
    if dest.exists() and {p.name for p in dest.iterdir()} - {".git"}:
        raise SystemExit(f"{dest} は空ではありません。何も書いていません")

    shutil.copytree(ASSETS / "site", dest, dirs_exist_ok=True, ignore=SKIP)
    if args.no_samples:
        shutil.rmtree(dest / "posts")
        (dest / "posts").mkdir()
        (dest / "posts" / ".gitkeep").touch()
    host = "" if "example.com" in args.url else args.url.split("//")[-1].split("/")[0].lower()
    if host.endswith(".workers.dev"):   # workers.dev では、いちばん左の名前がそのまま Worker の名前になる
        host = host.split(".")[0]
    slug = re.sub(r"[^a-z0-9]+", "-", args.worker_name.lower() or host or dest.name.lower()).strip("-")[:54] or "my-blog"
    values = {k: quoted(v) for k, v in dict(NAME=args.name, TAGLINE=args.tagline, URL=args.url, AUTHOR=args.author or args.name).items()}
    values.update(LANGUAGE=args.language, TIMEZONE=args.timezone, SLUG=slug, TODAY=dt.date.today().isoformat())
    fill(dest / "blog.yaml", values)
    if args.host != "none":
        source = ASSETS / "hosting" / args.host
        flows = dest / ".github" / "workflows"
        flows.mkdir(parents=True)
        shutil.copyfile(source / "deploy.yml", flows / "deploy.yml")
        shutil.copyfile(ASSETS / "hosting" / "dependabot.yml", flows.parent / "dependabot.yml")
        if args.host == "cloudflare":
            shutil.copyfile(source / "wrangler.jsonc", dest / "wrangler.jsonc")
            fill(dest / "wrangler.jsonc", values)
            print(f"Cloudflare での名前（Worker）は {slug} です。同じ名前の Worker がもうあると、公開したときに上書きされます")
    print(f"{dest} に作りました。次に動かすもの：\n  cd {dest}\n  python -m pip install -r requirements.txt\n  python blog.py preview")


if __name__ == "__main__":
    sys.exit(main())
