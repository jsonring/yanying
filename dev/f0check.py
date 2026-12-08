import subprocess, numpy as np, wave, os

def load(p, sr=16000):
    out = "/tmp/_f0.wav"
    subprocess.run(["ffmpeg","-y","-v","error","-i",p,"-ac","1","-ar",str(sr),out], check=True)
    w = wave.open(out)
    d = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768
    return d, sr

def f0_stats(p):
    x, sr = load(p)
    win = int(sr*0.04); hop = int(sr*0.02)
    f0s = []
    for i in range(0, len(x)-win, hop):
        f = x[i:i+win]
        if np.sqrt((f**2).mean()) < 0.01:
            continue
        f = f - f.mean()
        ac = np.correlate(f, f, 'full')[win-1:]
        lo, hi = int(sr/400), int(sr/60)
        seg = ac[lo:hi]
        if len(seg) == 0: continue
        k = int(np.argmax(seg)) + lo
        if ac[k] > 0.3*ac[0]:
            f0s.append(sr/k)
    f0s = np.array(f0s)
    return (len(x)/sr, float(np.median(f0s)) if len(f0s) else 0.0,
            float(np.percentile(f0s,10)) if len(f0s) else 0, float(np.percentile(f0s,90)) if len(f0s) else 0)

for name, p in [("参考(重庆)", "/mnt/f/Aigc/yanying_data/voices/abb8d954e2.wav"),
                ("成片音轨", "/mnt/f/Aigc/yanying_data/outputs/08a11fc8c575.mp4"),
                ("晓晓内置", "/mnt/f/Aigc/yanying_data/voice_tmp/ref_test.wav")]:
    d, med, p10, p90 = f0_stats(p)
    print("%-10s 时长%.1fs  F0中位 %5.1f Hz  (10%%-%d%%: %.0f~%.0f)" % (name, d, med, 0, p10, p90))