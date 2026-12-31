# -*- coding: utf-8 -*-
"""批量下载抖音 CDN 直链（urllib + 重试），并落盘校验。

用法:
    python dl_batch.py <list.txt> <输出目录>
list.txt 每行:  文件名.mp4<TAB>https://...douyinvod.com/...
（空行和 # 开头的行忽略）

为什么用 urllib 而不是 curl：
- 本机 git-bash 的 curl 走 schannel，对 douyinvod.com 会随机
  SEC_E_MESSAGE_ALTERED / BAD_RECORD_MAC；urllib(OpenSSL) 成功率高得多。
- 但 urllib 也偶发 BAD_RECORD_MAC，所以每条重试 10 次、间隔 3–4s。
- 已存在且 >500KB 的文件跳过（长任务被转后台后重跑不会重下）。
"""
import os
import ssl
import sys
import time
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36")


def load_list(path):
    items = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, _, url = line.partition("\t")
            if not url:
                url, name = name, os.path.basename(name.split("?")[0]) or "video.mp4"
            items.append((name.strip(), url.strip()))
    return items


def download(name, url, out_dir, ctx, attempts=10):
    dst = os.path.join(out_dir, name)
    if os.path.exists(dst) and os.path.getsize(dst) > 500_000:
        print("[skip] 已存在", name)
        return True
    for i in range(attempts):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": UA, "Referer": "https://www.douyin.com/"})
            with urllib.request.urlopen(req, timeout=180, context=ctx) as resp:
                data = resp.read()
            if len(data) < 100_000:
                raise RuntimeError("too small (%d bytes)" % len(data))
            with open(dst, "wb") as fh:
                fh.write(data)
            print("[OK] %s %d bytes (attempt %d)" % (name, len(data), i + 1))
            return True
        except Exception as exc:  # noqa: BLE001
            print("  [retry %d/%d] %s %s: %s" % (i + 1, attempts, name, type(exc).__name__, str(exc)[:90]))
            time.sleep(3 + (i % 2))
    print("[GIVEUP]", name)
    return False


def verify(paths):
    """cv2 读首/尾帧 + 打印分辨率/帧率/时长（中文路径 OK）。"""
    try:
        import cv2
    except Exception:  # noqa: BLE001
        print("cv2 不可用，跳过校验")
        return
    for p in paths:
        if not os.path.exists(p):
            print("[MISSING]", os.path.basename(p))
            continue
        cap = cv2.VideoCapture(p)
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        ok0 = cap.read()[0]
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n - 5))
        ok1 = cap.read()[0]
        print("%s | %dx%d %.1ffps %.1fs %.2fMB | 首尾帧 %s %s" % (
            os.path.basename(p),
            int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            fps, (n / fps if fps else 0), os.path.getsize(p) / 1048576.0, ok0, ok1))
        cap.release()


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    items = load_list(sys.argv[1])
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for name, url in items:
        download(name, url, out_dir, ctx)
    verify([os.path.join(out_dir, name) for name, _ in items])
    return 0


if __name__ == "__main__":
    sys.exit(main())
