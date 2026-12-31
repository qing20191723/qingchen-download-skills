# -*- coding: utf-8 -*-
"""每两个视频拼一张 12 帧联系表（上下各一段，每帧左上角烧【编号】+秒数）。
用法: python make_contact_sheets.py todo.json
      todo.json = [{"tag":"【1】","stem":"作者_文案","folder":"影视风格篇","path":"E:\\...\\x.mp4"}, ...]
输出: D:\\Hermes\\home\\cache\\scratch\\sheets\\sheet_00.jpg ...
"""
import cv2, os, sys, json
import numpy as np

OUT = r'D:\Hermes\home\cache\scratch\sheets'
os.makedirs(OUT, exist_ok=True)


def sheet_for(video_path, tag, fw=200, fh=356, n=12):
    c = cv2.VideoCapture(video_path)
    fps = c.get(cv2.CAP_PROP_FPS) or 30
    total = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    imgs = []
    for i in range(n):
        idx = int(i * (total - 1) / (n - 1)) if total > 1 else 0
        c.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, f = c.read()
        if not ok:
            f = np.zeros((fh, fw, 3), np.uint8)
        f = cv2.resize(f, (fw, fh))
        cv2.putText(f, f'{tag} {round(idx/fps,1)}s', (4, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        imgs.append(f)
    c.release()
    return np.vstack([np.hstack(imgs[r*4:(r+1)*4]) for r in range(n // 4)])


def build(videos, name):
    img = np.vstack([sheet_for(p, t) for t, p in videos])
    ok, buf = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    p = os.path.join(OUT, name)
    open(p, 'wb').write(buf.tobytes())
    print(p, img.shape)


if __name__ == '__main__':
    todo = json.load(open(sys.argv[1], encoding='utf-8'))
    items = [(t['tag'], t['path']) for t in todo]
    for i in range(0, len(items), 2):
        build(items[i:i+2], f'sheet_{i//2:02d}.jpg')
