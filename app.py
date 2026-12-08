#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""言影 YanYing —— 本地数字人口播服务：文字 -> 配音 -> 对口型
录制走 Windows 端 ffmpeg 直采（dshow 摄像头 / gdigrab 屏幕），不依赖浏览器摄像头权限。
"""
import json
import os
import re
import subprocess
import threading
import time
import uuid

from flask import Flask, jsonify, request, send_from_directory

HERE = os.path.dirname(os.path.abspath(__file__))        # .../yanying
BASE = os.path.dirname(HERE)                             # 工作目录：LatentSync / models / ui_data 都在这级
MODELS = os.environ.get("MODELS_DIR", os.path.join(BASE, "models"))

APP_DIR = os.environ.get("YANYING_DATA", os.path.join(BASE, "ui_data"))
UP_DIR = os.path.join(APP_DIR, "uploads")
OUT_DIR = os.path.join(APP_DIR, "outputs")
REC_DIR = os.path.join(APP_DIR, "recs")
VOICE_DIR = os.path.join(APP_DIR, "voices")
VOICE_TMP = os.path.join(APP_DIR, "voice_tmp")
REPO = os.environ.get("LATENTSYNC_REPO", os.path.join(BASE, "LatentSync"))
PY = os.environ.get("LIPSYNC_PY", "/root/venvs/lipsync/bin/python")
WIN_CMD = os.environ.get("WIN_CMD", "/mnt/c/Windows/System32/cmd.exe")
WIN_FFMPEG = os.environ.get("WIN_FFMPEG", "/mnt/d/ffmpeg/bin/ffmpeg.exe")
CAMERA_NAME = os.environ.get("CAMERA_NAME", "Web Camera")
MIC_NAME = os.environ.get("MIC_NAME", "麦克风 (Web Camera)")
TTS_PY = os.environ.get("TTS_PY", "/root/venvs/tts/bin/python")
TTS_SCRIPT = os.path.join(HERE, "tts_daemon.py")
TTS_URL = "http://127.0.0.1:7861"
CHROME_WIN = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
HOME_URL = "http://127.0.0.1:7860/"

for d in (UP_DIR, OUT_DIR, REC_DIR, VOICE_DIR, VOICE_TMP):
    os.makedirs(d, exist_ok=True)

app = Flask(__name__)
JOBS = {}
RECS = {}
LOCK = threading.Lock()

VOICES = [
    ("zh-CN-XiaoxiaoNeural", "晓晓 · 女声·温柔（默认）"),
    ("zh-CN-XiaoyiNeural", "晓伊 · 女声·活泼"),
    ("zh-CN-YunxiNeural", "云希 · 男声·阳光"),
    ("zh-CN-YunyangNeural", "云扬 · 男声·播音"),
    ("zh-CN-YunjianNeural", "云健 · 男声·激情"),
    ("zh-CN-YunxiaNeural", "云夏 · 男声·童声"),
    ("zh-CN-liaoning-XiaobeiNeural", "小北 · 女声·东北话"),
    ("zh-CN-shaanxi-XiaoniNeural", "小妮 · 女声·陕西话"),
    ("zh-HK-HiuMaanNeural", "曉曼 · 女声·粤语（香港）"),
    ("zh-HK-WanLungNeural", "雲龍 · 男声·粤语（香港）"),
    ("zh-TW-HsiaoChenNeural", "曉臻 · 女声·台湾腔"),
    ("zh-TW-YunJheNeural", "雲哲 · 男声·台湾腔"),
    ("en-US-AriaNeural", "Aria · English female"),
]

PAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")


def page_html():
    """前端页面独立放在 index.html，改样式/交互不用动后端。"""
    with open(PAGE_FILE, encoding="utf-8") as fh:
        return fh.read()


# ---------------- 工具 ----------------

def win_path(p):
    """把 /mnt/f/... 转成 Windows 路径 F:\\...（给 Windows 端 ffmpeg 用）"""
    m = re.match(r"^/mnt/([a-zA-Z])/(.*)$", p)
    if not m:
        return p
    return m.group(1).upper() + ":\\" + m.group(2).replace("/", "\\")


def probe(path, entries):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", entries,
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip().splitlines()
        return out
    except Exception:
        return []


def duration(path):
    try:
        return float(probe(path, "format=duration")[0])
    except Exception:
        return 0.0


def normalize_video(src, dst):
    codec = probe(src, "stream=codec_name")
    is_h264 = bool(codec) and codec[0].strip() == "h264"
    if src.lower().endswith(".mp4") and is_h264:
        return src
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", src, "-an",
         "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=25",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst],
        check=True, capture_output=True, text=True, timeout=600,
    )
    return dst


# ---------------- 录制（系统直采） ----------------

def capture_worker(rid, mode_name, seconds):
    rec = RECS[rid]
    out = os.path.join(REC_DIR, rid + ".mp4")
    snap = os.path.join(REC_DIR, rid + ".jpg")
    wout = win_path(out)
    wsnap = win_path(snap)
    if mode_name == "screen":
        src = ["-f", "gdigrab", "-framerate", "25", "-i", "desktop"]
        snap_filter = "fps=2,scale=480:-1"
    else:
        src = ["-f", "dshow", "-i", f"video={CAMERA_NAME}"]
        snap_filter = "fps=4,hflip,scale=480:-1"

    # -t 必须放在 -i 之前（输入级），否则只限制第一路输出，快照那一路会一直录下去
    base = [WIN_FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-t", str(seconds)] + src + [
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-r", "25", wout,
    ]
    # 第二路输出：录制中不断刷新的实时快照，页面里边录边看用来核对镜头
    with_snap = base + ["-map", "0:v", "-vf", snap_filter, "-q:v", "6", "-update", "1", wsnap]
    try:
        start = time.time()
        p = subprocess.run(with_snap, capture_output=True, text=True, timeout=seconds + 40)
        if p.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) == 0:
            # 快照那一路出问题就退回纯录制，保证录制本身不失败
            p = subprocess.run(base, capture_output=True, text=True, timeout=seconds + 40)
        rec["elapsed"] = round(time.time() - start, 1)
        if p.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) == 0:
            msg = (p.stderr or "").strip().splitlines()
            rec["state"] = "error"
            if mode_name == "camera":
                rec["error"] = ("摄像头采集失败，常见原因：设备被其它程序占用、设备名不是 \"" +
                                CAMERA_NAME + "\"。\nffmpeg: " + (msg[-1] if msg else "unknown"))
            else:
                rec["error"] = "屏幕采集失败：" + (msg[-1] if msg else "unknown")
        else:
            rec.update(state="done", file=rid + ".mp4")
    except Exception as e:  # noqa: BLE001
        rec["state"] = "error"
        rec["error"] = str(e)


@app.route("/api/record", methods=["POST"])
def record():
    mode_name = request.args.get("mode", "camera")
    try:
        seconds = int(request.args.get("seconds", 10))
    except ValueError:
        seconds = 10
    seconds = max(1, min(seconds, 15))
    if not os.path.exists(WIN_FFMPEG):
        return jsonify(error="找不到 Windows 端 ffmpeg（" + WIN_FFMPEG + "），无法直采录制")
    rid = uuid.uuid4().hex[:12]
    RECS[rid] = {"state": "recording", "started": time.time(), "file": None, "error": None}
    threading.Thread(target=capture_worker, args=(rid, mode_name, seconds), daemon=True).start()
    return jsonify(id=rid, seconds=seconds)


@app.route("/api/rec-status")
def rec_status():
    r = RECS.get(request.args.get("id", ""))
    if not r:
        return jsonify(state="error", error="录制任务不存在")
    return jsonify(state=r["state"], file=r.get("file"), error=r.get("error"),
                   elapsed=round(time.time() - r["started"], 1) if r["state"] == "recording" else r.get("elapsed", 0))


@app.route("/api/rec-snap")
def rec_snap():
    rid = request.args.get("id", "")
    path = os.path.join(REC_DIR, rid + ".jpg")
    if not rid or not os.path.exists(path):
        return ("", 204)
    try:
        data = open(path, "rb").read()
    except OSError:
        return ("", 204)
    resp = app.response_class(data, mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    return resp


@app.route("/recs/<path:name>")
def recs(name):
    return send_from_directory(REC_DIR, name)


# ---------------- 我的音色（IndexTTS-2 克隆） ----------------

VOICE_META = os.path.join(VOICE_DIR, "voices.json")


def load_voices():
    try:
        return json.load(open(VOICE_META, encoding="utf-8"))
    except Exception:
        return []


def save_voices(items):
    json.dump(items, open(VOICE_META, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def to_ref_wav(src, dst, seconds=15):
    """任意音频/视频 -> 24k 单声道 wav，最长 seconds 秒"""
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-t", str(seconds),
         "-ac", "1", "-ar", "24000", "-af", "highpass=f=60,dynaudnorm", dst],
        check=True, capture_output=True, text=True, timeout=300,
    )
    return dst


def tts_health():
    try:
        import urllib.request
        with urllib.request.urlopen(TTS_URL + "/health", timeout=2) as r:
            return json.loads(r.read().decode()) .get("ok") is True
    except Exception:
        return False


def ensure_tts():
    if tts_health():
        return True
    log = open(os.path.join(APP_DIR, "tts_daemon.log"), "a", encoding="utf-8")
    subprocess.Popen([TTS_PY, TTS_SCRIPT], stdout=log, stderr=subprocess.STDOUT,
                     start_new_session=True)
    for _ in range(40):
        time.sleep(0.5)
        if tts_health():
            return True
    return False


def tts_post(path, payload, timeout=900):
    import urllib.request
    req = urllib.request.Request(TTS_URL + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def synth_clone(text, ref, out):
    job_stage("正在启动本地克隆音色引擎（加载模型约 1 分钟）")
    # 一次性子进程：跑完进程退出，内存/显存全部还给系统，
    # 避免常驻模型和 LatentSync 抢内存把 WSL 撑挂。
    env = dict(os.environ)
    env.update({
        "HF_ENDPOINT": "https://hf-mirror.com",
        "HF_HOME": os.path.join(MODELS, "hf_cache"),
        "HF_HUB_DISABLE_XET": "1",
        "MASKGCT_SEMANTIC_CODEC": os.path.join(MODELS, "IndexTTS-2", "auxiliary", "semantic_codec_model.safetensors"),
        "INDEXTTS_MODEL_DIR": os.path.join(MODELS, "IndexTTS-2"),
    })
    logp = os.path.join(APP_DIR, "tts_synth.log")
    with open(logp, "a", encoding="utf-8") as log:
        try:
            p = subprocess.run([TTS_PY, TTS_SCRIPT, "--once", text, ref, out],
                               stdout=log, stderr=subprocess.STDOUT, env=env, timeout=1800)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError("克隆配音启动失败：" + str(e)[:200])
    if p.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) < 1000:
        tail = ""
        try:
            tail = "\n".join(open(logp, encoding="utf-8", errors="replace").read().splitlines()[-4:])
        except Exception:
            pass
        raise RuntimeError("克隆配音失败：\n" + tail[:400])
    return out


def job_stage(msg):
    st = getattr(threading.current_thread(), "_job", None)
    if st is not None:
        st["stage"] = msg


def atempo_rate(src, dst, rate):
    """把 +10% / -15% 这类语速套到音频上"""
    try:
        pct = int(str(rate).replace("%", "").replace("+", ""))
    except ValueError:
        pct = 0
    if abs(pct) < 1:
        return src
    factor = 1 + pct / 100.0
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter:a", f"atempo={factor:.3f}", dst],
                   check=True, capture_output=True, text=True, timeout=300)
    return dst


# ---------------- 生成 ----------------

def worker(job_id):
    job = JOBS[job_id]
    t0 = time.time()
    try:
        wav = os.path.join(UP_DIR, job_id + ".wav")
        mp3 = os.path.join(UP_DIR, job_id + ".mp3")
        out = os.path.join(OUT_DIR, job_id + ".mp4")

        threading.current_thread()._job = job
        voice = job["voice"]
        if voice.startswith("clone:"):
            vid = voice.split(":", 1)[1]
            ref = os.path.join(VOICE_DIR, vid + ".wav")
            if not os.path.exists(ref):
                raise RuntimeError("这个克隆音色不见了，重新选一个")
            job["progress"] = 6
            raw = os.path.join(UP_DIR, job_id + "_clone.wav")
            synth_clone(job["text"], ref, raw)
            job["stage"] = "克隆配音完成，正在整理音频"
            raw2 = atempo_rate(raw, os.path.join(UP_DIR, job_id + "_rate.wav"), job["rate"])
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", raw2, "-ar", "16000", "-ac", "1",
                 "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", wav],
                check=True, capture_output=True, text=True, timeout=300,
            )
        else:
            job["stage"], job["progress"] = "正在配音（edge-tts）", 6
            subprocess.run(
                ["/root/venvs/lipsync/bin/edge-tts", "--voice", voice,
                 "--rate=" + job["rate"], "--text", job["text"], "--write-media", mp3],
                check=True, capture_output=True, text=True, timeout=300,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "16000", "-ac", "1", wav],
                check=True, capture_output=True, text=True, timeout=300,
            )

        job["stage"], job["progress"] = "正在规范化视频（转 25fps / h264）", 12
        video = normalize_video(job["video"], os.path.join(UP_DIR, job_id + "_norm.mp4"))

        adur = duration(wav)
        vdur = duration(video)
        job["stage"] = f"生成口型视频（视频 {vdur:.1f}s / 配音 {adur:.1f}s）"
        job["progress"] = 15

        env = dict(os.environ, HF_ENDPOINT="https://huggingface.co",
                   SD_VAE_PATH=os.path.join(MODELS, "sd-vae-ft-mse"))
        proc = subprocess.Popen(
            [PY, "-m", "scripts.inference",
             "--unet_config_path", "configs/unet/stage2.yaml",
             "--inference_ckpt_path", "checkpoints/latentsync_unet.pt",
             "--inference_steps", "20", "--guidance_scale", "1.5", "--enable_deepcache",
             "--video_path", video, "--audio_path", wav, "--video_out_path", out],
            cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1,
        )
        pat = re.compile(r"(\d+)/(\d+)\s*\[")
        tail = []
        log_path = os.path.join(UP_DIR, job_id + ".log")
        with open(log_path, "w", encoding="utf-8") as fh:
            for line in proc.stdout:
                fh.write(line)
                tail.append(line.rstrip())
                del tail[:-40]
                m = pat.search(line)
                if m:
                    cur, tot = int(m.group(1)), int(m.group(2))
                    job["progress"] = max(job["progress"], 15 + 80 * cur / max(1, tot))
        proc.wait()
        if proc.returncode != 0 or not os.path.exists(out):
            blob = "\n".join(tail)
            if "Face not detected" in blob:
                raise RuntimeError("视频里没检测到人脸。录制时请让脸完整出现在画面中间、光线别太暗，"
                                   "脸占画面 1/3 以上（现在的画面可能只拍到了背景）。")
            last = [l for l in tail if l.strip()][-1:] or ["未知错误"]
            raise RuntimeError("推理失败：" + last[0][:200])

        job.update(state="done", file=job_id + ".mp4",
                   elapsed=round(time.time() - t0), progress=100, stage="完成")
    except subprocess.CalledProcessError as e:
        job["state"] = "error"
        job["error"] = (str(e.stderr or e) or "外部命令失败")[:300]
    except Exception as e:  # noqa: BLE001
        job["state"] = "error"
        job["error"] = str(e)


@app.route("/api/voices")
def api_voices():
    items = load_voices()
    out = []
    for v in items:
        p2 = os.path.join(VOICE_DIR, v["id"] + ".wav")
        if not os.path.exists(p2):
            continue
        out.append({"id": v["id"], "name": v["name"], "created": v.get("created", ""),
                    "seconds": round(duration(p2), 1)})
    return jsonify(voices=out)


@app.route("/api/voices", methods=["POST"])
def add_voice():
    name = (request.form.get("name") or "").strip() or "我的音色"
    rec_id = request.form.get("rec_id") or ""
    f = request.files.get("audio")
    vid = uuid.uuid4().hex[:10]
    dst = os.path.join(VOICE_DIR, vid + ".wav")
    try:
        if rec_id:
            src = os.path.join(VOICE_TMP, rec_id + ".wav")
            if not os.path.exists(src):
                return jsonify(error="录音文件不存在，重新录一次")
            to_ref_wav(src, dst)
        elif f:
            ext = os.path.splitext(f.filename or "a.wav")[1].lower() or ".wav"
            tmp = os.path.join(VOICE_TMP, vid + ext)
            f.save(tmp)
            to_ref_wav(tmp, dst)
            os.remove(tmp)
        else:
            return jsonify(error="需要一段参考音频")
    except subprocess.CalledProcessError as e:
        return jsonify(error="音频处理失败：" + (e.stderr or "")[:200])
    items = load_voices()
    items.append({"id": vid, "name": name, "created": time.strftime("%Y-%m-%d %H:%M")})
    save_voices(items)
    return jsonify(ok=True, id=vid, name=name, seconds=round(duration(dst), 1))


@app.route("/api/voices/<vid>", methods=["DELETE"])
def del_voice(vid):
    save_voices([v for v in load_voices() if v["id"] != vid])
    p2 = os.path.join(VOICE_DIR, vid + ".wav")
    if os.path.exists(p2):
        os.remove(p2)
    return jsonify(ok=True)


@app.route("/voices/<path:name>")
def voice_file(name):
    return send_from_directory(VOICE_DIR, name)


@app.route("/api/record-audio", methods=["POST"])
def record_audio():
    try:
        seconds = int(request.args.get("seconds", 8))
    except ValueError:
        seconds = 8
    seconds = max(3, min(seconds, 20))
    rid = uuid.uuid4().hex[:12]
    out = os.path.join(VOICE_TMP, rid + ".wav")
    cmd = [WIN_FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
           "-f", "dshow", "-i", f"audio={MIC_NAME}", "-t", str(seconds),
           "-ac", "1", "-ar", "24000", win_path(out)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=seconds + 30)
    except Exception as e:  # noqa: BLE001
        return jsonify(error="录音失败：" + str(e))
    if p.returncode != 0 or not os.path.exists(out):
        tail = (p.stderr or "").strip().splitlines()
        return jsonify(error="麦克风打不开（系统级麦克风权限被关掉了）。\n"
                             "打开：设置 → 隐私和安全性 → 麦克风 → 打开「麦克风访问」，然后再点一次。\n"
                             "也可以直接把手机录的音/一段视频上传上来。\nffmpeg: " +
                             (tail[-1] if tail else "unknown"))
    return jsonify(ok=True, id=rid, seconds=round(duration(out), 1))


@app.route("/")
def index():
    opts = "".join(f'<option value="{v}">{n}</option>' for v, n in VOICES)
    return page_html().replace("__VOICES__", opts)


@app.route("/api/open-browser", methods=["POST"])
def open_browser():
    target = request.args.get("target", "chrome")
    try:
        if target == "chrome" and os.path.exists("/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"):
            subprocess.Popen([WIN_CMD, "/c", "start", "", CHROME_WIN, HOME_URL],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen([WIN_CMD, "/c", "start", "", HOME_URL],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return jsonify(ok=True, target=target)
    except Exception as e:  # noqa: BLE001
        return jsonify(ok=False, error=str(e))


@app.route("/api/generate", methods=["POST"])
def generate():
    text = (request.form.get("text") or "").strip()
    voice = request.form.get("voice") or "zh-CN-XiaoxiaoNeural"
    rate = request.form.get("rate") or "+0%"
    rec_id = request.form.get("rec_id") or ""
    f = request.files.get("video")
    if not text:
        return jsonify(error="文案不能为空")

    jid = uuid.uuid4().hex[:12]
    if rec_id:
        src = os.path.join(REC_DIR, rec_id + ".mp4")
        if not os.path.exists(src):
            return jsonify(error="录制文件不存在，重新录一段")
        vpath = src
    elif f:
        ext = os.path.splitext(f.filename or "v.mp4")[1].lower() or ".mp4"
        vpath = os.path.join(UP_DIR, jid + ext)
        f.save(vpath)
        if os.path.getsize(vpath) < 10 * 1024:
            return jsonify(error="视频文件是空的")
    else:
        return jsonify(error="没有人像视频")

    with LOCK:
        JOBS[jid] = {"state": "running", "stage": "排队中", "progress": 2,
                     "video": vpath, "text": text, "voice": voice, "rate": rate,
                     "elapsed": 0, "file": None, "error": None}
    threading.Thread(target=worker, args=(jid,), daemon=True).start()
    return jsonify(id=jid)


@app.route("/api/status")
def status():
    job = JOBS.get(request.args.get("id", ""))
    if not job:
        return jsonify(state="error", error="任务不存在")
    return jsonify(state=job["state"], stage=job.get("stage", ""),
                   progress=round(job.get("progress", 0), 1),
                   elapsed=job.get("elapsed", 0), file=job.get("file"),
                   error=job.get("error"))


@app.route("/files/<path:name>")
def files(name):
    return send_from_directory(OUT_DIR, name)


if __name__ == "__main__":
    print("serving on 0.0.0.0:7860", flush=True)
    app.run(host="0.0.0.0", port=7860, threaded=True)