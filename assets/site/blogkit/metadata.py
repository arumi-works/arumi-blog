"""画像から、撮影場所・撮った人・書き込みなどの、絵に関係のない情報を消す。

どの種類かは、名前ではなく中身で見分ける。中を最後まで読めないものや、消し方の分からない種類は、そのまま公開せずに ValueError を出す。
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageOps

from .say import say

PHOTOS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")   # 名前がこれなら、中身も画像のはず
HEAD = 256                                                    # 種類を見分けるのに読む長さ
BOXES = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}         # AVIF の、中に箱が並ぶ箱
EMPTY = {b"free", b"skip", b"uuid", b"udta", b"xml ", b"bxml"}  # AVIF の、絵に要らない箱（uuid は XMP や来歴の記録、udta は撮影場所など）
NOTES = {b"udes", b"altt", b"crtt", b"mdft"}                  # AVIF の、絵に付けた文と日時
KEEP = {
    b"": {b"ftyp", b"meta", b"moov", b"mdat"},
    b"meta": {b"hdlr", b"pitm", b"iloc", b"iinf", b"iref", b"iprp", b"idat", b"grpl", b"dinf"},
}
DRAWN = {b"av01", b"grid", b"iovl", b"iden", b"tmap", b"sato"}   # AVIF の、絵そのもの
TOLD = {b"Exif", b"mime", b"uri "}                            # AVIF の、絵の説明（mime は XMP など）


def kind(head: bytes) -> str:
    """中身の始まりから、画像の種類を見分ける。画像でなければ空、情報を消せない種類の写真は OTHER。"""
    if head.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "WEBP"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "GIF"
    if head[4:8] == b"ftyp":
        end = int.from_bytes(head[:4], "big")
        brands = {head[8:12], *(head[i:i + 4] for i in range(16, min(end, len(head)), 4))}
        if brands & {b"avif", b"avis"}:
            return "AVIF"
        if head[8:12] in (b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"hevm", b"hevs", b"mif1", b"msf1", b"crx "):
            return "OTHER"
    if head[:4] in (b"II*\0", b"MM\0*") or head.startswith((b"\xff\x0a", b"\0\0\0\x0cJXL ", b"\0\0\0\x0cjP  ")):
        return "OTHER"
    return ""


def _png(data: bytes) -> bytes:
    """PNG から、撮影情報と文字の書き込みだけを抜く。絵と動きは、そのまま残る。"""
    out, at = [data[:8]], 8
    while at + 12 <= len(data):
        end = at + 12 + int.from_bytes(data[at:at + 4], "big")
        name = data[at + 4:at + 8]
        if name not in (b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"):
            out.append(data[at:end])
        if name == b"IEND":
            break
        at = end
    return b"".join(out)


def _webp(data: bytes) -> bytes:
    """WebP から、絵と動きと色の情報だけを残す。"""
    out, at = [], 12
    while at + 8 <= len(data):
        size = int.from_bytes(data[at + 4:at + 8], "little")
        end = at + 8 + size + size % 2
        name, chunk = data[at:at + 4], data[at:end]
        if name == b"VP8X":
            chunk = chunk[:8] + bytes([chunk[8] & ~0x0C]) + chunk[9:]     # 「撮影情報あり」の印を消す
        if name in (b"VP8X", b"VP8 ", b"VP8L", b"ALPH", b"ANIM", b"ANMF", b"ICCP"):
            out.append(chunk)
        at = end
    body = b"WEBP" + b"".join(out)
    return b"RIFF" + len(body).to_bytes(4, "little") + body


def _gif(data: bytes) -> bytes:
    """GIF から、絵と、動きの速さと、くり返しの回数だけを残す。描き直さないので、画質も変わらない。"""
    def blocks(at: int) -> int:                               # 長さ付きの小さなかたまりが、長さ0まで続く
        while data[at]:
            at += 1 + data[at]
        return at + 1

    colors = lambda flags: 3 << (flags & 7) + 1 if flags & 0x80 else 0
    at = 13 + colors(data[10])
    out, timing = [data[:at]], b""
    while at < len(data) and data[at] != 0x3B:
        start = at
        if data[at] == 0x2C:                                  # 1コマ
            at = blocks(at + 11 + colors(data[at + 9]))
            out += [timing, data[start:at]]
            timing = b""
        elif data[at] == 0x21:
            label, at = data[at + 1], blocks(at + 2)
            if label == 0xF9:                                 # 次のコマの、出す時間と消し方
                timing = data[start:at]
            elif label == 0x01:                               # 文字だけのコマ。ブラウザーは出さない
                timing = b""
            elif label == 0xFF and data[start + 3:start + 14] in (b"NETSCAPE2.0", b"ANIMEXTS1.0") and data[start + 14:start + 16] == b"\x03\x01":
                out.append(data[start:start + 18] + b"\0")    # くり返しの回数
        elif data[at] == 0:                                   # 余分な0を入れるソフトがある
            at += 1
        else:
            raise ValueError
        if at > len(data):
            raise ValueError
    return b"".join(out) + b";"


def _avif(source: bytes) -> bytes:
    """AVIF の、絵に関係のない所を0で埋める。長さを変えないので、絵の置き場所はずれず、画質も変わらない。"""
    data = bytearray(source)

    def number(at: int, size: int) -> int:
        if at + size > len(data):
            raise ValueError
        return int.from_bytes(data[at:at + size], "big")

    def inside(at: int, end: int):
        """並んだ箱の、（種類、箱の始まり、中身の始まり、終わり）。"""
        while at < end:
            size, body = number(at, 4), at + 8
            if size == 1:
                size, body = number(at + 8, 8), at + 16
            stop = at + size if size else end
            if not body <= stop <= end:
                raise ValueError
            yield bytes(data[at + 4:at + 8]), at, body, stop
            at = stop

    def erase(start: int, stop: int) -> None:
        if not 0 <= start <= stop <= len(data):
            raise ValueError
        data[start:stop] = bytes(stop - start)

    def drop(start: int, body: int, stop: int) -> None:
        data[start + 4:start + 8] = b"free"
        erase(body, stop)

    def items(at: int, end: int) -> set[int]:
        """絵の説明の番号を集めて、説明ではない「空き」に変える。"""
        old = data[at] == 0
        told = set()
        for name, _, body, stop in inside(at + (6 if old else 8), end):
            if name != b"infe" or data[body] not in (2, 3):
                raise ValueError
            wide = 2 if data[body] == 2 else 4
            what = body + 4 + wide + 2
            sort = bytes(data[what:what + 4])
            if what + 4 > stop or sort not in DRAWN | TOLD:
                raise ValueError
            if sort in TOLD:
                told.add(number(body + 4, wide))
                data[what:what + 4] = b"free"
            erase(what + 4, stop)                             # 名前と、mime の種類
        return told

    def places(at: int, end: int, told: set[int], idat: int) -> None:
        """絵の説明が置いてある所を、0で埋める。"""
        version = data[at]
        if version > 2:
            raise ValueError
        a, b = data[at + 4], data[at + 5]
        offset, length, base, index = a >> 4, a & 15, b >> 4, b & 15 if version else 0
        wide = 4 if version == 2 else 2
        at += 6

        def take(size: int) -> int:
            nonlocal at
            at += size
            if at > end:
                raise ValueError
            return number(at - size, size)

        for _ in range(take(wide)):
            item = take(wide)
            method = take(2) & 15 if version else 0
            elsewhere, start = take(2), take(base)
            for _ in range(take(2)):
                take(index)
                where, size = start + take(offset), take(length)
                if item not in told:
                    continue
                if elsewhere or method > 1 or not size or (method and not idat):
                    raise ValueError
                where += idat if method else 0
                erase(where, where + size)

    def walk(at: int, end: int, parent: bytes = b"") -> None:
        found = {}
        for name, start, body, stop in inside(at, end):
            if name in EMPTY:
                drop(start, body, stop)
                continue
            if name not in KEEP.get(parent, {name}):
                raise ValueError
            found[name] = body, stop
            if name in BOXES:
                walk(body, stop, name)
            elif name == b"meta":
                walk(body + 4, stop, name)
            elif name == b"iprp":
                for inner, _, first, last in inside(body, stop):
                    for prop, s, b, e in inside(first, last) if inner == b"ipco" else ():
                        if prop in EMPTY | NOTES:
                            drop(s, b, e)
            elif name in (b"mvhd", b"tkhd", b"mdhd"):         # 作った日時と直した日時
                erase(body + 4, body + (20 if data[body] else 12))
            elif name == b"hdlr" and parent == b"mdia" and data[body + 8:body + 12] not in (b"pict", b"auxv"):
                raise ValueError                              # 絵ではない記録（位置の記録など）が付いている
        if b"iinf" in found:
            told = items(*found[b"iinf"])
            if told:
                places(*found[b"iloc"], told, found.get(b"idat", (0, 0))[0])
        if not parent and not found.keys() >= {b"ftyp", b"mdat"}:
            raise ValueError

    walk(0, len(data))
    return bytes(data)


def _redraw(data: bytes) -> bytes:
    """JPEG・PNG・WebP。向きの印を消すと絵が横に倒れるものと、情報の付いた JPEG だけは、描き直す。"""
    with Image.open(io.BytesIO(data)) as im:
        turned = im.getexif().get(0x0112, 1) != 1
        moving = im.format in ("PNG", "WEBP") and getattr(im, "n_frames", 1) > 1
        if im.format in ("PNG", "WEBP") and (moving or not turned):
            return (_png if im.format == "PNG" else _webp)(data)
        # スマホの写真には、2枚目の画像が入った JPEG（MPO）がある。公開するのは1枚目だけ
        tagged = len(im.getexif()) or im.format == "MPO" or any(k.lower() in ("xmp", "exif", "comment", "photoshop") for k in im.info)
        if not tagged:
            return data
        fmt, icc = "JPEG" if im.format == "MPO" else im.format, im.info.get("icc_profile")
        clean = ImageOps.exif_transpose(im)
        clean.info = {}
        out = io.BytesIO()
        clean.save(out, fmt, exif=b"", **({"icc_profile": icc} if icc else {}), **({} if fmt == "PNG" else {"quality": 90}))
        return out.getvalue()


def is_image(path: Path) -> bool:
    """情報を消してから公開するものか。中身か名前の、どちらかが画像ならそうみなす。"""
    with path.open("rb") as f:
        return bool(kind(f.read(HEAD))) or path.suffix.lower() in PHOTOS


def strip(data: bytes, name: str) -> bytes:
    """画像の、公開してよい中身を返す。name は、知らせるときの名前。"""
    what = kind(data[:HEAD])
    if what in ("", "OTHER"):
        raise ValueError(say(f"画像「{name}」は、撮影場所などの情報を消せない種類です。jpg・png・webp のどれかに変換してください（名前の終わりだけを変えても直りません）",
                             f"Location and other metadata cannot be removed from the image \"{name}\", because of its format. Convert it to jpg, png, or webp (renaming it is not enough)"))
    try:
        return {"GIF": _gif, "AVIF": _avif}.get(what, _redraw)(data)
    except (ValueError, LookupError, OSError, SyntaxError, struct.error, Image.DecompressionBombError):
        raise ValueError(say(f"画像「{name}」を最後まで読めず、撮影場所などの情報を消せません。画像のソフトで開いて、保存し直してください",
                             f"Could not read the image \"{name}\" to the end, so its location and other metadata cannot be removed. Open it in an image editor and save it again")) from None
