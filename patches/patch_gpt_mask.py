import re, io, sys
p = "/root/venvs/tts/lib/python3.10/site-packages/indextts/gpt/model_v2.py"
src = open(p, encoding="utf-8").read()
if "AUTOPATCH_MASK" in src:
    print("already patched"); sys.exit(0)

anchor = "        mel_len = self.cached_mel_emb.shape[1]\n"
assert src.count(anchor) == 1, src.count(anchor)

ins = anchor + """        # AUTOPATCH_MASK: transformers>=5 不再自动补 attention_mask，这里按 past 长度重建全 1 mask
        if attention_mask is None:
            _pl = 0
            try:
                _pl = past_key_values.get_seq_length() if past_key_values is not None else 0
            except Exception:
                _pl = 0
            attention_mask = torch.ones(
                (input_ids.shape[0], _pl + input_ids.shape[1]),
                dtype=torch.long,
                device=input_ids.device,
            )
"""
src = src.replace(anchor, ins)
open(p, "w", encoding="utf-8").write(src)
print("patched ok")