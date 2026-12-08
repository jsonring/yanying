#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IndexTTS-2 本地语音克隆微服务（独立进程，独立 venv）。

启动：/root/venvs/tts/bin/python tts_daemon.py
接口：
  POST /synth  {"text": "...", "ref": "/path/ref.wav", "out": "/path/out.wav"}
  POST /unload   立刻释放显存（给 LatentSync 让位）
  GET  /health
"""
import json
import os
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)          # 工作目录（与 yanying 同级）
MODEL_DIR = os.environ.get("INDEXTTS_MODEL_DIR", os.path.join(BASE, "models", "IndexTTS-2"))
IDLE_UNLOAD = int(os.environ.get("IDLE_UNLOAD", "300"))

from flask import Flask, jsonify, request

app = Flask(__name__)
_tts = None
_lock = threading.Lock()
_last_use = 0.0


def get_tts():
    global _tts, _last_use
    with _lock:
        if _tts is None:
            from indextts import IndexTTS2
            print("[tts] loading model ...", flush=True)
            t0 = time.time()
            _tts = IndexTTS2(model_dir=MODEL_DIR)
            print("[tts] loaded in %.1fs" % (time.time() - t0), flush=True)
        _last_use = time.time()
        return _tts


def unload():
    global _tts
    with _lock:
        _tts = None
        try:
            import torch
            torch.cuda.empty_cache()
        except Exception:
            pass
        print("[tts] unloaded", flush=True)


def idle_watch():
    while True:
        time.sleep(15)
        if _tts is not None and time.time() - _last_use > IDLE_UNLOAD:
            unload()


@app.route("/health")
def health():
    return jsonify(ok=True, loaded=_tts is not None)


@app.route("/unload", methods=["POST"])
def do_unload():
    unload()
    return jsonify(ok=True)


@app.route("/synth", methods=["POST"])
def synth():
    d = request.get_json(force=True)
    text = (d.get("text") or "").strip()
    ref = d.get("ref")
    out = d.get("out")
    if not text or not ref or not out:
        return jsonify(ok=False, error="text/ref/out 必填")
    if not os.path.exists(ref):
        return jsonify(ok=False, error="参考音频不存在: " + ref)
    try:
        t0 = time.time()
        tts = get_tts()
        tts.infer(spk_audio_prompt=ref, text=text, output_path=out, verbose=False)
        if not os.path.exists(out) or os.path.getsize(out) < 1000:
            return jsonify(ok=False, error="没有生成音频")
        return jsonify(ok=True, seconds=round(time.time() - t0, 1), size=os.path.getsize(out))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        return jsonify(ok=False, error=str(e)[:400])


if __name__ == "__main__":
    # 一次性模式：进程内加载 -> 合成 -> 退出，内存/显存全部还给系统
    # 用法：python tts_daemon.py --once "<text>" <ref.wav> <out.wav>
    if "--once" in sys.argv:
        i = sys.argv.index("--once")
        text, ref, out = sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3]
        from indextts import IndexTTS2

        t0 = time.time()
        print("[tts] loading model ...", flush=True)
        tts = IndexTTS2(model_dir=MODEL_DIR)
        print("[tts] loaded in %.1fs" % (time.time() - t0), flush=True)
        tts.infer(spk_audio_prompt=ref, text=text, output_path=out, verbose=False)
        if not os.path.exists(out) or os.path.getsize(out) < 1000:
            print("[tts] ERROR 没有生成音频")
            sys.exit(2)
        print("[tts] OK %.1fs %d bytes" % (time.time() - t0, os.path.getsize(out)))
        sys.exit(0)

    threading.Thread(target=idle_watch, daemon=True).start()
    print("[tts] daemon on 7861, model dir", MODEL_DIR, flush=True)
    app.run(host="127.0.0.1", port=7861, threaded=True, use_reloader=False)