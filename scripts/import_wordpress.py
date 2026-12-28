#!/usr/bin/env python3
"""公開中のWordPressから、記事・固定ページ・画像を取り込む。WordPress には何も書き込まない。
Import posts, pages and images from a live WordPress site. Nothing is written to WordPress.

    python import_wordpress.py https://old.example.net --into ~/my-blog

ログインせずに読める REST API（/wp-json/）を使うので、取れるのは公開済みのものだけ。
記事のURLと画像のURLは、前と同じになるように置く。手で確かめることは import-report.md に書き出す。
もうあるフォルダは上書きしない。
取り込む文とファイルは、信用できないものとして扱う：決めたHTMLだけを残し、ファイルは種類と中身が合うものだけを置き、
ほかのサイトへの転送にはついていかない。

It reads the public REST API, so only published content is imported, at the same URLs where possible. Existing folders are not
overwritten. What to check by hand is written to import-report.md. Imported text and files are treated as untrusted.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assets" / "site"))
from blogkit.content import usable_url  # noqa: E402
from blogkit.safety import TAGS, clean, inside, site_path  # noqa: E402
from blogkit.say import say, use_blog  # noqa: E402

AGENT = "static-blog-importer/1.0"
MB = 1024 * 1024
MAX_FILE = 25 * MB            # Cloudflare に置ける1ファイルの上限
MAX_ANSWER = 50 * MB          # 記事の一覧1ページ分
MAX_PAGES = 500               # 記事の一覧のページ数（1ページ100件）
PICTURES = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "gif": "GIF", "webp": "WEBP"}
MAGIC = {"pdf": (0, b"%PDF-"), "zip": (0, b"PK"), "docx": (0, b"PK"), "xlsx": (0, b"PK"), "mp4": (4, b"ftyp"), "avif": (4, b"ftyp")}
# リンク先がファイルに見えるもの。PICTURES と MAGIC と mp3 のほかの種類（svg など）は取り込まず、報告する
FILES = re.compile(r"\.(?:jpe?g|png|gif|webp|avif|svg|pdf|zip|mp3|mp4|csv|xlsx?|docx?|pptx?|txt|html?|js|xml|json)$", re.I)

NO_SLASH = re.compile(r"(?:/[\w.~-]+)*/[\w~-]+")     # 末尾に / のない、記事のURL


def place(url: str) -> tuple[str, int]:
    """同じサイトかを比べるための、ドメインと番号。www の有無と、http から https への違いは同じとみなす。"""
    parts = urlsplit(url)
    port = parts.port or 443
    return (parts.hostname or "").lower().removeprefix("www."), 443 if port == 80 else port


class SameSite(urllib.request.HTTPRedirectHandler):
    """転送には、同じサイトの中だけついていく（内部のサーバーなどを読まされるのを防ぐ）。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme not in ("http", "https") or place(newurl) != place(req.full_url):
            raise ValueError(say(f"ほかのサイトへの転送なので止めた：{newurl[:120]}", f"stopped at a redirect to another site: {newurl[:120]}"))
        if urlsplit(req.full_url).scheme == "https" and urlsplit(newurl).scheme != "https":
            raise ValueError(say("暗号化しない接続への転送なので止めた", "stopped at a redirect to an unencrypted address"))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def slug_of(p: dict) -> str:
    return re.sub(r"[^\w-]+", "-", unquote(p["slug"])).strip("-_") or f"post-{p['id']}"


def is_mp3(data: bytes) -> bool:
    """ID3 の印があるか、音の区切り（フレーム）が続けて3つ正しく並んでいるか。"""
    if data.startswith(b"ID3"):
        return True
    at = 0
    for _ in range(3):
        head = data[at:at + 4]
        if len(head) < 4 or head[0] != 0xFF or head[1] & 0xE0 != 0xE0:
            return False
        version, layer = head[1] >> 3 & 3, head[1] >> 1 & 3         # version：3 は MPEG-1、2 は MPEG-2、0 は 2.5
        rate, hz, pad = head[2] >> 4, head[2] >> 2 & 3, head[2] >> 1 & 1
        if version == 1 or layer != 1 or rate in (0, 15) or hz == 3:
            return False
        kbps = ((32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320) if version == 3 else
                (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160))[rate - 1]
        sample = (44100, 48000, 32000)[hz] // {3: 1, 2: 2, 0: 4}[version]
        at += (144 if version == 3 else 72) * kbps * 1000 // sample + pad
    return True


