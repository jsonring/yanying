import io, sys

p = "/mnt/f/Aigc/yanying/app.py"
s = io.open(p, encoding="utf-8").read()
n = 0

def rep(old, new):
    global s, n
    if old not in s:
        print("MISS>>>", old[:80].replace("\n", " | "))
        sys.exit(1)
    s = s.replace(old, new, 1)
    n += 1

# ---------- 1. 常量 ----------
rep(
'''REC_DIR = os.path.join(APP_DIR, "recs")''',
'''REC_DIR = os.path.join(APP_DIR, "recs")
VOICE_DIR = os.path.join(APP_DIR, "voices")
VOICE_TMP = os.path.join(APP_DIR, "voice_tmp")''')

rep(
'''CAMERA_NAME = os.environ.get("CAMERA_NAME", "Web Camera")''',
'''CAMERA_NAME = os.environ.get("CAMERA_NAME", "Web Camera")
MIC_NAME = os.environ.get("MIC_NAME", "麦克风 (Web Camera)")
TTS_PY = "/root/venvs/tts/bin/python"
TTS_SCRIPT = "/mnt/f/Aigc/yanying/tts_daemon.py"
TTS_URL = "http://127.0.0.1:7861"''')

rep(
'''for d in (UP_DIR, OUT_DIR, REC_DIR):''',
'''for d in (UP_DIR, OUT_DIR, REC_DIR, VOICE_DIR, VOICE_TMP):''')

# ---------- 2. 音色库 / TTS 客户端 ----------
rep(
'''# ---------------- 生成 ----------------

def worker(job_id):''',
'''# ---------------- 我的音色（IndexTTS-2 克隆） ----------------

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
    job_stage("正在启动本地克隆音色引擎（首次约 1 分钟）")
    if not ensure_tts():
        raise RuntimeError("克隆音色服务没起来，看 /mnt/f/Aigc/yanying_data/tts_daemon.log")
    try:
        r = tts_post("/synth", {"text": text, "ref": ref, "out": out})
    except Exception as e:  # noqa: BLE001
        raise RuntimeError("克隆配音请求失败：" + str(e)[:200])
    if not r.get("ok"):
        raise RuntimeError("克隆配音失败：" + str(r.get("error"))[:300])
    # 生成完立刻释放显存，给后面的对口型让地方
    try:
        tts_post("/unload", {}, timeout=60)
    except Exception:
        pass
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

def worker(job_id):''')

# ---------- 3. worker 配音分支 ----------
rep(
'''        job["stage"], job["progress"] = "正在配音（edge-tts）", 6
        subprocess.run(
            ["/root/venvs/lipsync/bin/edge-tts", "--voice", job["voice"],
             "--rate=" + job["rate"], "--text", job["text"], "--write-media", mp3],
            check=True, capture_output=True, text=True, timeout=300,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "16000", "-ac", "1", wav],
            check=True, capture_output=True, text=True, timeout=300,
        )''',
'''        threading.current_thread()._job = job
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
            )''')

# ---------- 4. 音色库接口 ----------
rep(
'''@app.route("/")
def index():''',
'''@app.route("/api/voices")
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
        return jsonify(error="麦克风打不开（系统级麦克风权限被关掉了）。\\n"
                             "打开：设置 → 隐私和安全性 → 麦克风 → 打开「麦克风访问」，然后再点一次。\\n"
                             "也可以直接把手机录的音/一段视频上传上来。\\nffmpeg: " +
                             (tail[-1] if tail else "unknown"))
    return jsonify(ok=True, id=rid, seconds=round(duration(out), 1))


@app.route("/")
def index():''')

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched", n, "spots")