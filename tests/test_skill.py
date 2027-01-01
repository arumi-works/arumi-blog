"""スキルのテスト。外とは通信しない。

    python -m pip install -r assets/site/requirements.txt
    python -m unittest discover tests
"""

import ast
import contextlib
import datetime as dt
import ftplib
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import yaml
from PIL import Image, ImageSequence
from PIL.PngImagePlugin import PngInfo

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "assets" / "site"))
from blogkit import VERSION, artifacts, ftp, photos, say  # noqa: E402
from blogkit.changes import changes  # noqa: E402
from blogkit.cards import render  # noqa: E402
from blogkit.config import BlogError, load_config  # noqa: E402
from blogkit.output import build  # noqa: E402

NOW = dt.datetime(2026, 6, 1, 12, tzinfo=dt.timezone.utc)
T = {"product_link": "見る", "cards": {"conclusion": "結論", "point": "ポイント", "note": "補足", "warning": "注意"}}


def run(script, *args):
    return subprocess.run([sys.executable, str(SKILL / "scripts" / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def commit(root):
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


def contents(folder, *skip):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*")
            if f.is_file() and not {".git", "__pycache__", *skip} & set(f.relative_to(folder).parts)}


class SiteCase(unittest.TestCase):
    url = "https://blog.example.net"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "blog"
        made = run("new_site.py", self.root, "--name", 'テスト"の"ブログ', "--tagline", "a: b # c", "--url", self.url, "--host", "cloudflare")
        self.assertEqual(made.returncode, 0, made.stderr)
        for f in (self.root / "pages").iterdir():
            f.write_text(re.sub(r"【要記入[^】]*】", "書きました。", f.read_text(encoding="utf-8")), encoding="utf-8")

    def post(self, slug, body="本文です。", **front):
        front = {"title": slug, "date": "2026-02-01 09:00", "categories": ["guide"], **front}
        d = self.root / "posts" / slug
        d.mkdir(exist_ok=True)
        (d / "index.md").write_text("---\n" + "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in front.items()) + f"---\n\n{body}\n", encoding="utf-8")
        return d

    def config(self, old, new):
        f = self.root / "blog.yaml"
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new), encoding="utf-8")

    def build(self, preview=False):
        return build(load_config(self.root), self.root / "dist", preview=preview, now=NOW)

    def read(self, name):
        return (self.root / "dist" / name).read_text(encoding="utf-8")

    def stops(self, *words):
        with self.assertRaises(BlogError) as got:
            self.build()
        for w in words:
            self.assertIn(w, str(got.exception))


class BuildTest(SiteCase):
    def test_starter_builds(self):
        self.build()
        home = self.read("index.html")
        self.assertIn("a: b # c", home)
        self.assertIn("テスト&#34;の&#34;ブログ", home)
        for f in ("404.html", "search/index.html", "category/guide/index.html", "2026/01/index.html", "media/writing-guide/sample.png", "_redirects", ".htaccess"):
            self.assertTrue((self.root / "dist" / f).is_file(), f)
        self.assertEqual(len(ET.fromstring(self.read("feed.xml")).findall("channel/item")), 3)
        ET.fromstring(self.read("sitemap.xml"))
        self.assertNotIn("/search/", self.read("sitemap.xml"))
        page = self.read("writing-guide/index.html")
        ld = json.loads(re.search(r'ld\+json">(.*?)</script>', page, re.S)[1])
        self.assertEqual(dt.datetime.fromisoformat(ld["datePublished"]).isoformat(), "2026-01-06T09:00:00+09:00")
        self.assertRegex(page, r'<img[^>]*width="1200"')
        self.assertRegex(page, r'<img[^>]*height="675"')

    def test_unpublished_posts_stay_out(self):
        self.post("later", date="2026-06-01 21:30")   # 日本時間。NOW は21時ちょうど
        self.post("draft", "【要確認：数字】", draft="true")
        self.build()
        everything = "".join(f.read_text(encoding="utf-8") for f in (self.root / "dist").rglob("*") if f.suffix in (".html", ".json", ".xml"))
        self.assertNotIn("/later/", everything)
        self.assertNotIn("/draft/", everything)
        self.assertIn("要確認", self.build(preview=True))
        self.assertIn("予約", self.read("later/index.html"))
        self.assertIn("noindex", self.read("draft/index.html"))
        self.assertIn("Disallow: /", self.read("robots.txt"))

    def test_mistakes_stop_and_keep_the_old_site(self):
        self.build()
        before = self.read("index.html")
        self.post("bad", "# 大見出し\n\n[なし](/nai/)\n\n![](x.png)\n\n<script>x</script>\n\nTODO: 直す", categories=["zzz"], date="あした")
        self.stops("date")
        self.post("bad", "# 大見出し\n\n![](x.png)\n\n<script>x</script>\n\nTODO: 直す", categories=["zzz"])
        self.stops("zzz", "大見出し", "x.png", "alt", "script", "TODO:")
        self.post("bad", "[なし](/nai/) と [節](/writing-guide/#nai)")
        self.stops("「/nai/」", "#nai")
        self.assertEqual(self.read("index.html"), before)
        self.assertEqual([p.name for p in self.root.glob(".build-*")], [])

    def test_same_url_twice(self):
        self.post("other", url="/hello/")
        self.stops("/hello/")

    def test_files_outside_the_post_are_refused(self):
        self.post("bad", "[設定](../../blog.yaml)")
        self.stops("blog.yaml")

    def test_location_is_removed_from_photos(self):
        d = self.post("photo", "![海](a.jpg)")
        exif = Image.Exif()
        exif[0x0112] = 6                                    # 横向きに撮った印
        exif.get_ifd(0x8825)[1] = "N"
        Image.new("RGB", (40, 20), "red").save(d / "a.jpg", exif=exif)
        self.build()
        with Image.open(self.root / "dist/media/photo/a.jpg") as im:
            self.assertEqual((im.size, len(im.getexif())), ((20, 40), 0))
        self.assertRegex(self.read("photo/index.html"), r'height="40"[^>]*width="20"|width="20"[^>]*height="40"')

    def test_metadata_is_removed_from_every_kind_of_photo(self):
        d = self.post("photo", "本文です。")
        exif = Image.Exif()
        exif[0x010F] = "SECRET"
        exif.get_ifd(0x8825)[1] = "N"
        xmp = b'<x:xmpmeta xmlns:x="adobe:ns:meta/">SECRET</x:xmpmeta>'
        text = PngInfo()
        text.add_text("Comment", "SECRET")
        text.add_itxt("XML:com.adobe.xmp", xmp.decode())
        a, *more = (Image.new("RGB", (40, 20), c) for c in ("red", "blue", "green"))
        moving = dict(save_all=True, append_images=more, duration=[100, 200, 300], loop=2)
        a.save(d / "still.webp", exif=exif, xmp=xmp, lossless=True)
        a.save(d / "moving.webp", exif=exif.tobytes(), xmp=xmp, lossless=True, **moving)
        a.save(d / "still.png", pnginfo=text)
        a.save(d / "moving.png", exif=exif.tobytes(), pnginfo=text, **moving)
        a.save(d / "comment.jpg", comment=b"SECRET")
        a.save(d / "phone.jpg", format="MPO", exif=exif.tobytes(), save_all=True, append_images=more[:1])     # 2枚目の画像が入ったスマホの写真
        names = ("still.webp", "moving.webp", "still.png", "moving.png", "comment.jpg", "phone.jpg")
        self.post("photo", "\n\n".join(f"![x]({n})" for n in names))
        self.build()

        def frames(path):
            with Image.open(path) as im:
                return im.info.get("loop"), [(f.convert("RGB").tobytes(), f.info.get("duration")) for f in ImageSequence.Iterator(im)]
        for n in names:
            with self.subTest(n=n):
                self.assertIn(b"SECRET", (d / n).read_bytes())
                out = self.root / "dist/media/photo" / n
                self.assertNotIn(b"SECRET", out.read_bytes())
                with Image.open(out) as im:
                    self.assertEqual((len(im.getexif()), im.size), (0, (40, 20)))
                if not n.endswith(".jpg"):
                    self.assertEqual(frames(out), frames(d / n))
        with Image.open(self.root / "dist/media/photo/phone.jpg") as im:
            self.assertEqual(im.format, "JPEG")

    def test_metadata_is_removed_from_gif_and_avif(self):
        d = self.post("photo", "本文です。")
        exif = Image.Exif()
        exif[0x010F] = "SECRET"
        exif.get_ifd(0x8825)[1] = "N"
        xmp = b'<x:xmpmeta xmlns:x="adobe:ns:meta/">SECRET</x:xmpmeta>'
        a, *more = (Image.effect_noise((40, 20), 90).convert("RGB") for _ in range(3))
        moving = dict(save_all=True, append_images=more, duration=[100, 200, 300])
        a.save(d / "still.avif", exif=exif, xmp=xmp)
        a.save(d / "moving.avif", exif=exif, xmp=xmp, **moving)
        note = lambda kind: (16).to_bytes(4, "big") + kind + b"SECRET!!"
        (d / "extra.avif").write_bytes((d / "still.avif").read_bytes() + note(b"uuid") + note(b"free"))
        a.save(d / "still.gif", comment=b"SECRET")
        a.save(d / "moving.gif", comment=b"SECRET", loop=2, disposal=2, **moving)
        gif = (d / "moving.gif").read_bytes()
        at = gif.index(b"\x21\xff\x0bNETSCAPE2.0")            # XMP は、長さを付けずに書き、最後に下り階段の目印を置く決まり
        ladder = b"\x01" + bytes(range(255, -1, -1)) + b"\0"
        (d / "xmp.gif").write_bytes(gif[:at] + b"\x21\xff\x0bXMP DataXMP" + xmp + ladder + gif[at:] + b"SECRET")
        shutil.copy(d / "still.gif", d / "wrong-name.jpg")
        shutil.copy(d / "still.avif", d / "wrong-name.png")
        a.save(d / "other-name.jfif", format="JPEG", comment=b"SECRET")
        names = sorted(f.name for f in d.iterdir() if f.suffix != ".md")
        self.post("photo", "\n\n".join(f"![x]({n})" for n in names))
        for n in names:
            shutil.copy(d / n, self.root / "static" / n)
        self.build()

        def look(path):
            with Image.open(path) as im:
                return im.format, im.size, im.info.get("loop"), [(f.convert("RGB").tobytes(), f.info.get("duration"), getattr(f, "disposal_method", None)) for f in ImageSequence.Iterator(im)]
        for n in names:
            for out in (self.root / "dist/media/photo" / n, self.root / "dist" / n):
                with self.subTest(out=out.relative_to(self.root).as_posix()):
                    self.assertIn(b"SECRET", (d / n).read_bytes())
                    self.assertNotIn(b"SECRET", out.read_bytes())
                    with Image.open(out) as im:
                        self.assertEqual((len(im.getexif()), {"comment", "xmp", "exif"} & im.info.keys()), (0, set()))
                    if not n.endswith(".jfif"):
                        self.assertEqual(look(out), look(d / n))
        self.assertEqual([len(look(self.root / "dist" / n)[3]) for n in ("moving.gif", "xmp.gif", "moving.avif")], [3, 3, 3])

    def test_photos_that_cannot_be_cleaned_stop_the_build(self):
        self.build()
        before = self.read("index.html")
        d = self.post("photo", "本文です。")
        picture = Image.effect_noise((40, 20), 90)
        picture.save(d / "cut.gif", comment=b"SECRET")
        picture.save(d / "cut.avif")
        for n in ("cut.gif", "cut.avif"):
            (d / n).write_bytes((d / n).read_bytes()[:-20])
        self.post("photo", "[x](cut.gif) [y](cut.avif)")
        static = self.root / "static"
        picture.save(static / "scan.tiff")
        shutil.copy(static / "scan.tiff", static / "renamed.jpg")
        (static / "phone.heic").write_bytes(b"\0\0\0\x18ftypheic\0\0\0\0mif1heic" + b"SECRET")
        (static / "broken.gif").write_bytes(b"SECRET")
        (static / "clip.mp4").write_bytes(b"\0\0\0\x18ftypisom\0\0\0\0isommp42")
        self.stops("photo/cut.gif", "photo/cut.avif", "static/scan.tiff", "static/renamed.jpg", "static/phone.heic", "static/broken.gif")
        with self.assertRaises(BlogError) as got:
            self.build()
        self.assertNotIn("clip.mp4", str(got.exception))
        self.assertEqual(self.read("index.html"), before)
        self.assertIn("scan.tiff", self.build(preview=True))
        self.assertFalse((self.root / "dist/scan.tiff").exists())

    def test_disclosure_on_fixed_pages(self):
        self.config("domains: []", "domains: [af.example.org]")
        f = self.root / "pages/about.md"
        plain = f.read_text(encoding="utf-8")
        self.build()
        self.assertNotIn('class="disclosure"', self.read("about/index.html"))
        for link in ("[買う](https://af.example.org/a)", ":::product\nname: x\nlink: https://example.org/a\n:::"):
            f.write_text(f"{plain}\n{link}\n", encoding="utf-8")
            self.build()
            self.assertEqual(self.read("about/index.html").count("アフィリエイト広告が含まれています"), 1)

    def test_new_refuses_names_that_cannot_be_published(self):
        def new(slug):
            return subprocess.run([sys.executable, "blog.py", "new", slug, "--title", "x"], cwd=self.root, capture_output=True, text=True,
                                  encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        for slug in ("2026", "category", "page", "search", "static", "media", "feed", "a/b", "-x"):
            with self.subTest(slug=slug):
                self.assertNotEqual(new(slug).returncode, 0)
                self.assertFalse((self.root / "posts" / slug).exists())
        self.assertEqual(new("2026-review").returncode, 0)

    def test_affiliate_links_are_labelled(self):
        self.config("domains: []", "domains: [af.example.org]")
        self.post("ad", "[買う](https://x.af.example.org/a)")
        self.post("no-ad", "[見る](https://notaf.example.org/a)")
        self.build()
        self.assertIn("アフィリエイト広告が含まれています", self.read("ad/index.html"))
        self.assertIn('rel="sponsored noopener"', self.read("ad/index.html"))
        self.assertNotIn("アフィリエイト広告が含まれています", self.read("no-ad/index.html"))

    def test_redirects(self):
        self.config("redirects: {}", 'redirects:\n  /古い/: /hello/\n  /a.html: https://example.org/x%20y')
        self.build()
        lines = self.read("_redirects").splitlines()
        self.assertIn("/%E5%8F%A4%E3%81%84/ /hello/ 301", lines)
        self.assertIn("/a.html https://example.org/x%20y 301", lines)
        self.assertIn('RewriteRule "^古い/?$" "/hello/" [R=301,NE,L]', self.read(".htaccess"))
        self.assertIn(r'"https://example.org/x\%20y" [R=301,NE,L]', self.read(".htaccess"))
        self.assertIn('url=/hello/"', self.read("古い/index.html"))
        self.config("/古い/: /hello/", "/hello/: /about/")
        self.stops("転送元 /hello/")

    def test_japanese_urls_and_paging(self):
        for i in range(12):
            self.post(f"記事-{i}")
        self.build()
        self.assertIn("/%E8%A8%98%E4%BA%8B-0/", self.read("category/guide/page/2/index.html") + self.read("category/guide/index.html"))
        self.assertTrue((self.root / "dist/page/2/index.html").exists())

    def test_redirects_stay_inside(self):
        for old in ("/../../escaped/", "/%2e%2e/%2e%2e/escaped/", "/a/%2e%2e%2f%2e%2e/b/", "/a//b/", "/a\\\\b/"):
            with self.subTest(old=old):
                self.config("redirects: {}", f'redirects:\n  "{old}": /hello/')
                with self.assertRaises(BlogError):
                    self.build()
                self.config(f'redirects:\n  "{old}": /hello/', "redirects: {}")
        self.assertFalse((self.root / "escaped").exists() or (self.root.parent / "escaped").exists())

    def test_redirects_must_arrive(self):
        for moves in ({"/a/": "/b/", "/b/": "/a/"}, {"/a/": "/a"}, {"/a.pdf": "/b.pdf"}, {"/a/": f"{self.url}/nai/"}):
            with self.subTest(moves=moves):
                text = "redirects:\n" + "\n".join(f"  {k}: {v}" for k, v in moves.items())
                self.config("redirects: {}", text)
                self.stops("転送 /a")
                self.config(text, "redirects: {}")
        self.config("redirects: {}", "redirects:\n  /a/: /b/\n  /b/: /hello/\n  /c.pdf: https://example.org/c.pdf")
        self.build()

    def test_unsafe_html_is_refused_and_never_written(self):
        bad = ['<img src="/x.png" alt="x" onerror="alert(1)">', '<svg onload="alert(1)"></svg>', '<iframe src="https://evil.example/"></iframe>',
               '<iframe srcdoc="&lt;script&gt;alert(1)&lt;/script&gt;"></iframe>', '<meta http-equiv="refresh" content="0;url=https://evil.example">',
               '<a href="java&#10;script:alert(1)" rel="sponsored">x</a>', '<object data="x"></object>', '<base href="https://evil.example">', '<p style="position:fixed">x</p>']
        for html in bad:
            with self.subTest(html=html):
                self.post("bad", "本文\n\n" + html)
                self.stops("posts/bad/index.md")
                self.build(preview=True)
                self.assertNotRegex(self.read("bad/index.html").split('<div class="prose">')[1].split("</article>")[0], r"(?i)alert|evil|onerror|srcdoc|position:")

    def test_allowed_html_survives(self):
        self.post("ok", '| a | b |\n| --- | ---: |\n| 1 | 2 |\n\n注[^1]\n\n[^1]: 脚注\n\n<iframe src="https://www.youtube.com/embed/x" allowfullscreen></iframe>')
        self.build()
        page = self.read("ok/index.html")
        for part in ('class="align-right"', 'src="https://www.youtube.com/embed/x"', "footnote", 'class="scroll"'):
            self.assertIn(part, page)

    def test_markers_everywhere(self):
        self.post("bad", description="【要確認：数字】")
        self.stops("posts/bad/index.md", "要確認")
        self.post("bad", "![【要確認：場所】](/icon.svg)")
        self.stops("要確認")
        self.post("bad")
        self.config("サイトのお知らせと、短いメモ。", "【要記入】")
        self.stops("blog.yaml")

    def test_broken_draft_does_not_stop(self):
        self.post("bad", "# x\n<script>", draft="true", date="未定", categories=["zzz"], typo="x")
        self.build()

    def test_misspelled_or_unsupported_keys_stop(self):
        self.post("bad", drafts="true")
        self.stops("drafts")
        self.post("bad")
        f = self.root / "pages/about.md"
        f.write_text(f.read_text(encoding="utf-8").replace("order: 1", "date: 2099-01-01"), encoding="utf-8")
        self.stops("固定ページでは date")

    def test_private_files_in_static_stop(self):
        for name in (".env", "backup.sql", "style.css", "index.html"):
            with self.subTest(name=name):
                f = self.root / "static" / name
                f.write_text("x")
                self.stops(f"static/{name}")
                f.unlink()

    def test_links_to_outside_files_stop(self):
        secret = self.root.parent / "secret.txt"
        secret.write_text("SECRET")
        try:
            (self.root / "static/a.txt").symlink_to(secret)
        except OSError:
            self.skipTest("リンクを作れない環境")
        self.stops("static/a.txt")
        (self.root / "static/a.txt").unlink()
        self.post("bad", image="../../../secret.txt")
        self.stops("secret.txt")
        (self.post("bad", "[x](a.txt)") / "a.txt").symlink_to(secret)
        self.stops("a.txt")

    def test_unclear_draft_stops(self):
        for lines in ("draft:", 'draft: ""', "draft: true\ndraft: false", "draft: [true]"):
            with self.subTest(lines=lines):
                f = self.post("bad") / "index.md"
                f.write_text(f.read_text(encoding="utf-8").replace("title:", lines + "\ntitle:", 1), encoding="utf-8")
                self.stops("posts/bad/index.md", "draft")

    def test_own_full_urls_are_followed(self):
        own = self.url
        for moves in ({"/a/": f"{own}/b/", "/b/": f"{own}/a/"}, {"/a/": f"{own}/b/", "/b/": "/a/"}, {"/a/": "/b/", "/b/": f"{own}/nai/"},
                      {"/a/": "http://BLOG.example.net:80/b/", "/b/": f"{own}:443/a/?x=1"}, {"/a/": "/b/index.html", "/b/": "/a/"}):
            with self.subTest(moves=moves):
                text = "redirects:\n" + "\n".join(f"  {k}: {v}" for k, v in moves.items())
                self.config("redirects: {}", text)
                self.stops("転送 /a")
                self.config(text, "redirects: {}")
        self.config("redirects: {}", f"redirects:\n  /a/: {own}/hello/\n  /b/: https://example.org/b/\n  /c/: /hello/?u=https://example.org/")
        self.build()
        self.assertIn("/a/ /hello/ 301", self.read("_redirects"))
        self.assertIn("/b/ https://example.org/b/ 301", self.read("_redirects"))

    def test_slash_only_redirect_is_explained(self):
        self.config("redirects: {}", "redirects:\n  /hello: /hello/")
        self.stops("末尾の / の違いだけ")

    def test_broken_settings_stop(self):
        f = self.root / "blog.yaml"
        good = f.read_text(encoding="utf-8")
        self.post("bad", "TODO: 直す")
        line = next(x for x in good.splitlines() if x.startswith("markers:"))
        for new, word in (('markers: "TODO:"', "markers"), ("markers:", "markers"), ("markers: [[x]]", "markers"), ("marker: []", "marker"), ("", "TODO:"),
                          (line + "\nmarkers: []", "markers"), (line + "\nembeds: x", "embeds"), (line + "\naccent: [x]", "accent")):
            with self.subTest(new=new):
                text = good
                for key in ("embeds", "accent"):
                    if f"\n{key}:" in new:             # 2回書いた誤りではなく、形の誤りを見る
                        text = re.sub(rf"(?m)^{key}:.*\n", "", text)
                f.write_text(text.replace(line, new), encoding="utf-8")
                self.stops(word)
        f.write_text(good.replace("domains: []", "domains: example.org"), encoding="utf-8")
        self.stops("domains")

    def test_wrong_types_are_explained(self):
        f = self.root / "blog.yaml"
        good = yaml.load(f.read_text(encoding="utf-8"), yaml.BaseLoader)
        for key in ("name", "description", "color"):
            for value in (["x"], {"a": "b"}, []):
                with self.subTest(key=key, value=value):
                    bad = json.loads(json.dumps(good))
                    bad["categories"]["guide"][key] = value
                    f.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
                    self.stops("guide", key)
        for url in ("https://[x", "https://blog.example.net:x"):
            f.write_text(yaml.safe_dump({**good, "url": url}, allow_unicode=True), encoding="utf-8")
            self.stops("url")
        f.write_text(yaml.safe_dump(good, allow_unicode=True), encoding="utf-8")
        for value in ([["guide"]], [{"a": "b"}], {"a": "b"}):
            self.post("bad", categories=value)
            self.stops("posts/bad/index.md", "categories")

    def test_embed_address_tricks_stop(self):
        ok = "https://www.youtube.com"
        for src in ("https://evil.example\\@www.youtube.com/embed/x", "https://evil@www.youtube.com/x", f"{ok}:8443/x", f"{ok}\\x", "/\\evil.example/x",
                    "//evil.example/x", "/&#9;/evil.example/x", "http://www.youtube.com/x", "https:/evil.example/x", f"{ok}.evil.example/x"):
            with self.subTest(src=src):
                self.post("bad", f'本文\n\n<iframe src="{src}"></iframe>')
                self.stops("posts/bad/index.md", "embeds")
                self.build(preview=True)
                self.assertNotRegex(self.read("bad/index.html").split('<div class="prose">')[1].split("</article>")[0], r"<iframe[^>]*src")

    def test_missing_video_and_audio_stop(self):
        for html in ('<video src="/nai.mp4"></video>', '<video src="nai.mp4"></video>', '<video src="/icon.svg" poster="/nai.png"></video>',
                     '<audio src="/nai.mp3"></audio>', '<video><source src="nai.mp4"></video>'):
            with self.subTest(html=html):
                self.post("bad", "本文\n\n" + html)
                self.stops("nai.")
        (self.post("bad", '本文\n\n<video src="a.mp4" controls></video>') / "a.mp4").write_bytes(b"x")
        self.build()
        self.assertIn('src="/media/bad/a.mp4"', self.read("bad/index.html"))
        self.assertTrue((self.root / "dist/media/bad/a.mp4").is_file())

    def test_example_url_is_refused(self):
        self.config(self.url, "https://example.com")
        with self.assertRaises(BlogError):
            load_config(self.root)

    def test_upgrade_keeps_content(self):
        (self.root / "blog.py").write_text("old")
        self.config("posts_per_page: 10", "posts_per_page: 3")
        commit(self.root)
        got = run("new_site.py", self.root, "--upgrade", "--discard-edits")
        self.assertEqual(got.returncode, 0)
        self.assertLess(got.stdout.index("pip install -r requirements.txt"), got.stdout.index("blog.py preview"))
        self.assertIn("posts_per_page: 3", (self.root / "blog.yaml").read_text(encoding="utf-8"))
        self.assertNotEqual((self.root / "blog.py").read_text(encoding="utf-8"), "old")

    def test_another_ai_can_take_over(self):
        """スキルがなくても、AGENTS.md から手順書にたどり着ける。古いブログには、案内を足すように伝える。"""
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        named = re.findall(r"`(blogkit/guide/[\w-]+\.md)`", agents)
        self.assertGreaterEqual(len(named), 4)
        for f in named:
            self.assertRegex((self.root / f).read_text(encoding="utf-8"), "[ぁ-ん]")
        for f in (self.root / "blogkit/guide").glob("*.md"):
            self.assertNotIn("references/", f.read_text(encoding="utf-8"))
        commit(self.root)
        self.assertNotIn("AGENTS.md", run("new_site.py", self.root, "--upgrade").stdout)
        (self.root / "AGENTS.md").write_text("# 前の版\n", encoding="utf-8")
        shutil.rmtree(self.root / "blogkit/guide")
        commit(self.root)
        self.assertIn("AGENTS.md", run("new_site.py", self.root, "--upgrade").stdout)
        self.assertTrue((self.root / named[0]).exists())

    def test_failed_upgrade_is_undone(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        import new_site
        before = {f.name: f.read_bytes() for f in (self.root / "blogkit").iterdir() if f.is_file()}
        (self.root / "blog.py").write_text("old")
        commit(self.root)
        rename = Path.rename

        def broken(self, target):
            if self.name == "requirements.txt" and self.parent.name == "new":
                raise OSError("書けない")
            return rename(self, target)
        with mock.patch.object(Path, "rename", broken), self.assertRaises(OSError):
            new_site.upgrade(self.root, discard=True)
        self.assertEqual({f.name: f.read_bytes() for f in (self.root / "blogkit").iterdir() if f.is_file()}, before)
        self.assertEqual((self.root / "blog.py").read_text(), "old")
        self.assertTrue((self.root / "requirements.txt").exists())

    def test_upgrade_waits_until_it_can_be_undone(self):
        def refused(word, *args):
            before = contents(self.root)
            got = run("new_site.py", self.root, "--upgrade", *args)
            self.assertNotEqual(got.returncode, 0)
            self.assertIn(word, got.stderr)
            self.assertEqual(contents(self.root), before)
        refused("コミットしてから")                                  # git の外
        commit(self.root)
        self.assertEqual(run("new_site.py", self.root, "--upgrade").returncode, 0)
        with (self.root / "blogkit/cards.py").open("a", encoding="utf-8") as f:
            f.write("# mine\n")
        refused("コミットしてから", "--discard-edits")               # 書き換えて、記録していない
        commit(self.root)
        refused("blogkit/cards.py")
        (self.root / "blogkit/installed.json").unlink()
        commit(self.root)
        refused("控えがなく")
        self.assertEqual(run("new_site.py", self.root, "--upgrade", "--discard-edits").returncode, 0)
        record = self.root / "blogkit/installed.json"
        record.write_text(record.read_text(encoding="utf-8").replace(VERSION, "99.0.0"), encoding="utf-8")
        commit(self.root)
        refused("99.0.0", "--discard-edits")

    def test_upgrade_keeps_newer_packages(self):
        f = self.root / "requirements.txt"
        text = f.read_text(encoding="utf-8")
        ours = re.search(r"Jinja2==\S+", text)[0]
        f.write_text(text.replace(ours, "Jinja2==99.0.1").replace(re.search(r"nh3==\S+", text)[0], "nh3==0.0.1") + "extra-package==1.0\n", encoding="utf-8")
        commit(self.root)
        self.assertEqual(run("new_site.py", self.root, "--upgrade").returncode, 0)
        self.assertEqual(f.read_text(encoding="utf-8"), text.replace(ours, "Jinja2==99.0.1") + "extra-package==1.0\n")

    def test_changes(self):
        self.post("moved")
        self.post("gone")
        commit(self.root)
        clean = changes(self.root)
        self.assertIn("増えるURL: 0\n中身が変わるURL: 0\n消えるURL: 0", clean)
        (self.root / "posts/moved").rename(self.root / "posts/arrived")
        shutil.rmtree(self.root / "posts/gone")
        self.config("redirects: {}", "redirects:\n  /moved/: /arrived/")
        self.post("hello", "直した本文です。", categories=["notes"])
        got = changes(self.root)
        self.assertRegex(got, r"増えるURL: 1\n  /arrived/\n")
        self.assertRegex(got, r"消えるURL: 1\n  /gone/\n")
        self.assertIn("  /hello/\n", got)
        self.assertFalse((self.root / "dist").exists())
        for wrong in ("no-such", "--output=x"):
            with self.assertRaises(BlogError):
                changes(self.root, wrong)

    def test_revised_posts_need_a_new_date(self):
        self.post("held", "前。", draft="true")
        commit(self.root)
        self.post("hello", "直した本文です。", categories=["notes"])
        self.post("held", "後。")
        got = changes(self.root)
        self.assertIn("updated", got)
        self.assertIn("  posts/hello/index.md", got)
        self.assertNotIn("posts/held", got)
        self.post("hello", "直した本文です。", categories=["notes"], updated="2027-01-05 09:00")
        self.assertNotIn("updated", changes(self.root))

    def test_changes_without_a_history(self):
        with self.assertRaises(BlogError):
            changes(self.root)

    def test_names_that_git_would_ignore(self):
        self.post("preview")
        commit(self.root)
        self.assertIn("posts/preview/index.md", git(self.root, "ls-files"))

    def test_leftovers_of_wrangler_stay_out(self):
        """スキルのフォルダで動かした Wrangler の控えを写すと、新しいブログが別のアカウントにつながる。"""
        left = SKILL / "assets/site/.wrangler"
        if not left.exists():
            self.addCleanup(left.rmdir)
            left.mkdir()
        self.addCleanup((left / "x.json").unlink)
        (left / "x.json").touch()
        dest = self.root.parent / "new"
        self.assertEqual(run("new_site.py", dest, "--name", "x").returncode, 0)
        self.assertFalse((dest / ".wrangler").exists())

    def test_worker_name(self):
        for url, name in (("https://my-blog.someone.workers.dev", "my-blog"), ("https://blog.example.net", "blog-example-net")):
            with tempfile.TemporaryDirectory() as d:
                run("new_site.py", Path(d) / "x", "--name", "x", "--url", url)
                self.assertIn(f'"name": "{name}"', (Path(d) / "x/wrangler.jsonc").read_text(encoding="utf-8"))

    def test_cloudflare_can_build_by_itself(self):
        """Cloudflare の画面からつないだときは、wrangler がこの命令で作ってから送る。"""
        text = (self.root / "wrangler.jsonc").read_text(encoding="utf-8")
        settings = json.loads(re.sub(r"(?m)^\s*//.*$", "", text))
        self.assertEqual(settings["build"]["command"], "python blog.py build")
        self.assertIs(settings["preview_urls"], False)      # マージ前のものに、住所を付けない
        self.assertEqual(settings["previews"], {})         # ないと wrangler preview が止まり、PRに×が付く
        for guide in ("references/hosting.md", "references/ja/hosting.md"):
            self.assertIn(f'"command": "{settings["build"]["command"]}"', (SKILL / guide).read_text(encoding="utf-8"))

    def test_who_publishes_to_cloudflare(self):
        """GitHub Actions が送るのは on のときだけ。hook では作り直しを頼むだけで、PR では何もしない。"""
        job = yaml.safe_load((SKILL / "assets/hosting/cloudflare/deploy.yml").read_text(encoding="utf-8"))["jobs"]["blog"]
        send, ask = (next(s for s in job["steps"] if word in s.get("run", "")) for word in ("wrangler", "curl"))

        def runs(step, event, mode, ref="refs/heads/main"):
            for part in (job, step):
                rule = part["if"].replace("&&", " and ").replace("||", " or ")
                for name, value in (("github.event_name", event), ("github.ref", ref), ("vars.BLOG_DEPLOY", mode)):
                    rule = rule.replace(name, repr(value))
                if not eval(rule, {"__builtins__": {}}):
                    return False
            return True

        for event in ("pull_request", "push", "schedule", "workflow_dispatch"):
            for mode in ("", "off", "on", "hook"):
                with self.subTest(event=event, mode=mode):
                    self.assertEqual(runs(send, event, mode), mode == "on" and event != "pull_request")
                    self.assertEqual(runs(ask, event, mode), mode == "hook" and event in ("schedule", "workflow_dispatch"))
                    self.assertFalse(runs(send, event, mode, "refs/heads/other") or runs(ask, event, mode, "refs/heads/other"))
        self.assertNotIn("secrets.", ask["run"])            # 住所は環境変数で渡し、命令の文に書かない

    def test_existing_folder_is_not_touched(self):
        self.assertNotEqual(run("new_site.py", self.root, "--name", "x").returncode, 0)


class ArtifactsCase(SiteCase):
    """GitHub を使わない形。Cloudflare の代わりに、手元の空の置き場所を使う。"""

    def setUp(self):
        super().setUp()
        shutil.rmtree(self.root)
        made = run("new_site.py", self.root, "--name", "x", "--url", self.url, "--host", "cloudflare-artifacts")
        self.assertEqual(made.returncode, 0, made.stderr)
        for f in (self.root / "pages").iterdir():
            f.write_text(re.sub(r"【要記入[^】]*】", "書きました。", f.read_text(encoding="utf-8")), encoding="utf-8")
        self.store = self.root.parent / "store.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.store)], check=True)
        self.address = f"https://{'a' * 32}.artifacts.cloudflare.net/git/default/my-blog.git"
        self.asked = []

        def wrangler(*args, account=""):
            self.asked.append((*args, account))
            return {"plaintext": "art_v2_x_secret?expires=1"} if args[0] == "issue-token" else {"remote": self.address}
        env = {"GIT_CONFIG_GLOBAL": str(self.root.parent / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "config", "--file", env["GIT_CONFIG_GLOBAL"], f"url.{self.store.as_posix()}.insteadOf", self.address], check=True)
        for p in (mock.patch.object(artifacts, "ROOT", self.root), mock.patch.object(artifacts, "wrangler", wrangler), mock.patch.dict(os.environ, env)):
            p.start()
            self.addCleanup(p.stop)

    def live(self):
        got = subprocess.run(["git", "-C", str(self.store), "rev-parse", "--verify", "-q", "main"], capture_output=True, text=True)
        return got.stdout.strip()

    def refused(self, word, call, *args):
        before = self.live()
        with self.assertRaises(BlogError) as got:
            call(*args)
        self.assertIn(word, " ".join(got.exception.problems))
        self.assertEqual(self.live(), before)

    def head(self):
        return git(self.root, "rev-parse", "HEAD").strip()


class ArtifactsTest(ArtifactsCase):
    def test_only_what_was_approved_is_published(self):
        self.refused("create", artifacts.publish)
        artifacts.create("my-blog")
        self.refused("もう origin", artifacts.create, "other")
        commit(self.root)
        self.assertIn(self.head()[:7], artifacts.publish())
        self.assertEqual(self.live(), "")                                   # 見せるだけでは送らない
        artifacts.publish(self.head()[:7])
        self.assertEqual(self.live(), self.head())
        self.refused("git switch", artifacts.save)
        git(self.root, "switch", "-q", "-c", "draft")
        self.post("second")
        self.refused("コミットしていない", artifacts.publish, self.head()[:7])
        commit(self.root)
        shown = self.head()[:7]
        self.assertIn("/second/", artifacts.publish())
        self.post("second", "あとから足した文。")
        commit(self.root)
        for wrong in (shown, self.head()[:3]):
            self.refused("了承されたもの", artifacts.publish, wrong)
        before = self.live()
        artifacts.save()
        self.assertEqual(self.live(), before)
        self.assertIn("draft", git(self.store, "branch"))
        artifacts.publish(self.head())
        self.assertEqual(self.live(), self.head())

    def test_failed_check_and_newer_main_stop(self):
        artifacts.create("my-blog")
        commit(self.root)
        artifacts.publish(self.head())
        first = self.head()
        self.post("second", "【要確認：数字】")
        commit(self.root)
        self.refused("要確認", artifacts.publish, self.head())
        self.post("second")
        commit(self.root)
        artifacts.publish(self.head())
        git(self.root, "switch", "-q", "-c", "old", first)
        self.post("third")
        commit(self.root)
        self.refused("git merge origin/main", artifacts.publish, self.head())

    def test_continue_elsewhere(self):
        artifacts.create("my-blog")
        commit(self.root)
        artifacts.publish(self.head())
        other = self.root.parent / "other"
        artifacts.clone("my-blog", other)
        self.assertEqual(git(other, "rev-parse", "HEAD").strip(), self.head())
        self.refused("空ではありません", artifacts.clone, "my-blog", other)

    def test_keys_are_short_and_stay_out_of_files(self):
        artifacts.create("my-blog")
        commit(self.root)
        artifacts.publish(self.head())
        self.assertIn(("issue-token", "my-blog", "--scope", "read", "--ttl", "600", "a" * 32), self.asked)
        self.assertIn(("issue-token", "my-blog", "--scope", "write", "--ttl", "600", "a" * 32), self.asked)
        for f in self.root.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"art_v2_x_secret", f.read_bytes(), f)
        asked = len(self.asked)
        for other in ("https://github.com/a/b.git", "https://" + "a" * 32 + ".artifacts.cloudflare.net.example.com/git/default/x.git", "http" + self.address[5:]):
            with self.assertRaises(BlogError):
                artifacts.with_key(other, "write")
        self.assertEqual(len(self.asked), asked)

    def test_no_github(self):
        self.assertFalse((self.root / ".github").exists())
        self.assertIn('"name": "blog-example-net"', (self.root / "wrangler.jsonc").read_text(encoding="utf-8"))
        for language, word in (("ja", "GitHub は使わない"), ("en", "GitHub is not used"), ("zh-CN", "GitHub is not used")):
            dest = self.root.parent / language
            self.assertEqual(run("new_site.py", dest, "--name", "x", "--host", "cloudflare-artifacts", "--language", language).returncode, 0)
            text = (dest / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn(word, text)
            self.assertNotIn("GitHub は使わない" if language != "ja" else "GitHub is not used", text)

    def test_nearly_full(self):
        with mock.patch.object(artifacts, "git", lambda *a, **k: "count: 1\nsize: 1024\nin-pack: 1\npacks: 1\nsize-pack: 27000\nprune-packable: 0"):
            self.assertIn("27MB", artifacts.room()[0])


class PhotosTest(ArtifactsCase):
    """画像を KV に置く形。KV の代わりに、手元の入れ物を使う。"""

    def setUp(self):
        super().setUp()
        self.kv, self.calls = {}, []

        def run(root, *args, account=""):
            self.calls.append(args[:3])
            if args[:3] == ("kv", "namespace", "create"):
                return '{"kv_namespaces": [{"binding": "X", "id": "%s"}]}' % ("b" * 32)
            content = json.loads(Path(args[3]).read_text(encoding="utf-8"))
            self.assertEqual((args[5], account), ("b" * 32, "a" * 32))
            if args[2] == "put":
                self.kv.update({x["key"]: x["value"] for x in content})
                return "Success!"
            self.assertLessEqual(len(content), 100)
            return json.dumps({k: self.kv.get(k) for k in content})
        for p in (mock.patch.object(photos.wrangler, "run", run), mock.patch.object(photos, "WAIT", 0)):
            p.start()
            self.addCleanup(p.stop)
        artifacts.create("my-blog")
        self.photo("cats", "a.JPG", "red")
        self.post("cats", "![猫](a.JPG)")
        commit(self.root)

    def photo(self, slug, name, color):
        f = self.root / "posts" / slug / name
        f.parent.mkdir(exist_ok=True)
        Image.new("RGB", (8, 8), color).save(f)
        return f

    def store_photos(self):
        artifacts.keep_photos()
        commit(self.root)
        artifacts.publish()
        artifacts.publish(self.head())

    def test_photos_leave_git_and_come_back(self):
        self.store_photos()
        self.assertNotIn("a.JPG", git(self.root, "ls-files"))
        self.assertFalse([f for f in git(self.root, "ls-files").split() if f.lower().endswith(photos.KINDS)])
        self.assertEqual(self.head(), self.live())
        other = self.root.parent / "other"
        artifacts.clone("my-blog", other)
        self.assertEqual(contents(other / "posts"), contents(self.root / "posts"))
        self.assertEqual(git(other, "status", "--porcelain"), "")
        calls = len(self.calls)
        self.build()
        artifacts.photos.pull(self.root)
        self.assertEqual(len(self.calls), calls)                                # そろっていれば、KV に聞かない

    def test_going_back_brings_the_old_photo(self):
        self.store_photos()
        red = (self.root / "posts/cats/a.JPG").read_bytes()
        self.photo("cats", "a.JPG", "blue")
        self.photo("dogs", "b.png", "green")
        self.post("dogs", "![犬](b.png)")
        commit(self.root)
        self.refused("photos", artifacts.publish)                               # 入れ忘れ
        artifacts.keep_photos()
        commit(self.root)
        self.assertIn("/media/cats/a.JPG", changes(self.root))
        git(self.root, "revert", "--no-edit", "HEAD", "HEAD~1")
        artifacts.keep_photos()                                                 # 戻したものを、また入れない
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertEqual((self.root / "posts/cats/a.JPG").read_bytes(), red)
        self.assertFalse((self.root / "posts/dogs").exists())
        self.build()

    def test_own_photos_are_never_lost(self):
        self.store_photos()
        first = self.head()
        self.photo("cats", "a.JPG", "blue")
        artifacts.keep_photos()
        commit(self.root)
        mine = self.photo("cats", "a.JPG", "green")                             # まだ入れていないうちに、前へ戻す
        kept = mine.read_bytes()
        git(self.root, "switch", "-q", "-c", "old", first)
        with self.assertRaises(BlogError) as got:
            self.build()
        self.assertIn("a.JPG", str(got.exception))
        self.assertEqual(mine.read_bytes(), kept)

    def test_deleted_photo_needs_a_decision(self):
        self.store_photos()
        f = self.root / "posts/cats/a.JPG"
        red = f.read_bytes()
        f.unlink()
        self.refused("--restore", artifacts.publish)
        artifacts.keep_photos(restore=True)
        self.assertEqual(f.read_bytes(), red)
        f.unlink()
        self.post("cats", "文だけ。")
        artifacts.keep_photos()
        self.assertNotIn("a.JPG", (self.root / "photos.json").read_text(encoding="utf-8"))
        self.assertTrue(self.kv)                                                # KV からは消さない
        self.build()

    def test_missing_or_broken_photo_stops(self):
        self.store_photos()
        f = self.root / "posts/cats/a.JPG"
        f.unlink()
        (self.root / photos.PLACED).unlink()
        kept = dict(self.kv)
        for bad in ({}, {k: "AAAA" for k in kept}):
            self.kv.clear()
            self.kv.update(bad)
            with self.assertRaises(BlogError):
                self.build()
            self.assertFalse(f.exists())
        self.kv.update(kept)
        self.build()

    def test_list_cannot_point_elsewhere(self):
        self.store_photos()
        good = (self.root / "photos.json").read_text(encoding="utf-8")
        for bad in ("posts/../blog.png", "theme/a.png", "posts/cats/index.md", "/etc/a.png", "posts//a.png"):
            (self.root / "photos.json").write_text(good.replace("posts/cats/a.JPG", bad), encoding="utf-8")
            with self.subTest(bad), self.assertRaises(BlogError):
                photos.pull(self.root)

    def test_many_photos_go_in_small_batches(self):
        sizes = photos._batches({str(n): 1000 for n in range(250)})
        self.assertEqual([len(b) for b in sizes], [100, 100, 50])
        self.assertEqual(len(photos._batches({"a": photos.BATCH, "b": 1, "c": photos.BATCH})), 3)


class OldUrlTest(SiteCase):
    """WordPressから移したブログで使われているURL。下の階層に置いても同じに動く。"""

    def test_punctuation_in_urls(self):
        for site in ("https://blog.example.net", "https://blog.example.net/sub"):
            with self.subTest(site):
                f = self.root / "blog.yaml"
                f.write_text(re.sub(r"(?m)^url: .*", f'url: "{site}"', f.read_text(encoding="utf-8")).replace("redirects: {}", "redirects:\n  /前、の？/: /猫・犬、どっち？/"), encoding="utf-8")
                self.post("cats", url="/猫・犬、どっち？/")
                self.post("linked", "[次](/猫・犬、どっち？/)")
                self.build()
                self.assertIn("本文です。", self.read("猫・犬、どっち？/index.html"))
                quoted = "/%E7%8C%AB%E3%83%BB%E7%8A%AC%E3%80%81%E3%81%A9%E3%81%A3%E3%81%A1%EF%BC%9F/"
                self.assertIn(f"<loc>{site}{quoted}</loc>", self.read("sitemap.xml"))
                self.assertIn(f'href="{urlsplit(site).path}{quoted}"', self.read("linked/index.html"))
                self.assertIn(quoted, self.read("前、の？/index.html"))

    def test_urls_that_cannot_work(self):
        for url in ("/a b/", "/a　b/", "/a\\b/", "/a%20b/", "/a?b/", "/a#b/", '/a"b/', "/a'b/", "/a<b/", "/a&b/", "/a*b/", "/a:b/", "/a|b/", "/../a/", "/a/./b/", "/a//b/", "/a", "a/", "/", "/a\u200bb/", "/a\u202eb/"):
            self.post("bad", url=url)
            with self.subTest(url):
                self.stops("posts/bad/index.md", "url")

    def test_old_feed_address_is_a_feed(self):
        self.build()
        self.assertEqual(self.read("feed/index.html"), self.read("feed.xml"))
        self.assertIn("application/rss+xml", self.read("feed/.htaccess"))
        self.assertIn("/feed /feed.xml 301", self.read("_redirects"))
        self.config("redirects: {}", "redirects:\n  /feed/: /hello/")
        self.build()
        self.assertIn("/hello/", self.read("feed/index.html"))
        self.assertFalse((self.root / "dist/feed/.htaccess").exists())

    def test_every_post_in_templates(self):
        self.config("posts_per_page: 10", "posts_per_page: 1")
        base = self.root / "theme/base.html"
        base.write_text(base.read_text(encoding="utf-8").replace("</body>", "<i>{{ all_posts | map(attribute='slug') | sort | join(',') }}</i></body>"), encoding="utf-8")
        self.build()
        self.assertIn("<i>first-publish,hello,writing-guide</i>", self.read("index.html"))

    def test_page_kept_out_of_search(self):
        (self.root / "pages/thanks.md").write_text("---\ntitle: 送りました\nmenu: false\nnoindex: true\n---\n\nありがとうございます。\n", encoding="utf-8")
        self.build()
        self.assertIn('content="noindex"', self.read("thanks/index.html"))
        self.assertNotIn("/thanks/", self.read("sitemap.xml"))
        self.assertNotIn('content="noindex"', self.read("about/index.html"))
        self.post("post", noindex="true")
        self.stops("noindex")


class OldBlogTest(unittest.TestCase):
    """前の版で作り、見た目と設定を変えたブログ（old-blogs/）が、新しくしても壊れず、戻せて、控えから作り直せる。"""

    def build(self, root):
        got = subprocess.run([sys.executable, "blog.py", "build"], cwd=root, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(got.returncode, 0, got.stderr)
        return contents(root / "dist")

    def test_upgrade_go_back_and_restore(self):
        for saved in sorted((SKILL / "tests/old-blogs").glob("*.zip")):
            with self.subTest(saved.stem), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve() / "blog"
                zipfile.ZipFile(saved).extractall(root)
                commit(root)
                source, site = contents(root), self.build(root)
                got = run("new_site.py", root, "--upgrade")
                self.assertEqual(got.returncode, 0, got.stderr)
                self.assertIn(f"{saved.stem} → {VERSION}", got.stdout)
                mine = lambda files: {k: v for k, v in files.items() if not k.startswith(("blogkit/", "dist/")) and k not in ("blog.py", "requirements.txt")}
                self.assertEqual(mine(contents(root)), mine(source))
                new = self.build(root)
                self.assertEqual(set(site) - set(new), set())                       # 公開済みのURLが残る
                self.assertIn("MY THEME", new["hello/index.html"].decode())
                self.assertEqual(new["old-post/index.html"], site["old-post/index.html"])
                commit(root)
                git(root, "bundle", "create", str(root.parent / "blog.bundle"), "--all")
                git(root.parent, "clone", "-q", "-b", "main", "blog.bundle", "restored")
                self.assertEqual(self.build(root.parent / "restored"), new)          # 控えだけから作り直せる
                git(root, "revert", "--no-edit", "HEAD")
                self.assertEqual(contents(root, "dist"), source)
                self.assertEqual(self.build(root), site)                             # 前の版に戻せる


class SubfolderTest(SiteCase):
    url = "https://someone.github.io/my-blog"

    def test_links_have_the_folder(self):
        self.config("redirects: {}", "redirects:\n  /old/: /hello/")
        self.build()
        for name in ("index.html", "hello/index.html", "writing-guide/index.html"):
            for link in re.findall(r'(?:href|src)="(/[^"]*)"', self.read(name)):
                self.assertTrue(link.startswith("/my-blog/"), link)
        self.assertIn("url=/my-blog/hello/", self.read("old/index.html"))
        self.assertIn("https://someone.github.io/my-blog/hello/", self.read("feed.xml"))


class CardsTest(unittest.TestCase):
    def test_cards(self):
        got = render("前\n\n:::point\n**大事**\n:::\n\n```\n:::point\n```\n", T)
        self.assertIn('<div class="card point"><p class="card-label">ポイント</p><p><strong>大事</strong></p></div>', got)
        self.assertEqual(got.count("card point"), 1)
        for bad in (":::point\nx", ":::", ":::zzz\nx\n:::", ":::point\n:::", ":::product\nname: x\n:::"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render(bad, T)

    def test_product_is_escaped(self):
        got = render(":::product\nname: <b>x</b>\nlink: https://a.example/?a=1&b=\"2\n:::", T)
        self.assertNotIn("<b>x", got)
        self.assertIn('href="https://a.example/?a=1&amp;b=&quot;2"', got)


class FakeFTP:
    dash_a = True
    denied = ()
    blind = ""          # 一覧を断るときの返事

    def __init__(self, files):
        self.files, self.log, self.where = dict(files), [], ""

    def pwd(self):
        return "/" + self.where

    def cwd(self, path):
        self.where = path.strip("/") if path.startswith("/") else f"{self.where}/{path}".strip("/")

    def nlst(self, *args):
        if self.blind:
            raise ftplib.error_perm(self.blind)
        if args and not self.dash_a:
            raise ftplib.error_perm("550 No such file or directory.")
        here = self.where + "/" if self.where else ""
        return [".", ".."] + sorted({n[len(here):].split("/")[0] for n in self.files if n.startswith(here)})

    def retrbinary(self, cmd, write):
        if cmd[5:] not in self.files:
            raise ftplib.error_perm("550 ない")
        write(self.files[cmd[5:]])

    def mkd(self, _):
        pass

    def storbinary(self, cmd, data):
        self.files[cmd[5:]] = data.read()

    def rename(self, a, b):
        self.files[b] = self.files.pop(a)
        self.log.append(b)

    def delete(self, name):
        if name in self.denied or name not in self.files:
            raise ftplib.error_perm("550 Permission denied or not found")
        del self.files[name]


class FtpTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        for n in ("index.html", "404.html", "style.css", "_redirects", *(f"p{i}.html" for i in range(30))):
            (self.dist / n).write_text(n)

    def test_other_folders_are_not_touched(self):
        for dash_a in (True, False):   # 「-a」を受け付けないサーバーもある
            server = FakeFTP({"wp-config.php": b"x"})
            server.dash_a = dash_a
            with self.assertRaises(SystemExit):
                ftp.deploy(server, self.dist)
            self.assertEqual(server.files, {"wp-config.php": b"x"})

    def test_only_changes_are_sent(self):
        server = FakeFTP({})
        ftp.deploy(server, self.dist)
        self.assertNotIn("_redirects", server.files)
        self.assertEqual((server.log[1], server.log[-2]), ("style.css", "index.html"))
        server.files["mine.txt"] = b"keep"
        (self.dist / "p1.html").unlink()
        (self.dist / "style.css").write_text("new")
        self.assertEqual(ftp.deploy(server, self.dist), (1, 1))
        self.assertNotIn("p1.html", server.files)
        self.assertIn("mine.txt", server.files)
        self.assertEqual(ftp.deploy(server, self.dist), (0, 0))

    def test_interrupted_send_is_finished_next_time(self):
        server = FakeFTP({})
        ftp.deploy(server, self.dist)
        (self.dist / "style.css").write_text("new")
        (self.dist / "p2.html").write_text("new")
        store, sent = server.storbinary, []

        def broken(cmd, data):
            sent.append(cmd)
            if len(sent) == 3:
                raise OSError("切れた")
            store(cmd, data)
        server.storbinary = broken
        self.assertRaises(OSError, ftp.deploy, server, self.dist)
        server.storbinary = store
        ftp.deploy(server, self.dist)
        self.assertEqual((server.files["style.css"], server.files["p2.html"]), (b"new", b"new"))

    def test_refused_delete_fails_and_is_retried(self):
        (self.dist / "old").mkdir()
        (self.dist / "old/index.html").write_text("x")
        server = FakeFTP({})
        ftp.deploy(server, self.dist)
        (self.dist / "old/index.html").unlink()
        (self.dist / "p1.html").unlink()
        server.denied = ("old/index.html",)
        with self.assertRaises(SystemExit) as got:
            ftp.deploy(server, self.dist)
        self.assertIn("old/index.html", str(got.exception))
        self.assertNotIn("p1.html", server.files)
        self.assertIn("old/index.html", json.loads(server.files[ftp.MANIFEST]))
        server.denied = ()
        self.assertEqual(ftp.deploy(server, self.dist), (0, 1))
        self.assertNotIn("old/index.html", server.files)

    def test_unconfirmed_delete_fails_and_is_kept(self):
        for reply in ("550 No permission to list.", "550 No such file or directory.", "550 Permission denied."):
            with self.subTest(reply=reply):
                (self.dist / "p1.html").write_text("x")
                server = FakeFTP({})
                ftp.deploy(server, self.dist)
                (self.dist / "p1.html").unlink()
                server.denied, server.blind = ("p1.html",), reply
                with self.assertRaises(SystemExit) as got:
                    ftp.deploy(server, self.dist)
                self.assertIn("p1.html", str(got.exception))
                self.assertIn("p1.html", json.loads(server.files[ftp.MANIFEST]))

    def test_unreadable_folder_is_not_taken_as_empty(self):
        server = FakeFTP({"wp-config.php": b"x"})
        server.blind = "550 No permission to list."
        self.assertRaises(ftplib.error_perm, ftp.deploy, server, self.dist)
        self.assertEqual(server.files, {"wp-config.php": b"x"})
        empty = FakeFTP({})
        empty.blind = "550 No files found."
        ftp.deploy(empty, self.dist)
        self.assertIn("index.html", empty.files)

    def test_already_gone_is_fine(self):
        server = FakeFTP({})
        ftp.deploy(server, self.dist)
        (self.dist / "p1.html").unlink()
        del server.files["p1.html"]
        self.assertEqual(ftp.deploy(server, self.dist), (0, 1))
        self.assertNotIn("p1.html", json.loads(server.files[ftp.MANIFEST]))

    def test_broken_record_stops(self):
        for record in (b"[]", b"x", b'{"../wp-config.php": ""}', b'{"/etc/x": ""}', b'{"a": 1}'):
            with self.subTest(record=record):
                server = FakeFTP({ftp.MANIFEST: record})
                self.assertRaises(SystemExit, ftp.deploy, server, self.dist)
                self.assertEqual(server.files, {ftp.MANIFEST: record})

    def test_small_sites_are_protected_too(self):
        for f in self.dist.glob("p*.html"):
            f.unlink()
        for i in range(5):
            (self.dist / f"q{i}.html").write_text("x")
        server = FakeFTP({})
        ftp.deploy(server, self.dist)      # 8件
        for i in range(5):
            (self.dist / f"q{i}.html").unlink()
        self.assertRaises(SystemExit, ftp.deploy, server, self.dist)

    def test_mass_delete_is_refused(self):
        server = FakeFTP({})
        ftp.deploy(server, self.dist)
        for i in range(25):
            (self.dist / f"p{i}.html").unlink()
        with self.assertRaises(SystemExit):
            ftp.deploy(server, self.dist)
        self.assertIn("p3.html", server.files)
        ftp.deploy(server, self.dist, allow_mass_delete=True)
        self.assertNotIn("p3.html", server.files)


class FakeWordPress(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        base = f"http://{self.headers['Host']}"
        path = self.path.split("?")[0]
        item = lambda i, slug, link, body, **kw: {"id": i, "slug": slug, "link": base + link, "date": "2025-03-04T05:06:07", "modified": "2025-04-01T00:00:00",
                                                  "title": {"rendered": "A &amp; B"}, "content": {"rendered": body, "protected": False}, **kw}
        body = f'<h1>x</h1><p>本文 <a href="{base}/about-us/">紹介</a></p><img src="{base}/wp-content/uploads/a.png" srcset="b.png 2x"><script>ad()</script>'
        body += '<a name="mark"></a><a href="#mark">目印へ</a><a href="/news?x=1#y">末尾に / のないリンク</a><a href="/?p=6">番号のリンク</a>'
        body += ('<img src="/wp-content/uploads/a.png" onerror="alert(1)"><svg onload="alert(1)"></svg><iframe src="https://video.example/1"></iframe>'
                 '<iframe srcdoc="alert(1)"></iframe><meta http-equiv="refresh" content="0;url=https://evil.example"><a href="javascript:alert(1)">x</a>'
                 '<img src="/wp-content/uploads/moved.png"><img src="/wp-content/uploads/fake.png"><a href="/wp-content/uploads/a.svg">svg</a>'
                 '<img src="/wp-content/uploads/%2e%2e/%2e%2e/%2e%2e/out.png">')
        data = {
            "/wp-json/wp/v2/categories": [{"id": 5, "slug": "%e9%9b%bb%e6%b0%97", "name": "電気 &amp; 水", "link": f"{base}/topics/denki/"}],
            "/wp-json/wp/v2/posts": [item(1, "one", "/2025/03/one/", body, categories=[5],
                                          _embedded={"wp:featuredmedia": [{"source_url": f"{base}/wp-content/uploads/top.png"}]}), item(2, "two", "/two/", "<p>前の番号のURL</p>", categories=[5]),
                                     item(4, "news", "/news", "<p id=\"y\">末尾に / がない</p>", categories=[5]), item(5, "deep", "/2024/deep", "<p>x</p>", categories=[5]),
                                     item(6, "number", "/?p=6", "<p>番号のURL</p>", categories=[5])],
            "/wp-json/wp/v2/pages": [item(3, "about-us", "/about-us/", "<p>紹介</p>"), item(7, "list", "/list.html", "\n")]}
        if self.server.plain:                # パーマリンクが「基本」のサイト
            path = "/wp-json" + parse_qs(urlsplit(self.path).query).get("rest_route", [""])[0] if path == "/" else path.replace("/wp-json", "/none")
        if path in data:
            out, kind = json.dumps(data[path]).encode(), "application/json"
        elif path == "/wp-content/uploads/moved.png":
            self.send_response(302)
            self.send_header("Location", self.server.inner + "/secret.png")
            return self.end_headers()
        elif path == "/wp-content/uploads/fake.png":
            out, kind = b"<html>x</html>", "image/png"
        elif path in ("/wp-content/uploads/a.png", "/wp-content/uploads/top.png", "/secret.png"):
            self.server.seen.append(path)
            out, kind = (SKILL / "assets/site/posts/writing-guide/sample.png").read_bytes(), "image/png"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("X-WP-TotalPages", "1")
        self.end_headers()
        self.wfile.write(out)


class DesignChangeTest(SiteCase):
    """デザインを変えて送る間、どの時点で止めても、サーバーにある全部のページが、自分のデザインを読めている。"""
    url = "https://blog.example.net/sub"

    def pages(self, files):
        """ページごとに、読んでいる CSS と JS の中身。"""
        found = {}
        for name, data in files.items():
            if name.endswith(".html"):
                refs = re.findall(r"""<(?:link rel="stylesheet" href|script src)="/sub/([^"]+)""", data.decode())
                found[name] = (data, [files.get(r) for r in refs])
        return found

    def test_old_pages_keep_their_design_while_sending(self):
        (self.root / "static/fonts").mkdir()
        extra = self.root / "static/fonts/head.css"
        extra.write_text("/* 1 */")
        head = self.root / "theme/head-extra.html"
        head.write_text(head.read_text(encoding="utf-8") + '<link rel="stylesheet" href="{{ \'/fonts/head.css\' | url }}">', encoding="utf-8")
        server, seen, case = FakeFTP({}), [], self
        with contextlib.redirect_stdout(io.StringIO()):
            self.build()
            ftp.deploy(server, self.root / "dist")
            before = self.pages(server.files)
            self.assertEqual(len(before["index.html"][1]), 3)
            self.assertNotIn(None, before["index.html"][1])
            for f in (extra, self.root / "theme/style.css", self.root / "theme/site.js"):
                f.write_text(f.read_text(encoding="utf-8") + "/* 2 */", encoding="utf-8")
            base = self.root / "theme/base.html"
            base.write_text(base.read_text(encoding="utf-8").replace("<body", "<body data-new", 1), encoding="utf-8")
            self.build()
            after = self.pages(contents(self.root / "dist"))
            self.assertNotEqual(before["index.html"], after["index.html"])

            class Watched(FakeFTP):
                def check(self):
                    for name, got in case.pages(self.files).items():
                        case.assertIn(got, (before.get(name), after.get(name)), name)
                    seen.append(1)

                def rename(self, a, b):
                    super().rename(a, b)
                    self.check()

                def delete(self, name):
                    super().delete(name)
                    self.check()
            live = Watched(server.files)
            ftp.deploy(live, self.root / "dist")
        self.assertGreater(len(seen), 10)
        self.assertEqual(self.pages(live.files), after)
        self.assertEqual(sum(bool(re.fullmatch(r"style\.\w+\.css", n)) for n in live.files), 1)      # 古いものは残らない

    def test_design_change_is_not_shown_as_every_page(self):
        commit(self.root)
        f = self.root / "theme/style.css"
        f.write_text(f.read_text(encoding="utf-8") + "/* 2 */", encoding="utf-8")
        self.assertIn("増えるURL: 0\n中身が変わるURL: 1\n  /sub/style.css\n消えるURL: 0", changes(self.root))


class ImportTest(SiteCase):
    def test_import_then_build(self):
        inner, server = (http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeWordPress) for _ in range(2))
        for x in (inner, server):
            x.seen, x.plain, x.inner = [], False, f"http://127.0.0.1:{inner.server_port}"
            threading.Thread(target=x.serve_forever, daemon=True).start()
            self.addCleanup(x.server_close)
            self.addCleanup(x.shutdown)
        got = run("import_wordpress.py", f"http://127.0.0.1:{server.server_port}", "--into", self.root)
        self.assertEqual(got.returncode, 0, got.stderr)
        report = (self.root / "import-report.md").read_text(encoding="utf-8")
        for note in ("script を外した", "埋め込みを外した", "ほかのサイトへの転送", "fake.png（種類と中身が合わない", "a.svg（取り込まない種類", "out.png"):
            self.assertIn(note, report)
        self.assertEqual(inner.seen, [])     # 転送先の内部サーバーには、つないでいない
        self.assertEqual({f.name for f in (self.root / "static").rglob("*.png")}, {"a.png", "top.png"})
        blocks = [yaml.safe_load(b) for b in re.findall(r"```yaml\n(.*?)```", report, re.S)]
        self.assertEqual(blocks[1]["redirects"], {"/topics/denki/": "/category/電気/"})
        self.config("categories:\n", "categories:\n" + "\n".join(re.search(r"categories:\n(.*?)\n```", report, re.S)[1].splitlines()) + "\n")
        self.config("redirects: {}", "redirects:\n  /topics/denki/: /category/電気/")
        self.stops("a.svg")                  # 取り込まなかったファイルへのリンクは、直すまで公開できない
        f = self.root / "posts/one/index.html"
        f.write_text(re.sub(r"<a [^>]*a\.svg[^>]*>svg</a>", "", f.read_text(encoding="utf-8")), encoding="utf-8")
        self.assertIn("末尾に / のないURLがある", report)
        self.build()
        self.assertIn("末尾に / がない", self.read("news/index.html"))
        self.assertTrue((self.root / "dist/2024/deep/index.html").is_file())
        page = self.read("2025/03/one/index.html")
        self.assertIn("A &amp; B", page)
        self.assertIn('href="/about-us/"', page)
        for part in ('<a id="mark"', 'href="/news/?x=1#y"', 'href="/number/"', 'uploads/top.png"'):
            self.assertIn(part, page)
        self.assertFalse((self.root / "pages/list.html").exists())
        self.assertIn("pages/list：本文が空", report)
        self.assertIn('src="/wp-content/uploads/a.png"', page)
        self.assertNotIn("srcset", page)
        self.assertNotRegex(page.split('<div class="prose">')[1].split("</article>")[0], r"(?i)ad\(\)|alert|onerror|srcdoc|<iframe|evil|<svg")
        self.assertIn('href="https://video.example/1"', page)


    def test_plain_permalinks(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeWordPress)
        server.seen, server.plain, server.inner = [], True, "http://127.0.0.1:1"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        got = run("import_wordpress.py", f"http://127.0.0.1:{server.server_port}", "--into", self.root)
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("番号のURL", (self.root / "posts/number/index.html").read_text(encoding="utf-8"))


class FileKindTest(unittest.TestCase):
    def test_mp3_without_id3(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        from import_wordpress import right_kind
        frame = b"\xff\xfb\x90\x64" + bytes(413)          # MPEG-1、128kbps、44.1kHz。1つ417バイト
        self.assertTrue(right_kind("a.mp3", frame * 3))
        self.assertTrue(right_kind("a.mp3", b"ID3" + bytes(20)))
        for bad in (frame, frame + b"<html>" * 200, b"<html>", b""):
            self.assertFalse(right_kind("a.mp3", bad))


JAPANESE = re.compile(r"[ぁ-んァ-ヶ一-龠]")


class EnglishTest(SiteCase):
    def setUp(self):
        self.addCleanup(say.use, "ja")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "blog"
        self.made = run("new_site.py", self.root, "--name", "Leaf Notes", "--url", self.url, "--language", "en", "--timezone", "America/New_York")
        self.assertEqual(self.made.returncode, 0, self.made.stderr)

    def test_site_and_messages_have_no_japanese(self):
        self.assertNotRegex(self.made.stdout, JAPANESE)
        for f in ("blog.yaml", "AGENTS.md", *(x.relative_to(self.root) for d in ("posts", "pages") for x in (self.root / d).rglob("*.md"))):
            self.assertNotRegex((self.root / f).read_text(encoding="utf-8"), JAPANESE, f)
        self.stops("pages/about.md: ", "[FILL IN")
        for f in (self.root / "pages").iterdir():
            f.write_text(re.sub(r"\[FILL IN[^\]]*\]", "Written.", f.read_text(encoding="utf-8")), encoding="utf-8")
        self.assertIn("Wrote 3 post(s)", self.build())
        for f in (self.root / "dist").rglob("*"):
            if f.suffix in (".html", ".xml", ".json", ".txt") or f.name == ".htaccess":
                self.assertNotRegex(f.read_text(encoding="utf-8"), JAPANESE, f)

    def test_broken_settings_are_explained_in_the_right_language(self):
        f = self.root / "blog.yaml"
        f.write_text(f.read_text(encoding="utf-8") + "\nname: twice\n", encoding="utf-8")
        self.stops("Could not read blog.yaml", "is written twice")

    def test_starter_matches_japanese(self):
        ja, en = SKILL / "assets/site", SKILL / "assets/site-en"
        self.assertEqual({k for k in yaml.safe_load((ja / "blog.yaml").read_text(encoding="utf-8"))}, {k for k in yaml.safe_load((en / "blog.yaml").read_text(encoding="utf-8"))})
        for f in ("posts", "pages"):
            self.assertEqual(*({x.relative_to(d).as_posix() for x in (d / f).rglob("*.md")} for d in (ja, en)))


class ChineseTest(SiteCase):
    def test_pages_are_in_chinese(self):
        """zh-CN で作ると、画面の文は中国語、見本とメッセージは英語になり、そのまま組み立てられる。"""
        self.addCleanup(say.use, "ja")
        with tempfile.TemporaryDirectory() as tmp:
            self.root = Path(tmp).resolve() / "blog"
            made = run("new_site.py", self.root, "--name", "绿叶笔记", "--url", self.url, "--language", "zh-CN", "--timezone", "Asia/Shanghai")
            self.assertEqual(made.returncode, 0, made.stderr)
            self.assertNotRegex(made.stdout, JAPANESE)
            for f in (self.root / "pages").iterdir():
                f.write_text(re.sub(r"\[FILL IN[^\]]*\]", "已填写。", f.read_text(encoding="utf-8")), encoding="utf-8")
            self.assertIn("Wrote 3 post(s)", self.build())
            page = (self.root / "dist/hello/index.html").read_text(encoding="utf-8")
            for text in ('<html lang="zh-CN">', "阅读约 1 分钟", "搜索文章"):
                self.assertIn(text, page)
            for f in (self.root / "dist").rglob("*.html"):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"[ぁ-んァ-ヶ]", f)

    def test_page_text_has_the_same_keys(self):
        """画面の文は、どの言語でも、同じ名前と同じ差し込み（{n} など）がそろっている。"""
        def shape(value):
            return {k: shape(v) for k, v in value.items()} if isinstance(value, dict) else sorted(re.findall(r"\{\w+\}", value))
        first, *others = (shape(yaml.safe_load(f.read_text(encoding="utf-8"))) for f in sorted((SKILL / "assets/site/theme").glob("strings.*.yaml")))
        self.assertEqual(len(others), 2)
        for other in others:
            self.assertEqual(other, first)


class TranslationTest(unittest.TestCase):
    def test_every_message_has_both_languages(self):
        """日本語の文は、say() の1つ目か、「日本語 / English」の形か、作業中の印だけ。"""
        for f in [*(SKILL / "assets/site").rglob("*.py"), *(SKILL / "scripts").glob("*.py")]:
            tree = ast.parse(f.read_text(encoding="utf-8"))
            fine = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "say":
                    fine.update(id(x) for x in ast.walk(node.args[0]))
                    for x in ast.walk(node.args[1]):
                        if isinstance(x, ast.Constant) and isinstance(x.value, str):
                            self.assertNotRegex(x.value, JAPANESE, f"{f.name}:{x.lineno}")
                elif isinstance(node, ast.Expr):                        # 説明のための文字列
                    fine.add(id(node.value))
                elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "MARKERS":
                    fine.update(id(x) for x in ast.walk(node.value))
            for x in ast.walk(tree):
                if isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in fine and " / " not in x.value:
                    self.assertNotRegex(x.value, JAPANESE, f"{f.name}:{x.lineno}")

    def test_guides_match(self):
        """日本語と英語の手順書と、中国語の README で、見出し、手順の数、命令、設定の名前、リンク先がそろっている。"""
        pairs = [("SKILL.ja.md", "SKILL.md"), ("README.ja.md", "README.md"), ("README.zh-CN.md", "README.md"), ("docs/getting-started.ja.md", "docs/getting-started.md"), *((f"references/ja/{f.name}", f"references/{f.name}") for f in (SKILL / "references").glob("*.md"))]
        self.assertEqual(len(pairs), 4 + len(list((SKILL / "references/ja").glob("*.md"))))
        for ja, en in pairs:
            with self.subTest(ja=ja, en=en):
                a, b = ((SKILL / x).read_text(encoding="utf-8").split("\n# ", 1)[-1] for x in (ja, en))
                a = re.sub(r"(?m)^> \*\*如果读者在中国大陆.*", "", a)   # 中国語版だけにある、中国本土での公開の注意
                self.assertNotRegex(re.sub(r"日本語の利用者.*|ブログを公開する|合同会社アルミ|\[日本語\]|\[简体中文\]", "", b), JAPANESE)
                for name, pattern in (("見出し", r"(?m)^#+(?= )"), ("手順", r"(?m)^\d+\.(?= )"), ("箇条書き", r"(?m)^ *-(?= )"), ("コード", r"(?m)^ *```")):
                    self.assertEqual(re.findall(pattern, a), re.findall(pattern, b), name)
                for name, pattern in (("命令", r"(?<![\w-])--[a-z][\w-]+"), ("設定", r"\b[A-Z]+_[A-Z_]+\b"), ("リンク", r"\]\((https?://[^)]+)\)"), ("版", r"\b\d+\.\d+(?:\.\d+)?\b")):
                    skip = {"--language", "--timezone"}
                    self.assertEqual(set(re.findall(pattern, a)) - skip, set(re.findall(pattern, b)) - skip, name)


class SkillFileTest(unittest.TestCase):
    def test_changing_hosts_explains_every_blank(self):
        """公開先をあとから変えるときに手で埋める所が、手順書に全部書いてある。"""
        blanks = {b for f in (SKILL / "assets/hosting").rglob("*") if f.is_file() for b in re.findall(r"__[A-Z]+__", f.read_text(encoding="utf-8"))}
        self.assertTrue(blanks)
        for guide in ("references/hosting.md", "references/ja/hosting.md"):
            text = (SKILL / guide).read_text(encoding="utf-8")
            self.assertEqual({b for b in blanks if b not in text}, set(), guide)

    def test_trial_forms_match(self):
        """感想の入力フォームは、日本語と中国語で、質問・必須・選択肢の数がそろっている。"""
        folder = SKILL / ".github" / "ISSUE_TEMPLATE"
        if not folder.exists():
            self.skipTest("no .github")
        ja, zh = (yaml.safe_load((folder / f).read_text(encoding="utf-8")) for f in ("trial-report.yml", "trial-report.zh-CN.yml"))
        shape = lambda form: [(q["type"], q.get("id"), q.get("validations"), sorted(q["attributes"]), len(q["attributes"].get("options", []))) for q in form["body"]]
        self.assertEqual(shape(ja), shape(zh))
        self.assertEqual(set(ja), set(zh))
        self.assertNotRegex(str(zh), r"[ぁ-んァ-ヶ]")

    def test_license_travels_with_the_blog(self):
        self.assertEqual((SKILL / "LICENSE").read_text(), (SKILL / "assets/site/blogkit/LICENSE").read_text())

    def test_skill_md(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        front = yaml.safe_load(text.split("---")[1])
        self.assertEqual(front["name"], SKILL.name)
        self.assertRegex(front["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(front["description"]), 1024)
        for link in re.findall(r"`((?:references|scripts|assets)/[\w./-]+)`", text + (SKILL / "SKILL.ja.md").read_text(encoding="utf-8")):
            self.assertTrue((SKILL / link).exists(), link)
        self.assertEqual(front["metadata"]["version"], VERSION)
        plugin = SKILL / ".claude-plugin" / "plugin.json"
        if plugin.exists():
            self.assertEqual(json.loads(plugin.read_text(encoding="utf-8"))["version"], front["metadata"]["version"])


if __name__ == "__main__":
    unittest.main()
