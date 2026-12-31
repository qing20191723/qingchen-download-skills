#!/bin/bash
# 顺序下载队列：逐行读 URL 队列文件，串行调用 yt-dlp；读完后继续轮询新行，
# 所以后续链接可以直接 echo 追加到队列文件，不打断当前下载。30 分钟无新增才退出。
#
# 用法: ph_queue_runner.sh <队列文件> <目标目录> [python.exe 路径]
# 例:   ph_queue_runner.sh /d/Hermes/home/cache/scratch/ph_queue.txt "/e/浏览器下载/无极项目/"
#
# 注意：不要在这里把 yt-dlp 输出 grep/tail 过滤掉——报错行会被吞，
# 表现为「瞬间跑完、什么都没下」的假成功。输出原样落日志。

Q="${1:?queue file}"
DEST="${2:?target dir}"
PY="${3:-}"

cd "$DEST" || { echo "CD_FAIL $DEST"; exit 1; }

if [ -z "$PY" ]; then
  for c in /d/Hermes/home/tools/python-*/python.exe; do
    if [ -x "$c" ]; then PY="$c"; break; fi
  done
fi
if [ -z "$PY" ]; then echo "NO_PYTHON_FOUND"; exit 1; fi
echo "PY=[$PY] Q=$Q DEST=$(pwd)"

done_n=0
idle=0
while :; do
  n=$(wc -l < "$Q" 2>/dev/null | tr -d ' ')
  n=${n:-0}
  if [ "$n" -gt "$done_n" ]; then
    line=$(sed -n "$((done_n+1))p" "$Q" | tr -d '\r')
    done_n=$((done_n+1))
    idle=0
    if [ -z "$line" ]; then continue; fi
    echo "=== START [$done_n/$n] $line ==="
    "$PY" -m yt_dlp -f "1080p/720p/best" -o "%(title)s.%(ext)s" \
      --no-playlist --continue --retries 10 --newline "$line"
    echo "=== END [$done_n] ==="
  else
    sleep 5
    idle=$((idle+5))
    if [ "$idle" -ge 1800 ]; then
      echo "=== IDLE 30min, EXIT (processed $done_n) ==="
      break
    fi
  fi
done
