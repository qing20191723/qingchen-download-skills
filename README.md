# 清尘下载技能库

Hermes Agent 的下载类技能（Skills），只保留当前在用的下载方法。

## 技能

| 路径 | 用途 |
| --- | --- |
| `skills/douyin-download-reconstructed/` | 抖音视频 / 图文下载。视频：浏览器 + CDP 抓 detail 接口，从 `bit_rate[]` 选最高清直链；图文帖：分享页 `_ROUTER_DATA` 取图，按 `作者_文案/01.png` 存。附批量下载 `scripts/dl_batch.py`、图文抓取 `scripts/fetch_note_images.py`、抽帧拼图 `scripts/make_contact_sheets.py` / `scripts/extract_picked_frames.py` |
| `skills/yt-dlp-video-download/` | yt-dlp 通用视频下载（含 Pornhub、B 站专坑），附串行队列脚本 `scripts/ph_queue_runner.sh` |

## 安装

把 `skills/` 下的目录复制到 Hermes 的 skills 目录即可：

```powershell
# Windows 默认位置 D:\Hermes\home\skills
Copy-Item -Recurse skills\douyin-download-reconstructed "$env:HERMES_HOME\skills\"
Copy-Item -Recurse skills\yt-dlp-video-download "$env:HERMES_HOME\skills\"
```

## 说明

- 抖音下载失败时的 TLS 抖动（`BAD_RECORD_MAC` 等）属间歇性问题，脚本里已带重试逻辑。
- 两个技能的 `SKILL.md` 都写了各自目录下的注意事项和坑，使用前先读。
