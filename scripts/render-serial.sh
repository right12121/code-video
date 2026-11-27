#!/bin/bash
# 串行渲染：同一台机器同时只跑一个整片渲染（多条片子并行渲会把内存打满、互相挤崩）。
# 用法：render-serial.sh [--prio N] <render.mjs 的参数...>
#      render-serial.sh [--prio N] -- <任意渲染命令...>     （自定义分段/切块命令也走这把锁）
# --prio 数字越小越先拿到锁（默认 50）；排队者和锁持有者进程不在了就自动清掉。
PRIO=50
if [ "$1" = "--prio" ]; then PRIO=$2; shift 2; fi
if [ "$1" = "--" ]; then shift; CMD=("$@"); else CMD=(node "$(dirname "$0")/render.mjs" "$@"); fi
Q=/tmp/code-video-queue; LOCK=/tmp/code-video-render.lock; LOG=/tmp/code-video-render.log; mkdir -p "$Q"
ME="$Q/$(printf %03d "$PRIO")-$$"; : > "$ME"; HELD=0
trap 'rm -f "$ME"; [ $HELD = 1 ] && rm -rf "$LOCK"' EXIT
while :; do
  for f in "$Q"/*; do [ -e "$f" ] || continue; p=${f##*-}; kill -0 "$p" 2>/dev/null || rm -f "$f"; done
  if [ -f "$LOCK/pid" ] && ! kill -0 "$(cat "$LOCK/pid" 2>/dev/null)" 2>/dev/null; then rm -rf "$LOCK"; fi
  first=$(ls "$Q" | sort | head -1)
  if [ "$first" = "$(basename "$ME")" ] && mkdir "$LOCK" 2>/dev/null; then echo $$ > "$LOCK/pid"; HELD=1; break; fi
  sleep 30
done
rm -f "$ME"; echo "$(date +%H:%M:%S) prio=$PRIO 开始: ${CMD[*]:0:6}" >> "$LOG"
"${CMD[@]}"; rc=$?
echo "$(date +%H:%M:%S) prio=$PRIO 结束 rc=$rc" >> "$LOG"; exit $rc
