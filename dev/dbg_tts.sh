#!/bin/bash
/root/venvs/tts/bin/pip install -q py-spy -i https://pypi.tuna.tsinghua.edu.cn/simple 2>/dev/null
PID=$(pgrep -f tts_daemon.py | head -1)
echo "pid=$PID"
/root/venvs/tts/bin/py-spy dump --pid "$PID" 2>&1 | head -80
echo "---- sockets ----"
ss -tnp 2>/dev/null | grep python | head -10