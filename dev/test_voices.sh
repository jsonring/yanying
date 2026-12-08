#!/bin/bash
for v in zh-HK-HiuMaanNeural zh-TW-YunJheNeural zh-CN-liaoning-XiaobeiNeural; do
  /root/venvs/lipsync/bin/edge-tts --voice "$v" --text "你好，这是一句测试语音" --write-media "/tmp/$v.mp3" >/dev/null 2>&1
  echo "$v -> $(stat -c%s /tmp/$v.mp3 2>/dev/null) bytes"
done