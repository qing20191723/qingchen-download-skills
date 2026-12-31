# -*- coding: utf-8 -*-
"""按 vision 挑好的秒数抽帧，写入 无极项目\番茄AI项目\人物素材参考\抽帧\<stem>.jpg。
用法: 改 picks = {编号: 秒数}（编号对应 todo 里 tag 【n】），再运行。
"""
import json, cv2, os

todo = json.load(open(r'D:\Hermes\home\cache\scratch\todo_frames.json', encoding='utf-8'))
# picks: {编号: 秒数}  —— vision 给出后填这里
picks = {}
OUT = r'E:\浏览器下载\无极项目\番茄AI项目\人物素材参考\抽帧'

for t in todo:
    n = int(t['tag'].strip('【】'))
    if n not in picks:
        print('skip(no pick)', t['stem']); continue
    c = cv2.VideoCapture(t['path'])
    fps = c.get(cv2.CAP_PROP_FPS) or 30
    total = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    idx = min(max(int(picks[n] * fps), 0), max(total - 1, 0))
    c.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = c.read()
    c.release()
    if not ok:
        print('FAIL read', t['stem']); continue
    dst = os.path.join(OUT, t['stem'] + '.jpg')
    ok2, buf = cv2.imencode('.jpg', f, [cv2.IMWRITE_JPEG_QUALITY, 94])
    open(dst, 'wb').write(buf.tobytes())
    print('OK', n, t['stem'], f.shape, round(os.path.getsize(dst) / 1024), 'KB', f'{picks[n]}s')
