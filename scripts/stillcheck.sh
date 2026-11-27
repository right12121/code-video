#!/bin/bash
# 找成片里「几乎没动」的段落（死画面）。用 ffmpeg 自带的 freezedetect，默认找超过 2 秒的。
# 用法：stillcheck.sh final.mp4 [秒数=2]
# 有意的停留（落版、读大数字）可以保留；其余的加小动作（镜头缓推、数字轻滚、hover 态、阴影呼吸）。
set -euo pipefail
v="$1"; d="${2:-2}"
ffmpeg -hide_banner -nostats -i "$v" -vf "freezedetect=n=-60dB:d=${d}" -map 0:v:0 -f null - 2>&1 \
  | { grep -E "freeze_(start|end)" || true; } | sed -E 's/.*freeze_(start|end): ([0-9.]+)/\1 \2/' \
  | awk -v d="$d" 'BEGIN{n=0} $1=="start"{s=$2} $1=="end"{printf "静止 %.1f–%.1fs（%.1f 秒）\n", s, $2, $2-s; n++} END{if(n==0) printf "没有超过 %s 秒的静止段\n", d}'
