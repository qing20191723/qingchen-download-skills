---
name: yt-dlp-video-download
description: Use when downloading videos with yt-dlp (esp. Pornhub).
version: 1.0.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [media, download, yt-dlp, pornhub]
    related_skills: [douyin-download-reconstructed]
---
# yt-dlp 视频下载（含 Pornhub 专坑）

## When to Use
- 用户给出一条视频链接（Pornhub 或其他 yt-dlp 支持的站点）并要求下载到本地目录时。
- 不要用于需登录/付费/私密的内容；yt-dlp 无法处理认证时先向用户说明，不猜测凭据。

## 前置（Windows 原生 Hermes 本机）
- ffmpeg 已预装且在 PATH（`D:\Hermes\home\tools\ffmpeg-*/bin`）。
- yt-dlp 通常未预装。注意默认 `python` 可能是 Hermes 运行时 venv（无 pip、无 yt_dlp）；要用 tools python：`D:\Hermes\home\tools\python-3.14.7*\python.exe -m pip install -U yt-dlp`，之后一律用该解释器跑 `-m yt_dlp`。环境重置后需重装。
- 调用 yt-dlp 用 `python -m yt_dlp`，不要用 `yt-dlp`：exe 装在 `...\python-*\Scripts\`，不在 PATH。

## 流程
0. 查重（用户连着发链接、目录里又有他手工整理过的改名文件时必做）：同一 viewkey 可能早已下过、只是被改成系列名（如 `阿姨5.mp4`）或被挪进子目录。先 `--skip-download --print "%(title)s | %(duration)s秒"` 拿到标题+时长，再在目标树里 `os.walk` 按关键词/时长比对；命中就**先问用户**（改名为中文标题 / 重下到根目录 / 不动），别默默重下 300MB。
1. 探格式：`python -m yt_dlp --list-formats "<URL>"`（确认可用格式和分辨率）。
2. 后台下载（见下方命令模板，务必 background + notify）。
3. 首/中/尾帧验证。

## Pornhub 专坑
- m3u8/HLS 流失效，`--list-formats` 会刷 4 次 `HTTP Error 410: Gone` 警告，忽略即可，不阻塞。
- 真正可用的只有渐进式 https mp4（240p/480p/720p/1080p，视频+音频已合并，vcodec/acodec 显示 unknown 属正常）。
- **`-f "best[ext=mp4]/best"` 仍可能选到 HLS 分片**：分片过期返 410 时 yt-dlp 会跳过该片继续，结果文件时长正常但**从断点起整段不可读**（实测只前 381 秒能播）。
- 稳妥做法：先 `-F` 确认有渐进式 mp4，再**用明确格式 `-f "1080p"`**（不要用 best），可完全避开 HLS。
- `-f "1080p"` 是硬编码档位名：源片最高只有 720p/480p 时会报 `Requested format is not available`。遇到就 `-F` 看列表，改选实际存在的最高渐进档（如 `-f 720p`），不要退回 `best`。
- 下载后必须抽首/中/尾帧验证（cv2 `set(POS_FRAMES)` + `read()`）；尾部读不出就删整片重下，不要用 `--continue` 补（容器仍是断的）。重下前把同名前缀的 `*.part*`（含 `xxx.mp4.part-Frag24.part` 这类分片残留）一起删掉，否则续传会拼回坏容器。
- HLS 卡住可能挂数小时（实测 5h39m），完成时 exit 0 但文件是坏的——别只看退出码。
- 站点限速明显，速度波动 50KB/s～1.4MB/s，平均约 600KB/s～1.4MB/s；12 分钟 1080p 约 253MB，需 3～5 分钟。

## 下载命令模板（后台运行）
前台命令会因超时被打断、留下 `.part` 文件；改用后台 + `--continue`（中断后重跑同命令即可从 `.part` 续传）：

```bash
cd "<目标目录>" && python -m yt_dlp \
  -f "1080p" \
  -o "%(title)s.%(ext)s" \
  --no-playlist --continue \
  "<URL>" 2>&1 | tail -30
```

- terminal(background=true, notify=true)；不要 sleep 轮询，等完成通知。
- 文件名默认取视频标题，yt-dlp 会自动清理 Windows 非法字符。

## 哔哩哔哩 / b23.tv 专坑
- **不要直接把 `https://b23.tv/xxxx` 丢给 yt-dlp**：泛用提取器跟跳转会 `SSL: UNEXPECTED_EOF_WHILE_READING` 报错。先解析短链：
  ```bash
  curl -sL -A "<桌面 Chrome UA>" -o /dev/null -w "%{url_effective}" "https://b23.tv/xxxx"
  ```
  得到 `https://www.bilibili.com/video/BVxxxxxxxx/` 再用。
- 音视频分离，必须合并：`-f "bv*+ba/b" --merge-output-format mp4`（依赖 PATH 里的 ffmpeg）。
- B 站 CDN 会极慢（实测 40KB/s，13MB 视频下 5.5 分钟），后台跑 + notify，别当前台短超时任务。

