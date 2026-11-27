#!/bin/bash
# 分段、可续跑的终版渲染。机器被别的片子占满（load 200+、内存见底）时，整片一次渲完会在中途被 OOM 杀掉
# （render.mjs 报「Target page, context or browser has been closed」），几十分钟白跑。改成按段渲：
# 每段一个独立的 render.mjs 进程，坏了只重渲那一段（最多 6 次），全部齐了再 concat（-c copy）并混入音轨，
# 编码参数、色彩标记和 render.mjs 一致，成片和一次渲完的完全一样。段边界取在 1/30 秒的整数倍上，拼接处不丢帧不重帧。
#
# 用法：render-chunked.sh <页面(路径或 file:// URL，可带 ?参数)> <输出.mp4> <片长秒> [--audio mix.wav] [--chunk 14] [--workers 3] [--subframes 8] [--dir build/chunks] [--serial 优先级]
#   --serial N：每段都包在 render-serial.sh --prio N 的全机锁里（多条片子同机时必须加，拿不到锁会排队等）
# 例：  render-chunked.sh "file://$PWD/index.html?sub=en" 片名-v2-en.mp4 83.3667 --audio audio/mix.wav
# 重跑同一条命令会跳过已经完整的段（按帧数核对），所以被打断了直接再跑一次。
set -u
S="$(cd "$(dirname "$0")" && pwd)"
PAGE="$1"; OUT="$2"; DUR="$3"; shift 3
AUDIO=""; CHUNK=14; WORKERS=3; SUB=8; D="build/chunks"; SERIAL=""
while [ $# -gt 0 ]; do case "$1" in
  --audio) AUDIO="$2"; shift 2;; --serial) SERIAL="$2"; shift 2;; --chunk) CHUNK="$2"; shift 2;; --workers) WORKERS="$2"; shift 2;; --subframes) SUB="$2"; shift 2;; --dir) D="$2"; shift 2;;
  *) echo "未知参数 $1"; exit 1;; esac; done
mkdir -p "$D"
# 段边界（1/30 秒的整数倍）和每段应有的帧数
read -r -a B <<<"$(python3 -c "
d=float('$DUR'); c=float('$CHUNK'); import math
b=[]; t=0.0
while t<d-1e-6: b.append(round(t*30)/30); t+=c
b.append(d); print(' '.join(f'{x:.6f}' for x in b))")"
EXP=(); for ((i=0;i<${#B[@]}-1;i++)); do EXP+=("$(python3 -c "print(round((${B[i+1]}-${B[i]})*30))")"); done
for ((i=0;i<${#B[@]}-1;i++)); do
  f="$D/c$(printf %02d $i).mp4"
  for try in 1 2 3 4 5 6; do
    if [ -s "$f" ]; then
      n=$(ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$f" 2>/dev/null)
      [ "$n" = "${EXP[i]}" ] && break
      echo "段 $i 有 $n 帧，应为 ${EXP[i]} → 重渲"; rm -f "$f"
    fi
    echo "段 $i 第 $try 次：${B[i]} → ${B[i+1]}  $(date +%H:%M:%S)"
    WRAP=(); [ -n "$SERIAL" ] && WRAP=("$S/render-serial.sh" --prio "$SERIAL" --)
    "${WRAP[@]}" node "$S/render.mjs" "$PAGE" -o "$f" --from "${B[i]}" --to "${B[i+1]}" --subframes "$SUB" --workers "$WORKERS" > "$D/c$(printf %02d $i).log" 2>&1 || { echo "段 $i 失败（见 $D/c$(printf %02d $i).log）"; rm -f "$f"; }
  done
  [ -s "$f" ] || { echo "段 $i 六次都没渲出来，放弃"; exit 1; }
done
: > "$D/list.txt"; for ((i=0;i<${#B[@]}-1;i++)); do echo "file '$PWD/$D/c$(printf %02d $i).mp4'" >> "$D/list.txt"; done
ffmpeg -v error -y -f concat -safe 0 -i "$D/list.txt" -c copy "$D/video.mp4" || exit 1
if [ -n "$AUDIO" ]; then
  ffmpeg -v error -y -i "$D/video.mp4" -ss 0 -i "$AUDIO" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -af apad -shortest -movflags +faststart "$OUT" || exit 1
else cp "$D/video.mp4" "$OUT"; fi
echo "完成 → $OUT  $(date +%H:%M:%S)"
