#!/bin/bash
export HF_ENDPOINT=https://hf-mirror.com
export HF_HOME=/mnt/f/Aigc/models/hf_cache
export HF_HUB_DISABLE_XET=1
export MASKGCT_SEMANTIC_CODEC=/mnt/f/Aigc/models/IndexTTS-2/auxiliary/semantic_codec_model.safetensors
export INDEXTTS_MODEL_DIR=/mnt/f/Aigc/models/IndexTTS-2
REF=/mnt/f/Aigc/yanying_data/voices/abb8d954e2.wav
/root/venvs/tts/bin/python /mnt/f/Aigc/yanying/tts_daemon.py --once \
  "兄弟你搞快点嘛，啷个还在磨蹭哦，走，去吃火锅，整点毛肚鸭肠，巴适得板！" \
  "$REF" /mnt/f/Aigc/yanying_data/voice_tmp/cq_dialect.wav 2>&1 | tail -4
/root/venvs/tts/bin/python /mnt/f/Aigc/yanying/tts_daemon.py --once \
  "兄弟你快点，怎么还在磨蹭，走，我们去吃火锅，点一些毛肚和鸭肠，非常舒服！" \
  "$REF" /mnt/f/Aigc/yanying_data/voice_tmp/cq_mandarin.wav 2>&1 | tail -4
ls -l /mnt/f/Aigc/yanying_data/voice_tmp/cq_*.wav