## 落盘约定（清尘的目录习惯）
- 目录别名：用户说的“影视知识 / 影视教学 / 影视知识视频” = `E:\浏览器下载\影视创作知识视频\`（B 站 AI 教学/AI MV 类也进这里）；“抖音跳舞视频” = `E:\浏览器下载\抖音跳舞素材\`。
- Pornhub 参考视频默认 `E:\浏览器下载\无极项目\`。用户说“放到无极项目文件夹”就是**这个根目录**；只有明说“动作参考”才进 `无极项目\动作参考\视频类\`。
- **Pornhub 片子只下视频、不抽帧**（用户会明确说“都是提取视频，不用提取照片”）。抽帧是抖音跳舞素材的专属步骤。
- 文件名默认用原标题（`-o "%(title)s.%(ext)s"`），yt-dlp 会清理非法字符；标题自带句号时会得到 `xx..mp4`，属正常。
- **“影视风格篇”** = `E:\浏览器下载\影视风格篇\`（用户会要求新建）：放“看风格”的短片（AI 漫剧/二创、AI 绘画变身、cos 换装），不抽帧。已在别处下过的同一条也要跟着过去时，用 `shutil.copy2` 复制一份并问一句是否删掉原件。

## 批量投喂（用户连续甩多条链接时）→ 串行队列
- **不要并行起多条**：站点按连接限速，3 条并行时每条只剩 23–57 KB/s（其中一条 ETA 一小时起），串行稳定约 500 KB/s。用户明确要求“排队依次下载”。已并行起的先 `process_manage kill` 掉再排队，`.part` 交给 `--continue` 续传。
- 用 `scripts/ph_queue_runner.sh <队列文件> <目标目录>` 跑单线程队列：逐行读 URL，下完一条取下一行；队列读完后不立刻退出，继续轮询新行（30 分钟无新增才退出），所以**后续发来的链接直接 `echo "<url>" >> 队列文件` 就能追加**，不打断当前下载。
- 队列文件默认 `/d/Hermes/home/cache/scratch/ph_queue.txt`；新批次开始前清空重写，否则会把已经下过的再跑一遍。
- 写队列脚本的坑：**不要把 yt-dlp 输出接 `grep`/`tail` 过滤**——报错行会被过滤掉，表现为“2 秒内跑完 4 条、实际什么也没下”的假成功。先 `echo "PY=[$PY]"` 确认解释器非空，加 `--newline`，输出原样落日志。
- 起完 5–7 秒后可 `grep -o "Destination: .*" /tmp/xxx.log | head -1` 拿到将写入的文件名向用户汇报，`tail -1 ... | tr '\r' '\n' | tail -1` 读百分比进度。
- 完成通知里若看到 `Skipping fragment` / `FixupM3u8`，说明走了 HLS，按上面的首/中/尾帧规则验证；正常 `-f 1080p` 不应出现。
- 整批跑完统一验证：按 mtime 只挑本批次的新文件，逐条 cv2 首/中/尾帧校验，并确认目录里无 `.part` 残留。

## 命名：中文译名（用户常要求）
- 用户会直接指定文件名（“命名为口交动作参考1”“命名为口交参考”），照字面 `-o "<名字>.%(ext)s"`。
- 用户说“将标题翻译为中文命名 / 这个同理”时：先 `--skip-download --print "%(title)s | %(duration)s秒 | %(uploader)s"` 取原标题，译成中文再 `-o "<中文名>.%(ext)s"`。译名用具体动作术语（传教士/女上位/内射/颜射/口交/后入），去掉 emoji（Windows 文件名会变下划线），`！` `_` `-` 可保留。
- 用户事后说“把之前下载的同样翻译重命名”时：`os.walk` 遍历目标目录，只改**文件名只有 ASCII、不含中文**的 mp4（`1.mp4`、`欧美动作库 (N)` 这类跳过），`os.rename` 原地改、保持子目录不变，改前确认目标名不存在。
- 重命名已下载的系列片（`阿姨`、`阿姨2`… 这类按序号命名的）前：逐个用原 viewkey 拉 `%(title)s | %(duration)s`，与本地 `FRAME_COUNT/FPS` 的时长对齐确认后再改名——只按序号猜会张冠李戴。

## 验证
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 "<文件>"
```
- 期望：`codec_name=h264` + `codec_name=aac` + `width=1920` `height=1080` + `duration≈时长`。
- 完成后 `.part`/`.ytdl` 临时文件消失，只剩 `.mp4`。
- **中文路径下 ffprobe 会报 `Illegal byte sequence`**（原生程序不认 UTF-8 路径）：改用 tools python + cv2 验证——`VideoCapture` 打开后打印 `CAP_PROP_FRAME_WIDTH/HEIGHT/FPS/FRAME_COUNT`，再 `set(POS_FRAMES, 0 / n//2 / n-5)` 各 `read()` 一次，三帧都可读才算完整。
- **不要用 `glob` 找这些文件**：标题里带单引号（`I'm ...`、`gabby's ...`）会和 `r'...'` 字符串的引号打架，直接 `IndexError`。统一写成先 `os.listdir(dir)`，再用 `[x for x in files if '<关键词>' in x]` 过滤，拿到名字后 `os.path.join`。
- 打印 fps/时长时先转成字符串（`str(round(fps,1))+'fps'`），别把 `round()` 的 float 直接和 `'fps'` 相加。
