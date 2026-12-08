#!/bin/bash
cd /mnt/f/Aigc/yanying || exit 1
# WSL 重启后 binfmt 互操作可能丢失，导致调 Windows 端 ffmpeg 报 Exec format error，这里兜底补一次
if [ ! -e /proc/sys/fs/binfmt_misc/WSLInterop ]; then
  echo ":WSLInterop:M::MZ::/init:PF" > /proc/sys/fs/binfmt_misc/register 2>/dev/null
fi
exec /root/venvs/lipsync/bin/python app.py >> /mnt/f/Aigc/yanying/server.log 2>&1