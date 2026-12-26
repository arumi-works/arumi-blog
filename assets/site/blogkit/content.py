"""記事と固定ページを読み、本文をHTMLにして、公開できる状態かを確かめる。"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from bs4 import BeautifulSoup, NavigableString
from PIL import Image, ImageOps

from .cards import render
from .config import Config, read_yaml
from .safety import clean, inside, inspect, site_path

SLUG = re.compile(r"\w[\w-]*")
RESERVED = {"category", "page", "search", "static", "media", "feed"}
KEYS = {"title", "description", "image", "draft", "url"}
EXTRA = {"post": {"date", "updated", "categories"}, "page": {"order", "menu"}}
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
_FRONT = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
_BARE_URL = re.compile(r"https?://[^\s<>\"'、。，．（）「」『』【】)]+")


@dataclass
class Entry:
    kind: str                       # post / page
    slug: str
    title: str
    url: str
    body: str = ""
    text: str = ""
    description: str = ""
    date: dt.datetime | None = None
    updated: dt.datetime | None = None
    categories: list[dict] = field(default_factory=list)
    toc: list[tuple[str, str]] = field(default_factory=list)
    image: str = ""
    sponsored: bool = False
    status: str = ""                # preview のときだけ：下書き・予約
    minutes: int = 1
    order: int = 0
    menu: bool = True
    assets: dict[str, Path] = field(default_factory=dict)   # サイト内のパス → 元のファイル


def _date(value: str, cfg: Config) -> dt.datetime:
    d = dt.datetime.fromisoformat(value.strip())
    return d.astimezone(cfg.tz) if d.tzinfo else d.replace(tzinfo=cfg.tz)


def _flag(value: str) -> bool:
    if str(value).lower() not in ("true", "false", "yes", "no"):
        raise ValueError(f"draft と menu は true か false にしてください（いまは「{value}」）。使わないなら、行ごと消してください")
    return value.lower() in ("true", "yes")


def _same_domain(host: str, domains: list[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def _linkify(soup: BeautifulSoup) -> None:
    """本文にそのまま書かれたURLを、リンクにする。"""
    for node in list(soup.find_all(string=_BARE_URL)):
        if type(node) is not NavigableString or node.find_parent(["a", "code", "pre", "script", "style", "textarea"]):
            continue
        parts, last = [], 0
        for m in _BARE_URL.finditer(node):
            a = soup.new_tag("a", href=m[0])
            a.string = m[0]
            parts += [NavigableString(node[last:m.start()]), a]
            last = m.end()
        node.replace_with(*parts, NavigableString(node[last:]))


def _asset(entry: Entry, folder: Path, ref: str, problems: list[str]) -> str:
    """記事のフォルダに一緒に置いたファイルを、サイトのパスに変える。"""
    try:
        path = inside(folder, unquote(ref.split("#")[0].split("?")[0]))
        if not path.is_file():
            raise ValueError
    except (ValueError, OSError):
        problems.append(f"「{ref}」が {folder.name}/ にありません")
        return ref
    where = f"/media/{entry.slug}/{path.relative_to(folder.resolve()).as_posix()}"
    entry.assets[where] = path
    return where


def static_file(cfg: Config, where: str) -> Path | None:
    """static/ に置いたファイル。なければ None。"""
    try:
        path = inside(cfg.root / "static", site_path(where).lstrip("/"))
    except ValueError:
        return None
    return path if path.is_file() else None


def _body(entry: Entry, source: Path, text: str, cfg: Config, problems: list[str]) -> None:
    soup = BeautifulSoup(render(text, cfg.t) if source.suffix == ".md" else text, "html.parser")
    folder = source.parent

    def asset(ref: str) -> str:
        return _asset(entry, folder, ref, problems)

    if soup.find("h1"):
        problems.append("本文に大見出し（# や h1）があります。題名は自動で出るので、本文は ## から始めてください")
    for cell in soup.find_all(["td", "th"], style=True):   # Markdownの表の、右寄せ・中央寄せ
        m = re.fullmatch(r"text-align:\s*(left|right|center);?", cell["style"].strip())
        if m:
            del cell["style"]
            cell["class"] = [*(cell.get("class") or []), f"align-{m[1]}"]
    problems += inspect(soup, cfg.embeds)
    _linkify(soup)

    for img in soup.find_all("img"):
        src = img.get("src", "")
        if not re.match(r"https?://|//|data:", src):
            where = src if src.startswith("/") else asset(src)
            file = entry.assets.get(where) or static_file(cfg, where)
            if not file:
                if src.startswith("/"):
                    problems.append(f"画像「{src}」が static/ にありません")
            elif file.suffix.lower() in IMAGES:
                try:
                    with Image.open(file) as im:
                        img["width"], img["height"] = ImageOps.exif_transpose(im).size
                    entry.image = entry.image or where
                except (OSError, Image.DecompressionBombError):
                    problems.append(f"画像「{src}」を開けません")
            img["src"] = cfg.href(unquote(where))
        if img.get("alt") is None or (source.suffix == ".md" and not img["alt"].strip()):
            problems.append(f"画像「{src}」に説明（alt）がありません")
        img["loading"] = "lazy"
        parent = img.parent
        if parent.name == "p" and len([c for c in parent.contents if str(c).strip()]) == 1:
            parent.name = "figure"
            if img.get("title"):
                cap = soup.new_tag("figcaption")
                cap.string = img["title"]
                del img["title"]
                parent.append(cap)

    for a in soup.find_all("a", href=True):
        link = a["href"].strip()
        try:
            parts = urlsplit(link)
        except ValueError:
            continue                        # inspect が知らせる
        if "sponsored" in (a.get("rel") or []) or _same_domain((parts.hostname or "").lower(), cfg.affiliate_domains):
            entry.sponsored = True
            a["rel"] = "sponsored noopener"
        elif parts.scheme in ("http", "https"):
            a["rel"] = "noopener"
        elif link.startswith("/") and not link.startswith("//"):
            a["href"] = cfg.href(unquote(link))
        elif not parts.scheme and not link.startswith(("#", "//")):
            a["href"] = cfg.href(asset(link))

    for tag in soup.find_all(["video", "audio", "source"]):
        for key in ("src", "poster"):
            ref = (tag.get(key) or "").strip()
            if ref and not re.match(r"[A-Za-z][\w+.-]*:|//", ref):
                tag[key] = cfg.href(unquote(ref if ref.startswith("/") else asset(ref)))

    for table in soup.find_all("table"):
        if "scroll" not in (table.parent.get("class") or []):
            table.wrap(soup.new_tag("div", attrs={"class": "scroll", "tabindex": "0"}))
    for n, h in enumerate(soup.find_all("h2"), 1):
        h["id"] = h.get("id") or f"section-{n}"
        entry.toc.append((h["id"], h.get_text(" ", strip=True)))

    entry.body = clean(str(soup), cfg.embeds)
    soup = BeautifulSoup(entry.body, "html.parser")
    paragraphs = [p.get_text("", strip=True) for p in soup.find_all("p") if not p.find_parent(class_="card")]
    prose = BeautifulSoup(entry.body, "html.parser")
    for code in prose.find_all(["pre", "code"]):
        code.decompose()
    hidden = [str(x[k]) for x in prose.find_all(True) for k in ("alt", "title", "aria-label") if x.get(k)]
    problems += unfinished("\n".join([entry.title, entry.description, prose.get_text(), *hidden]), cfg)
    if re.search(r"\*\*[^*\n]+\*\*|^\s*#{2,6}\s|^\s*:::", prose.get_text(), re.M):
        problems.append("Markdownの記号（** や ## や :::）が、変わらずに残っています")
    entry.text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    if not entry.text and not soup.find(["img", "iframe", "video", "audio"]):
        problems.append("本文が空です")
    if not entry.description:
        entry.description = _lead(paragraphs)
    # 日本語などは1分500字、空白で区切る言葉は1分220語で数える
    wide = len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", entry.text))
    words = len(re.findall(r"[A-Za-z0-9][\w'-]*", entry.text))
    entry.minutes = max(1, round(wide / 500 + words / 220))


def unfinished(text: str, cfg: Config) -> list[str]:
    """公開される文に残った、作業中の印。"""
    return [f"作業中の印が残っています：{text[text.index(m):][:24].splitlines()[0]}" for m in cfg.markers if m and m in text]


def _lead(paragraphs: list[str], size: int = 110) -> str:
    text = re.sub(r"\s+", " ", " ".join(p for p in paragraphs if p))[:400]
    if len(text) <= size:
        return text
    cut = max(text.rfind(mark, 0, size) for mark in ("。", ". ", "！", "？"))
    return text[:cut + 1].strip() if cut > 40 else text[:size].rstrip() + "…"


def _read(source: Path) -> tuple[dict, str]:
    raw = source.read_text(encoding="utf-8")
    m = _FRONT.match(raw)
    if not m:
        raise ValueError("先頭に --- で囲んだ題名などの欄がありません")
    return read_yaml(m[1]), raw[m.end():]


def _entry(kind: str, slug: str, source: Path, cfg: Config, now: dt.datetime, preview: bool, problems: list[str]) -> Entry | None:
    meta, text = _read(source)
    draft = _flag(meta.get("draft", "false"))
    if draft and not preview:               # 下書きは、日時や中身が書きかけでもよい
        return None
    odd = meta.keys() - KEYS - EXTRA[kind]
    if kind == "page" and odd & {"date", "updated"}:
        problems.append("固定ページでは date を使えません（日時を過ぎてから出す仕組みは記事だけ）。まだ出さないなら draft: true にしてください")
        odd -= {"date", "updated"}
    if odd:
        problems.append(f"知らない項目があります：{'・'.join(sorted(odd))}（使えるのは {'・'.join(sorted(KEYS | EXTRA[kind]))}）")
    if not SLUG.fullmatch(slug) or slug in RESERVED or re.fullmatch(r"\d{4}", slug):
        problems.append("フォルダ（ファイル）の名前がURLに使えません。文字・数字・ハイフンだけにし、category・page・search・media・feed・4桁の年は避けてください")
    lists = [k for k, v in meta.items() if k != "categories" and not isinstance(v, str)]
    if lists:
        raise ValueError(f"{'・'.join(lists)} には、文字を1つだけ書いてください")
    title = meta.get("title", "").strip()
    if not title:
        problems.append("title（題名）が空です")
    url = meta.get("url") or f"/{slug}/"
    if not re.fullmatch(r"/(?:[\w.~-]+/)+", url) or "/../" in url or "/./" in url:
        problems.append(f"url「{url}」は /名前/ の形にしてください")
    status = "draft" if draft else ""
    entry = Entry(kind=kind, slug=slug, title=title, url=url, description=meta.get("description", ""))
    if kind == "post":
        try:
            entry.date = _date(meta.get("date", ""), cfg)
            entry.updated = _date(meta["updated"], cfg) if meta.get("updated") else None
        except ValueError:
            problems.append("date と updated は 2026-01-31 09:00 の形にしてください")
            return None
        if entry.updated and entry.updated < entry.date:
            problems.append("updated が date より前です")
        cats = meta.get("categories") or []
        cats = cats if isinstance(cats, list) else [cats]
        unknown = [c for c in cats if c not in cfg.categories]
        if unknown or not cats:
            problems.append(f"categories は blog.yaml にあるもの（{'・'.join(cfg.categories)}）から選んでください" + (f"：{'・'.join(unknown)}" if unknown else ""))
        entry.categories = [cfg.categories[c] for c in cats if c in cfg.categories]
        status = status or ("scheduled" if entry.date > now else "")
    else:
        order = meta.get("order") or "0"
        entry.order = int(order) if order.lstrip("-").isdigit() else 0
        entry.menu = _flag(meta.get("menu", "true"))
    if status and not preview:
        problems.clear()   # まだ出さないものの間違いで、公開中のサイトの更新を止めない
        return None
    entry.status = status
    if meta.get("image"):
        ref = meta["image"]
        if not ref.startswith("/"):
            entry.image = _asset(entry, source.parent, ref, problems)
        elif static_file(cfg, ref):
            entry.image = ref
        else:
            problems.append(f"image「{ref}」が static/ にありません")
    _body(entry, source, text, cfg, problems)
    return entry


def load(cfg: Config, now: dt.datetime, preview: bool) -> tuple[list[Entry], list[Entry], list[str]]:
    """(記事を新しい順, 固定ページ, 直すところ) を返す。"""
    sources: list[tuple[str, str, Path]] = []
    problems: list[str] = []
    posts = cfg.root / "posts"
    for folder in sorted(p for p in posts.glob("*") if p.is_dir() and not p.name.startswith((".", "_"))):
        found = [folder / n for n in ("index.md", "index.html") if (folder / n).exists()]
        if len(found) != 1:
            problems.append(f"posts/{folder.name}：本文は index.md か index.html の、どちらか1つにしてください")
            continue
        sources.append(("post", folder.name, found[0]))
    for f in sorted((cfg.root / "pages").glob("*")):
        if f.suffix in (".md", ".html") and not f.name.startswith((".", "_")):
            sources.append(("page", f.stem, f))
    entries: list[Entry] = []
    for kind, slug, source in sources:
        mine: list[str] = []
        try:
            inside(cfg.root, source.relative_to(cfg.root).as_posix())
            entry = _entry(kind, slug, source, cfg, now, preview, mine)
        except (ValueError, OSError, yaml.YAMLError) as err:
            mine.append(str(err))
            entry = None
        problems += [f"{source.relative_to(cfg.root).as_posix()}：{x}" for x in mine]
        if entry:
            entries.append(entry)
    return (sorted((x for x in entries if x.kind == "post"), key=lambda x: x.date, reverse=True),
            sorted((x for x in entries if x.kind == "page"), key=lambda x: (x.order, x.slug)), problems)
