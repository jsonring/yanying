import io
p = "/mnt/f/Aigc/yanying/app.py"
s = io.open(p, encoding="utf-8").read()

a = '<h1>言影 · 本地数字人口播台生成 <span class="toplink" id="openSys">在系统浏览器打开 ↗</span></h1>'
b = '<h1>言影 · 本地数字人口播台生成</h1>'
if a in s:
    s = s.replace(a, b)

c = "$('openSys').onclick = () => fetch('/api/open-browser?target=chrome', { method: 'POST' }).catch(() => {});\n"
if c in s:
    s = s.replace(c, "")

io.open(p, "w", encoding="utf-8").write(s)
print("removed link:", "openSys" not in s.split("</head>")[1])