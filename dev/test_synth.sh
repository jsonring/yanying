#!/bin/bash
curl -s -m 900 -X POST http://127.0.0.1:7861/synth \
  -H 'Content-Type: application/json' \
  -d '{"text":"大家好，这是我的声音克隆测试，用的是本地的 IndexTTS 模型。","ref":"/mnt/f/Aigc/yanying_data/voice_tmp/ref_test.wav","out":"/mnt/f/Aigc/yanying_data/voice_tmp/out2.wav"}'
echo
ls -l /mnt/f/Aigc/yanying_data/voice_tmp/out2.wav 2>/dev/null