#!/bin/bash
cd /mnt/f/Aigc/yanying || exit 1
export HF_ENDPOINT=https://hf-mirror.com
export HF_HOME=/mnt/f/Aigc/models/hf_cache
export HF_HUB_DISABLE_XET=1
export MASKGCT_SEMANTIC_CODEC=/mnt/f/Aigc/models/IndexTTS-2/auxiliary/semantic_codec_model.safetensors
exec /root/venvs/tts/bin/python tts_daemon.py >> /mnt/f/Aigc/yanying_data/tts_daemon.log 2>&1