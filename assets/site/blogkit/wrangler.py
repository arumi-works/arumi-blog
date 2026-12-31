"""Cloudflare の道具（Wrangler）を動かす。"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .config import BlogError
from .say import say

WRANGLER = "wrangler@4.177.0"


def run(root: Path, *args: str, account: str = "") -> str:
    npx = shutil.which("npx")
    if not npx:
        raise BlogError([say("npx がありません。Node.js を入れてください", "npx was not found. Install Node.js")])
    env = {**os.environ, "NO_COLOR": "1", **({"CLOUDFLARE_ACCOUNT_ID": account} if account else {})}
    got = subprocess.run([npx, "--yes", WRANGLER, *args], cwd=root, env=env,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if got.returncode:
        raise BlogError([say("Cloudflare に断られました。ログインがまだなら `npx wrangler login`（ブラウザーを開けない所では `--device` を付ける）を動かしてください。前からログインしているなら、Artifacts や KV の権限を足すために、もう一度ログインが要ることがあります。アカウントがいくつかあるなら、環境変数 CLOUDFLARE_ACCOUNT_ID で選びます：",
                             "Cloudflare refused. If you are not logged in, run `npx wrangler login` (add `--device` where no browser can open). If you logged in some time ago, you may have to log in again to add the Artifacts or KV permission. If you have several accounts, choose one with the CLOUDFLARE_ACCOUNT_ID environment variable: ")
                         + (got.stderr + got.stdout).strip()[-1500:]])
    return got.stdout
