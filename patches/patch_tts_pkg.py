import io, os

p = "/root/venvs/tts/lib/python3.10/site-packages/indextts/infer_v2.py"
s = io.open(p, encoding="utf-8").read()

OLD = 'semantic_code_ckpt = hf_hub_download("amphion/MaskGCT", filename="semantic_codec/model.safetensors")'
NEW = ('_local_ckpt = os.environ.get("MASKGCT_SEMANTIC_CODEC")\n'
       '        semantic_code_ckpt = (_local_ckpt if _local_ckpt and os.path.exists(_local_ckpt)\n'
       '                              else hf_hub_download("amphion/MaskGCT", filename="semantic_codec/model.safetensors"))')

if "_local_ckpt" in s:
    print("already patched")
else:
    assert OLD in s, "anchor not found"
    s = s.replace(OLD, NEW, 1)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("patched semantic codec path")

# 确保 os 已导入
if "\nimport os\n" not in s.split("class ")[0]:
    print("WARN: check os import")