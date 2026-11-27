#!/bin/bash
# 旁白 + 配乐混音：旁白响起时自动压低配乐（sidechain ducking），再把整体响度统一到 -16 LUFS（社媒 / 会议播放通用）。
# 响度统一用两遍 loudnorm：第一遍测量，第二遍按测量值线性调整，不额外压缩动态；最后打印实际达到的响度。
# 用法：mix.sh narration.wav music.wav out.wav [配乐音量，默认 0.55]
#       mix.sh music.wav - out.wav            # 没有旁白：只做响度统一
# 可选环境变量：
#   SFX=sfx.wav        音效单独一轨：不被压低，也不触发压低（音效混进配乐会被旁白压到听不见）
#   DUCK_RATIO=6       压低强度（压缩比），默认 6；配乐本来就轻的片子可以用 4
#   DUCK_RELEASE=300   一句话说完配乐多久回来（毫秒），默认 300；太长会在句间留出空洞
# 配乐建议先做到约 -24 LUFS 再交给本脚本，默认 0.55 的音量正好压在旁白下面。
set -euo pipefail
voice="$1"; music="$2"; out="$3"; mv="${4:-0.55}"; ratio="${DUCK_RATIO:-6}"; rel="${DUCK_RELEASE:-300}"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
if [ "$music" = "-" ]; then
  cp "$voice" "$tmp/pre.wav"
else
  if [ -n "${SFX:-}" ]; then sfx_in=(-i "$SFX"); sfx_mix="[2:a]aformat=channel_layouts=stereo[s];[v2][duck][s]amix=inputs=3"; else sfx_in=(); sfx_mix="[v2][duck]amix=inputs=2"; fi
  ffmpeg -v error -y -i "$voice" -i "$music" ${sfx_in[@]+"${sfx_in[@]}"} -filter_complex \
    "[0:a]aformat=channel_layouts=stereo,asplit=2[v1][v2];[1:a]aformat=channel_layouts=stereo,volume=${mv}[m];\
[m][v1]sidechaincompress=threshold=0.02:ratio=${ratio}:attack=20:release=${rel}[duck];\
${sfx_mix}:duration=longest:normalize=0[out]" -map "[out]" -ar 48000 "$tmp/pre.wav"
fi
T="I=-16:TP=-1.5:LRA=11"
json="$(ffmpeg -hide_banner -nostats -i "$tmp/pre.wav" -af "loudnorm=${T}:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')"
p() { python3 -c "import json,sys; print(json.loads(sys.stdin.read())['$1'])" <<<"$json"; }
ffmpeg -v error -y -i "$tmp/pre.wav" -af "loudnorm=${T}:measured_I=$(p input_i):measured_TP=$(p input_tp):measured_LRA=$(p input_lra):measured_thresh=$(p input_thresh):offset=$(p target_offset):linear=true" -ar 48000 "$out"
ffmpeg -hide_banner -nostats -i "$out" -af ebur128=peak=true -f null - 2>&1 | awk '/Summary:/{s=1} s&&/I:/{i=$2} s&&/LRA:/{l=$2} s&&/Peak:/{p=$2} END{printf "%s  响度 %s LUFS，响度范围 %s LU，真峰值 %s dBFS\n", "'"$out"'", i, l, p}'
