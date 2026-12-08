#!/bin/bash
# 言影启动脚本：定位到脚本自身所在目录，整个项目搬到哪都能跑
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR" || exit 1

# WSL 重启后 binfmt 互操作可能丢失，导致调 Windows 端 ffmpeg 报 Exec format error，这里兜底补一次
if [ ! -e /proc/sys/fs/binfmt_misc/WSLInterop ]; then
  echo ":WSLInterop:M::MZ::/init:PF" > /proc/sys/fs/binfmt_misc/register 2>/dev/null
fi

PY="${LIPSYNC_PY:-/root/venvs/lipsync/bin/python}"
exec "$PY" app.py >> "$DIR/server.log" 2>&1