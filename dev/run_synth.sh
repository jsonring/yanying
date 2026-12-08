#!/bin/bash
curl -s -m 900 -X POST http://127.0.0.1:7861/synth \
  -H 'Content-Type: application/json' \
  --data-binary @/mnt/f/Aigc/yanying/synth_req.json
echo
ls -l /mnt/f/Aigc/yanying_data/voice_tmp/out2.wav 2>&1