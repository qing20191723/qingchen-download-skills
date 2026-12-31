#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""下载抖音图文帖（note）的全部图片，直接存成 PNG 到抖音图库。

用法:
    python fetch_note_images.py <note_id> [目标文件夹名]
默认落盘: E:\浏览器下载\抖音图库\<作者_文案>  (无文案时 <作者>_图文)

- 先用 curl 抓 iesdouyin 分享页（urllib 常 SSL 失败），再本地解析 _ROUTER_DATA
- 图片取 images[].url_list[0]（download_url_list 带水印，不要用）
- 每张重试 4 次，转 RGB 存 01.png / 02.png ...（用户要求图库统一 PNG，不保留 webp）
"""
import io
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.request

from PIL import Image

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
ROOT = r"E:\浏览器下载\抖音图库"
SCRATCH = r"D:\Hermes\home\cache\scratch"


def sanitize(s, limit=24):
    """去掉 emoji / 数学粗斜体等非 BMP 字符，去话题标签，截断。"""
    s = re.sub(r"#[^#\s]+", " ", s or "")
    s = "".join(ch for ch in s if ord(ch) < 0x10000 and ch not in '\\/:*?"<>|')
    s = re.sub(r"\s+", "", s).strip(".。 ")
    return s[:limit]


def fetch_page(note_id):
    os.makedirs(SCRATCH, exist_ok=True)
    html_path = os.path.join(SCRATCH, f"note_{note_id}.html")
    for _ in range(3):
        subprocess.run(["curl", "-sL", "--http1.1", "--tlsv1.2", "--retry", "3",
                        "--retry-all-errors", "-A", UA, "-m", "60",
                        "https://www.iesdouyin.com/share/note/%s/" % note_id,
                        "-o", html_path], check=False)
        if os.path.exists(html_path) and os.path.getsize(html_path) > 50000:
            return open(html_path, encoding="utf-8", errors="ignore").read()
        time.sleep(3)
    return None


def main():
    note_id = sys.argv[1]
    html = fetch_page(note_id)
    if not html:
        print("[FAIL] 分享页没抓到", note_id)
        return 1
    m = re.search(r"_ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", html, re.S)
    if not m:
        print("[FAIL] 无 _ROUTER_DATA")
        return 1
    data = json.loads(m.group(1))
    node = data["loaderData"].get("note_(id)/page") or {}
    items = (node.get("videoInfoRes") or {}).get("item_list") or []
    if not items:
        print("[FAIL] item_list 为空")
        return 1
    it = items[0]
    author = (it.get("author") or {}).get("nickname") or "author"
    desc = it.get("desc") or ""
    imgs = it.get("images") or []
    print("author:", author)
    print("desc:", repr(desc))
    print("images:", len(imgs))
    if len(sys.argv) > 2:
        folder = sys.argv[2]
    else:
        title = sanitize(desc) or "图文"
        folder = f"{sanitize(author, 16)}_{title}"
    out = os.path.join(ROOT, folder)
    os.makedirs(out, exist_ok=True)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ok = 0
    for i, im in enumerate(imgs, 1):
        urls = im.get("url_list") or []
        if not urls:
            continue
        u = urls[0]
        path = os.path.join(out, f"{i:02d}.png")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            ok += 1
            continue
        for attempt in range(4):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": UA,
                                                        "Referer": "https://www.douyin.com/"})
                body = urllib.request.urlopen(req, timeout=90, context=ctx).read()
                if len(body) < 1000:
                    raise RuntimeError("too small")
                Image.open(io.BytesIO(body)).convert("RGB").save(path, "PNG")
                ok += 1
                break
            except Exception as exc:  # noqa: BLE001
                if attempt == 3:
                    print("  fail", i, exc)
                time.sleep(2)
        time.sleep(0.2)
    print(f"saved {ok}/{len(imgs)} (PNG) -> {out}")
    return 0 if ok == len(imgs) else 1


if __name__ == "__main__":
    sys.exit(main())