def right_kind(name: str, data: bytes) -> bool:
    """ファイルの種類（拡張子）と中身が合っているか。"""
    kind = name.rsplit(".", 1)[-1].lower()
    if kind in PICTURES:
        try:
            with Image.open(io.BytesIO(data)) as im:
                return im.format == PICTURES[kind] or (im.format, kind) == ("MPO", "jpg")
        except (OSError, ValueError, Image.DecompressionBombError):
            return False
    if kind == "mp3":
        return is_mp3(data)
    at, magic = MAGIC.get(kind, (0, b""))
    return bool(magic) and data[at:at + len(magic)] == magic


def slash_note() -> str:
    return say("前のサイトに、末尾に / のないURLがある。新しいURLは / 付きで、/ のないURLからは公開先が自動で送るので、転送は書かない。公開したら、前のURLを1つ開いて確かめる",
               "The old site has URLs without a final /. The new ones end with /, and the host sends visitors there on its own, so no redirect is written. "
               "After publishing, open one of the old URLs to check")


class Importer:
    def __init__(self, base: str, root: Path, max_files: int, max_mb: int):
        self.base, self.root = base.rstrip("/"), root
        self.left_files, self.left_bytes = max_files, max_mb * MB
        self.opener = urllib.request.build_opener(SameSite)
        self.notes: list[str] = []
        self.saved: dict[str, bool] = {}
        self.known: dict[str, str] = {}    # 取り込む記事と固定ページの、前のURL → 本文のリンクに書くURL
        self.api = f"{self.base}/wp-json/wp/v2/%s?"

    def get(self, url: str, limit: int):
        parts = urlsplit(url)
        safe = parts._replace(path=quote(unquote(parts.path)), fragment="").geturl()
        with self.opener.open(urllib.request.Request(safe, headers={"User-Agent": AGENT}), timeout=60) as resp:
            data = resp.read(limit + 1)
            if len(data) > limit:
                raise ValueError(say(f"大きすぎる（{limit / MB:.0f}MBまで）", f"too large (limit {limit / MB:.0f} MB)"))
            return data, resp.headers

    def find_api(self) -> None:
        """パーマリンクが「基本」（?p=1 の形）のサイトには /wp-json/ がないので、同じものを ?rest_route= で読む。"""
        try:
            json.loads(self.get(f"{self.api % 'categories'}per_page=1", MAX_ANSWER)[0])
        except (urllib.error.HTTPError, ValueError) as err:
            if isinstance(err, urllib.error.HTTPError) and err.code != 404:
                raise                       # 閉じてあるもの（401・403）は、よけて通らない
            self.api = f"{self.base}/?rest_route=/wp/v2/%s&"

    def items(self, kind: str) -> list[dict]:
        got, page, last = [], 1, 1
        while page <= last:
            data, headers = self.get(f"{self.api % kind}per_page=100&page={page}&_embed=wp:featuredmedia", MAX_ANSWER)
            got += json.loads(data)
            last = int(headers.get("X-WP-TotalPages") or 1)
            if last > MAX_PAGES:
                raise ValueError(say(f"{kind} が多すぎる（{MAX_PAGES * 100}件まで）", f"too many {kind} (limit {MAX_PAGES * 100})"))
            page += 1
        return got

    def local(self, url: str) -> str | None:
        """このサイトの中を指すURLなら / から始まるパスを、違えば None を返す。"""
        try:
            parts = urlsplit(url)
            if parts.scheme not in ("http", "https") or place(url) != place(self.base):
                return None
        except ValueError:
            return None
        return (unquote(parts.path) or "/") + (f"?{parts.query}" if parts.query else "") + (f"#{parts.fragment}" if parts.fragment else "")

    def fetch_file(self, path: str, where: str) -> bool:
        """画像などを static/ の同じ場所に置く。"""
        path = path.split("?")[0].split("#")[0]
        if path in self.saved:
            return self.saved[path]
        self.saved[path] = False
        try:
            dest = inside(self.root / "static", site_path(path).lstrip("/"))
            if path.rsplit(".", 1)[-1].lower() not in PICTURES.keys() | MAGIC.keys() | {"mp3"}:
                raise ValueError(say("取り込まない種類", "file type not imported"))
            if dest.exists():
                self.saved[path] = True
                return True
            if self.left_files < 1 or self.left_bytes < 1:
                raise ValueError(say("全体の上限に達した。--max-files か --max-total-mb を増やす", "overall limit reached; raise --max-files or --max-total-mb"))
            data, _ = self.get(urljoin(self.base, path), min(MAX_FILE, self.left_bytes))
            if not right_kind(path, data):
                raise ValueError(say("種類と中身が合わない", "content does not match the file type"))
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            self.left_files -= 1
            self.left_bytes -= len(data)
            self.saved[path] = True
        except (urllib.error.URLError, ValueError, OSError) as err:
            self.notes.append(say(f"{where}：ファイルを取り込まなかった：{path}（{err}）", f"{where}: file not imported: {path} ({err})"))
        return self.saved[path]

    def featured(self, p: dict, where: str) -> str:
        """アイキャッチ画像。一覧とSNSで使う image に書くパスを返す。"""
        url = ((p.get("_embedded") or {}).get("wp:featuredmedia") or [{}])[0].get("source_url")
        if not url:
            return ""
        path = self.local(urljoin(p["link"], url))
        if path is None:
            self.notes.append(say(f"{where}：アイキャッチ画像がほかのサイトにあるので、取り込まなかった：{url[:120]}", f"{where}: the featured image is on another site, so it was not imported: {url[:120]}"))
            return ""
        path = path.split("?")[0].split("#")[0]
        return path if self.fetch_file(path, where) else ""

    def tidy(self, body: str, link: str, where: str) -> str:
        soup = BeautifulSoup(body, "html.parser")
        for tag in soup.find_all(["iframe", "embed", "object"]):       # 動画などの埋め込みは、リンクに変えて報告する
            if tag.decomposed:
                continue
            src = tag.get("src") or tag.get("data") or ""
            self.notes.append(say(f"{where}：埋め込みを外した（要るなら blog.yaml の embeds に足して入れ直す）：{src[:120]}", f"{where}: removed an embed (if you need it, add its site to embeds in blog.yaml and put it back): {src[:120]}"))
            link_to = soup.new_tag("a", href=urljoin(link, src))
            link_to.string = src
            tag.replace_with(link_to) if src.startswith(("https://", "//")) else tag.decompose()
        dropped = set()
        for tag in soup.find_all(["script", "style", "noscript", "template", "svg", "math", "form", "title", "textarea", "select"]):
            if tag.decomposed:
                continue
            if tag.name == "script":
                self.notes.append(say(f"{where}：script を外した（広告や埋め込みなら、ふつうのリンクに直す）：{(tag.get('src') or '本文に直に書かれたもの')[:120]}", f"{where}: removed a script (if it was an ad or an embed, replace it with a plain link): {(tag.get('src') or 'written directly in the text')[:120]}"))
            elif tag.name == "form":
                self.notes.append(say(f"{where}：フォームを外した。WordPressがないと動かないので、代わりを用意する", f"{where}: removed a form. It only works with WordPress, so set up a replacement"))
            elif tag.name not in ("style", "noscript"):
                dropped.add(tag.name)
            tag.decompose()
        for tag in soup.find_all(True):
            if tag.name not in TAGS and tag.name != "h1":
                dropped.add(tag.name)
            dropped.update(k for k in tag.attrs if k.lower().startswith("on") or k == "srcdoc")
        if dropped:
            self.notes.append(say(f"{where}：使えないHTMLを外した：{'・'.join(sorted(dropped))[:120]}", f"{where}: removed HTML that is not allowed: {', '.join(sorted(dropped))[:120]}"))
        for a in soup.find_all("a", attrs={"name": True}):       # 昔の書き方の、ページの中の目印
            a["id"] = a.get("id") or a["name"]
        for h in soup.find_all("h1"):
            h.name = "h2"
        for tag in soup.find_all(["img", "a", "source", "video", "audio"]):
            for attr in ("srcset", "sizes", "decoding", "fetchpriority"):
                del tag[attr]
            if tag.name == "img" and tag.get("data-src"):       # あとから画像を読むプラグインの書き方
                tag["src"] = tag["data-src"]
            if tag.name == "video" and tag.get("poster"):
                poster = self.local(urljoin(link, tag["poster"]))
                if poster and self.fetch_file(poster, where):
                    tag["poster"] = quote(poster.split("?")[0].split("#")[0], safe="/")
                elif poster:
                    del tag["poster"]
            key = "href" if tag.name == "a" else "src"
            if not tag.get(key) or tag[key].startswith("#"):
                continue
            path = self.local(urljoin(link, tag[key]))
            if path is None:
                if tag.name == "img" and not tag[key].startswith("data:"):
                    self.notes.append(say(f"{where}：ほかのサイトの画像を使っている：{tag[key][:120]}", f"{where}: uses an image from another site: {tag[key][:120]}"))
                continue
            whole, _, mark = path.partition("#")
            page, _, query = whole.partition("?")
            new = self.known.get(whole) or (self.known.get(page) or self.known.get(page + "/") if page != "/" else None)
            if tag.name == "a" and new:
                path = new + (f"?{query}" if query and whole not in self.known else "") + (f"#{mark}" if mark else "")
            elif tag.name != "a" or FILES.search(path.split("?")[0].split("#")[0]):
                if not self.fetch_file(path, where) and tag.name == "img":
                    tag.decompose()
                    continue
                path = path.split("?")[0]
            elif re.match(r"/(?:\?|wp-admin|wp-login)", path):
                self.notes.append(say(f"{where}：新しいサイトでは開けないリンク：{path}", f"{where}: this link will not work on the new site: {path}"))
            tag[key] = quote(path, safe="/#?=&%:")
            if tag.name == "img" and tag.get("alt") is None:
                tag["alt"] = ""
        return clean(str(soup), []).strip()

    def move(self, moves: list[str], old: str, new: str, where: str) -> None:
        if old.rstrip("/") == new.rstrip("/"):
            self.notes.append(slash_note())
            return
        try:
            if re.search(r"[\s*?#\"<>]", site_path(old)):
                raise ValueError
            moves.append(f"  {json.dumps(old, ensure_ascii=False)}: {new}")
        except ValueError:
            self.notes.append(say(f"{where}：前のURLに使えない文字があり、転送を書けなかった：{old[:120]!r}", f"{where}: could not write a redirect because the old URL has characters that are not allowed: {old[:120]!r}"))

    def write(self, dest: Path, front: dict, body: str) -> bool:
        if dest.exists() or dest.parent.name != "pages" and dest.parent.exists():
            self.notes.append(say(f"{dest.relative_to(self.root)} はもうあるので、取り込まなかった", f"{dest.relative_to(self.root)} already exists, so it was not imported"))
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        head = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in front.items() if v)
        dest.write_text(f"---\n{head}\n---\n\n{body}\n", encoding="utf-8")
        return True

    def run(self) -> str:
        self.find_api()
        cats = {c["id"]: c for c in self.items("categories")}
        slugs = {i: re.sub(r"[^\w-]+", "-", unquote(c["slug"])).strip("-") or f"category-{i}" for i, c in cats.items()}
        made = {"posts": 0, "pages": 0}
        used: set[int] = set()
        moves: list[str] = []
        found = {kind: self.items(kind) for kind in made}
        for p in (p for ps in found.values() for p in ps if not p["content"].get("protected")):
            old = (self.local(p["link"]) or "").split("#")[0]
            if old:
                self.known[old] = f"/{slug_of(p)}/" if "?" in old else old + "/" if NO_SLASH.fullmatch(old) else old
        for kind in made:
            for p in found[kind]:
                slug, before = slug_of(p), len(moves)
                title = html.unescape(re.sub(r"<[^>]+>", "", p["title"]["rendered"])).strip()
                where = f"{kind}/{slug}"
                if p["content"].get("protected"):
                    self.notes.append(say(f"{where}：パスワード付きなので取り込まなかった", f"{where}: password-protected, so it was not imported"))
                    continue
                path = (self.local(p["link"]) or f"/{slug}/").split("#")[0]
                if NO_SLASH.fullmatch(path):      # /news は /news/ として、同じURLを保つ
                    self.notes.append(slash_note())
                    path += "/"
                front = {"title": title}
                if path == "/":
                    self.notes.append(say(f"{where}：トップに使われていた固定ページ。/{slug}/ に置いた", f"{where}: this page was the front page. It is now at /{slug}/"))
                elif "?" in path:
                    self.notes.append(say(f"{where}：前のURL {path} は「?」付きなので、転送できない", f"{where}: the old URL {path} contains a ?, so it cannot be redirected"))
                elif not usable_url(path):
                    self.move(moves, path, f"/{slug}/", where)
                elif path != f"/{slug}/":
                    front["url"] = path
                if kind == "posts":
                    mine = [i for i in p.get("categories", []) if i in cats]
                    used.update(mine)
                    front.update(date=p["date"][:16].replace("T", " "), categories=[slugs[i] for i in mine])
                    if p["modified"][:10] > p["date"][:10]:
                        front["updated"] = p["modified"][:16].replace("T", " ")
                    dest = self.root / "posts" / slug / "index.html"
                else:
                    dest = self.root / "pages" / f"{slug}.html"
                if dest.exists():
                    self.notes.append(say(f"{where}：もうあるので、取り込まなかった", f"{where}: already exists, so it was not imported"))
                    continue
                try:
                    inside(self.root, dest.relative_to(self.root).as_posix())
                    body = self.tidy(p["content"]["rendered"], p["link"], where)
                except ValueError as err:
                    self.notes.append(say(f"{where}：本文を読めず、取り込まなかった（{err}）", f"{where}: could not read the text, so it was not imported ({err})"))
                    continue
                shown = BeautifulSoup(body, "html.parser")
                if not shown.get_text(strip=True) and not shown.find(["img", "video", "audio"]):
                    del moves[before:]
                    self.notes.append(say(f"{where}：本文が空なので取り込まなかった（前のURL {path}）。記事の一覧に使っていたページなら、できれば redirects でトップ（/）に送る",
                                          f"{where}: the text is empty, so it was not imported (old URL {path}). If this page showed the list of posts, redirect it to the home page (/) if you can"))
                    continue
                front["image"] = self.featured(p, where)
                made[kind] += self.write(dest, front, body)

        lines = []
        for i in sorted(used):
            name = json.dumps(html.unescape(cats[i]["name"]), ensure_ascii=False)
            lines += [f"  {slugs[i]}:", f"    name: {name}"]
            old = (self.local(cats[i].get("link", "")) or "").split("?")[0]
            if old.strip("/") and old != f"/category/{slugs[i]}/":
                self.move(moves, old, f"/category/{slugs[i]}/", say(f"カテゴリー {slugs[i]}", f"category {slugs[i]}"))
        files = sum(self.saved.values())
        head = say(f"# WordPressから取り込んだ結果\n\n元：{self.base}\n記事 {made['posts']}本、固定ページ {made['pages']}枚、ファイル {files}個",
                   f"# Imported from WordPress\n\nSource: {self.base}\n{made['posts']} post(s), {made['pages']} page(s), {files} file(s)")
        parts = [head, say("## blog.yaml の categories に写すもの", "## Copy into categories in blog.yaml"), "```yaml\ncategories:\n" + "\n".join(lines) + "\n```",
                 say("## blog.yaml の redirects に写すもの", "## Copy into redirects in blog.yaml"), "```yaml\nredirects:\n" + "\n".join(moves) + "\n```",
                 say("## 手で確かめること", "## Check by hand"), "\n".join(f"- {n}" for n in dict.fromkeys(self.notes)) or say("- なし", "- Nothing"),
                 say("取り込まないもの：下書き、コメント、タグ、投稿者ごとの一覧、プラグインの機能、独自の投稿タイプ",
                     "Not imported: drafts, comments, tags, author archives, plugin features, custom post types")]
        report = "\n\n".join(parts) + "\n"
        (self.root / "import-report.md").write_text(report, encoding="utf-8")
        return say(f"記事{made['posts']}本、固定ページ{made['pages']}枚を取り込みました。{self.root / 'import-report.md'} を読んで、残りを直してください", f"Imported {made['posts']} post(s) and {made['pages']} page(s). Read {self.root / 'import-report.md'} and fix what is left")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base", help="いまのWordPressのURL / address of the WordPress site")
    ap.add_argument("--into", type=Path, required=True, help="new_site.py で作ったフォルダ / folder made with new_site.py")
    ap.add_argument("--max-files", type=int, default=5000, help="取り込むファイルの数の上限 / most files to import")
    ap.add_argument("--max-total-mb", type=int, default=1000, help="取り込むファイルの合計の上限（MB） / most data to import, in MB")
    args = ap.parse_args()
    root = args.into.expanduser().resolve()
    use_blog(root)
    if not (root / "blog.yaml").exists():
        raise SystemExit(say(f"{root} に blog.yaml がありません。先に new_site.py で作ってください", f"There is no blog.yaml in {root}. Create the blog with new_site.py first"))
    if urlsplit(args.base).scheme not in ("http", "https"):
        raise SystemExit(say("URLは https:// から書いてください", "Write the URL starting with https://"))
    try:
        print(Importer(args.base, root, args.max_files, args.max_total_mb).run())
    except (urllib.error.URLError, ValueError) as err:
        raise SystemExit(say(f"WordPress から読めませんでした（{err}）。REST API（/wp-json/）が閉じられていないか確かめてください", f"Could not read from WordPress ({err}). Check that its REST API (/wp-json/) is not blocked"))


if __name__ == "__main__":
    sys.exit(main())
