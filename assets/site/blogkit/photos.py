"""画像を git ではなく Cloudflare KV に置く（実験的）。photos.json があるブログだけで働く。

git に入れるのは、どの画像を使うかの控え（photos.json）だけ。KV では中身の印（SHA-256）を名前にし、上書きも削除もしない。
だから、控えを前に戻せば、画像も前に戻る。画像は今までどおり記事のフォルダや static/ にあり、書き方は変わらない。
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

from . import wrangler
from .config import BlogError
from .safety import inside
from .say import listing, say

LIST = "photos.json"
PLACED = ".photos-placed.json"                                # 手元に置いた画像の控え。人が変えたのか、控えが変わったのかを見分ける
FOLDERS = ("posts", "pages", "static")
KINDS = (".jpg", ".jpeg", ".png", ".webp", ".gif")
IGNORE = "\n# 画像は Cloudflare KV に置く（photos.json） / Photos are kept in Cloudflare KV (photos.json)\n" + "".join(
    f"/{folder}/**/*{''.join(f'[{c}{c.upper()}]' if c.isalpha() else c for c in kind)}\n" for folder in FOLDERS for kind in KINDS) + f"/{PLACED}\n"
ONE = 18 * 1024 * 1024                                        # 1枚の上限。KV は1つ25MiBまでで、文字に直すと3分の4になる
BATCH, BATCH_KEYS = 12 * 1024 * 1024, 100                     # 1回に出し入れする量。取り出しは1回100個まで
FREE_MB, WARN_MB = 1000, 750                                  # 無料で置ける量と、知らせ始める量
TRIES, WAIT = 6, 15                                           # 入れたばかりの画像が、ほかの場所から見えるまで待つ


def _mark(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise BlogError([say(f"{path.name} を読めません。git のマージの印が残っていれば、両方の行を残して消してください。ほかは、git で前のものに戻してください", f"Could not read {path.name}. If it has merge conflict marks, remove the marks and keep the lines of both sides. Otherwise restore it from git")])
    return data


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def load(root: Path) -> dict | None:
    """控えを読んで確かめる。ここに書かれた場所のファイルを置き換えるので、決まった形のものだけを通す。"""
    if not (root / LIST).exists():
        return None
    data = _json(root / LIST)
    files = data.get("files")
    fine = isinstance(files, dict) and all(re.fullmatch(r"[0-9a-f]{32}", str(data.get(k))) for k in ("account", "namespace"))
    for name, value in files.items() if fine else ():
        fine = fine and name.split("/")[0] in FOLDERS and name.lower().endswith(KINDS) and bool(re.fullmatch(r"[0-9a-f]{64} \d+", str(value)))
        try:
            fine = fine and inside(root, name).relative_to(root.resolve()).as_posix() == name
        except ValueError:
            fine = False
    if not fine:
        raise BlogError([say(f"{LIST} の形が違います。git で前のものに戻してください", f"{LIST} is not in the right form. Restore it from git")])
    return data


def here(root: Path) -> dict[str, Path]:
    """手元にある画像。"""
    return {f.relative_to(root).as_posix(): f for folder in FOLDERS for f in sorted((root / folder).rglob("*"))
            if f.suffix.lower() in KINDS and f.is_file() and not f.is_symlink()}


def _batches(sizes: dict[str, int]) -> list[list[str]]:
    out, total = [], 0
    for key, size in sizes.items():
        if not out or total + size > BATCH or len(out[-1]) >= BATCH_KEYS:
            out.append([])
            total = 0
        out[-1].append(key)
        total += size
    return out


def _bulk(root: Path, data: dict, verb: str, content: list) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "bulk.json"
        f.write_text(json.dumps(content), encoding="utf-8")
        return wrangler.run(root, "kv", "bulk", verb, str(f), "--namespace-id", data["namespace"], "--remote", account=data["account"])


def _get(root: Path, data: dict, keys: list[str]) -> dict[str, bytes]:
    """KV から取り出す。印と中身が合わないものは使わない。"""
    found: dict[str, bytes] = {}
    for turn in range(TRIES):
        if turn:
            time.sleep(WAIT)
        out = _bulk(root, data, "get", [k for k in keys if k not in found])
        try:
            values = json.loads(out[out.index("{"):])
        except ValueError:
            raise BlogError([say("KV の返事を読めませんでした", "Could not read the answer from KV")]) from None
        for key in keys:
            value = values.get(key)
            value = value.get("value") if isinstance(value, dict) else value
            if value and key not in found:
                try:
                    photo = base64.b64decode(value, validate=True)
                except ValueError:
                    photo = b""
                if hashlib.sha256(photo).hexdigest() != key:
                    raise BlogError([say(f"KV の画像 {key[:12]} の中身が、入れたときと違います。止めました", f"The photo {key[:12]} in KV is not what was stored. Stopped")])
                found[key] = photo
        if len(found) == len(keys):
            return found
    names = [n for n, v in data["files"].items() if v.split()[0] in set(keys) - found.keys()]
    raise BlogError([say(f"KV に画像がありません：{listing(names[:10])}", f"These photos are not in KV: {listing(names[:10])}")])


def pull(root: Path, restore: bool = False, deleting: bool = False) -> int:
    """控えに合わせて、手元の画像をそろえる。人が変えた画像には触らない。"""
    data = load(root)
    if data is None:
        return 0
    placed, files = _json(root / PLACED), data["files"]
    was = dict(placed)
    need: dict[str, list[str]] = {}
    sizes: dict[str, int] = {}
    clash, lost = [], []
    for name, value in files.items():
        mark, size = value.split()
        f = root / name
        now = _mark(f) if f.is_file() else ""
        if now == mark:
            placed[name] = mark
        elif not now and placed.get(name) == mark and not restore:
            lost.append(name)
        elif not now or now == placed.get(name):
            need.setdefault(mark, []).append(name)
            sizes[mark] = int(size) * 4 // 3
        elif placed.get(name) != mark:
            clash.append(name)
    if clash:
        raise BlogError([say(f"手元で変えた画像と、{LIST} の画像が違います：{listing(clash)}。残すほうを決めてください。手元のものを残すなら、別の名前に変えて記事も直します。{LIST} のものでよければ、手元のファイルを消して photos --restore を動かします",
                             f"These photos were changed here and differ from {LIST}: {listing(clash)}. Decide which to keep. To keep yours, rename the file and update the post. To take the one in {LIST}, delete the file here and run photos --restore")])
    if lost and not deleting:
        raise BlogError([say(f"{LIST} にある画像が、手元から消えています：{listing(lost)}。わざと消したなら `python -m blogkit.artifacts photos`、間違いなら `python -m blogkit.artifacts photos --restore` を動かしてください",
                             f"These photos in {LIST} were deleted here: {listing(lost)}. If that was intended, run `python -m blogkit.artifacts photos`. If not, run `python -m blogkit.artifacts photos --restore`")])
    for keys in _batches(sizes):
        for mark, photo in _get(root, data, keys).items():
            for name in need[mark]:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(photo)
                placed[name] = mark
        _write(root / PLACED, placed)
    for name in placed.keys() - files.keys():                 # 控えから消えた画像。KV には残っているので、手元からは消してよい
        mark, f = placed.pop(name), root / name
        if name.split("/")[0] in FOLDERS and ".." not in name and f.is_file() and _mark(f) == mark:
            f.unlink()
            folder = f.parent
            while folder.parent != root and not any(folder.iterdir()):
                folder.rmdir()
                folder = folder.parent
    if placed != was:
        _write(root / PLACED, placed)
    return sum(map(len, need.values()))


def share(root: Path, other: Path) -> None:
    """比べるために取り出した前のブログへ、手元にある同じ画像を写す。足りない分だけが KV から来る。"""
    data, mine = load(other), load(root)
    if data is None or mine is None:
        return
    have = {v.split()[0]: root / n for n, v in mine["files"].items() if (root / n).is_file()}
    for name, value in data["files"].items():
        src = have.get(value.split()[0])
        if src and _mark(src) == value.split()[0]:
            (other / name).parent.mkdir(parents=True, exist_ok=True)
            (other / name).write_bytes(src.read_bytes())


def check(root: Path) -> None:
    """控えにない画像が手元にあれば止まる。そのまま公開すると、その画像が出ない。"""
    data = load(root)
    if data is None:
        return
    files = data["files"]
    new = [n for n, f in here(root).items() if files.get(n, "").split(" ")[0] != _mark(f)]
    if new:
        raise BlogError([say(f"まだ KV に入れていない画像があります：{listing(new[:10])}。`python -m blogkit.artifacts photos` を動かし、{LIST} をコミットしてください",
                             f"These photos are not in KV yet: {listing(new[:10])}. Run `python -m blogkit.artifacts photos` and commit {LIST}")])


def push(root: Path, account: str, title: str) -> str:
    """新しい画像を KV に入れ、控えを書き直す。初めてなら、KV の置き場所を作り、画像を git から外す。"""
    found = here(root)
    big = [n for n, f in found.items() if f.stat().st_size > ONE]
    if big:
        raise BlogError([say(f"1枚{ONE >> 20}MBを超える画像は置けません。小さくしてください：{listing(big)}", f"Photos over {ONE >> 20} MB cannot be stored. Make them smaller: {listing(big)}")])
    pull(root, deleting=True)                                 # 先に控えに合わせる。git で前に戻した画像を、また入れないように
    found = here(root)
    data = load(root)
    if data is None:
        out = wrangler.run(root, "kv", "namespace", "create", title, "--no-update-config", account=account)
        m = re.search(r'"?id"?\s*[:=]\s*"([0-9a-f]{32})"', out)
        if not m:
            raise BlogError([say(f"KV の {title} は作れましたが、番号を読めませんでした：", f"Created {title} in KV, but could not read its id: ") + out.strip()[-500:]])
        data = {"account": account, "namespace": m[1], "files": {}}
        _write(root / LIST, data)
    files, placed = data["files"], _json(root / PLACED)
    marks = {n: _mark(f) for n, f in found.items()}
    stored = {v.split()[0] for v in files.values()}
    fresh = {m: n for n, m in marks.items() if m not in stored}
    for keys in _batches({m: found[n].stat().st_size * 4 // 3 for m, n in fresh.items()}):
        _bulk(root, data, "put", [{"key": m, "value": base64.b64encode(found[fresh[m]].read_bytes()).decode()} for m in keys])
        files.update({n: f"{m} {found[n].stat().st_size}" for n, m in marks.items() if m in keys})     # 入れるたびに書く。途中で止まっても、続きからできる
        _write(root / LIST, data)
    gone = files.keys() - marks.keys()
    data["files"] = {n: f"{m} {found[n].stat().st_size}" for n, m in marks.items()}
    _write(root / LIST, data)
    _write(root / PLACED, {**{n: m for n, m in placed.items() if n in marks}, **marks})
    ignored = root / ".gitignore"
    text = ignored.read_text(encoding="utf-8") if ignored.exists() else ""
    if IGNORE.strip() not in text:
        ignored.write_text(text.rstrip("\n") + "\n" + IGNORE, encoding="utf-8")
    subprocess.run(["git", "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--pathspec-from-file=-", "--pathspec-file-nul"], cwd=root,
                   input="\0".join([f":(literal){n}" for n in marks]).encode(), capture_output=True, check=True) if marks else None
    mb = sum(int(v.split()[1]) for v in data["files"].values()) * 4 / 3 / 1_000_000
    lines = [say(f"KV に{len(fresh)}枚を入れました（全部で{len(marks)}枚、KV で約{mb:.1f}MB。控えから外した画像{len(gone)}枚）。{LIST} と .gitignore をコミットしてください",
                 f"Stored {len(fresh)} photo(s) in KV ({len(marks)} in all, about {mb:.1f} MB in KV; {len(gone)} removed from the list). Commit {LIST} and .gitignore")]
    if mb >= WARN_MB:
        lines.append(say(f"無料で KV に置けるのは、アカウント全部で{FREE_MB}MBまでです（前に使った画像も残っていて、この量に数えます）",
                         f"The free plan holds up to {FREE_MB} MB in KV for the whole account (photos used in the past are kept and count too)"))
    return "\n".join(lines)
