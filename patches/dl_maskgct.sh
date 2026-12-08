#!/bin/bash
set -e
mkdir -p /mnt/f/Aigc/models/IndexTTS-2/auxiliary
cd /mnt/f/Aigc/models/IndexTTS-2/auxiliary
curl -L --retry 5 --retry-delay 2 -C - -o semantic_codec_model.safetensors \
  "https://hf-mirror.com/amphion/MaskGCT/resolve/main/semantic_codec/model.safetensors"
ls -lh semantic_codec_model.safetensors