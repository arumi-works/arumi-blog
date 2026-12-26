#!/usr/bin/env python3
"""ブログを作る・見る・記事を足す。

    python blog.py new 記事のURL名 --title "題名"   下書きを1本足す
    python blog.py preview                          下書きも入れて作り、手元で見る（preview/）
    python blog.py build                            公開する形を作る（dist/）。問題があれば作らずに止まる
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import http.server
import json
import sys
from pathlib import Path

from blogkit.config import BlogError, load_config
from blogkit.content import SLUG
from blogkit.output import build

ROOT = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    """本番と同じように、ないページでは 404.html を出す。"""

    def send_error(self, code, message=None, explain=None):
        page = Path(self.directory) / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def new(slug: str, title: str) -> None:
    cfg = load_config(ROOT)
    if not SLUG.fullmatch(slug):
        raise BlogError([f"「{slug}」はURL名に使えません。文字・数字・ハイフンだけにしてください"])
    folder = ROOT / "posts" / slug
    if folder.exists():
        raise BlogError([f"posts/{slug} はもうあります"])
    folder.mkdir(parents=True)
    now = dt.datetime.now(cfg.tz)
    (folder / "index.md").write_text(
        f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\ndate: {now:%Y-%m-%d %H:%M}\n"
        f"categories: [{next(iter(cfg.categories))}]\ndescription: \"\"\ndraft: true\n---\n\n", encoding="utf-8")
    print(f"posts/{slug}/index.md を作りました。書き終えたら draft の行を消すと、次の build から公開されます")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="下書きを1本足す")
    n.add_argument("slug")
    n.add_argument("--title", required=True)
    p = sub.add_parser("preview", help="下書きも入れて手元で見る")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-serve", action="store_true", help="作るだけで、サーバーは動かさない")
    sub.add_parser("build", help="公開する形を作る")
    args = ap.parse_args()
    try:
        if args.cmd == "new":
            new(args.slug, args.title)
        elif args.cmd == "build":
            print(build(load_config(ROOT), ROOT / "dist"))
        else:
            local = f"http://localhost:{args.port}"
            print(build(load_config(ROOT, preview_url=local), ROOT / "preview", preview=True))
            if not args.no_serve:
                handler = functools.partial(Handler, directory=str(ROOT / "preview"))
                with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
                    print(f"{local}/ で見られます（Ctrl+C で終わる。直したら、もう一度 preview を動かす）", flush=True)
                    server.serve_forever()
    except BlogError as err:
        print(f"止めました。直すところが{len(err.problems)}件あります。", *(f"- {x}" for x in err.problems), sep="\n", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
