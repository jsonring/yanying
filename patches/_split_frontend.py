# -*- coding: utf-8 -*-
"""把 app.py 里内联的 PAGE 前端拆成 index.html，并把启动脚本收进项目目录。"""
import io, os, shutil

APP = r"F:\Aigc\yanying\app.py"
HTML = r"F:\Aigc\yanying\index.html"

lines = io.open(APP, encoding="utf-8", newline="").read().split("\n")

start = None
for i, ln in enumerate(lines):
    if ln.startswith('PAGE = r"""'):
        start = i
        break
assert start is not None, "找不到 PAGE 起始行"

end = None
for j in range(start + 1, len(lines)):
    if lines[j].rstrip() == '"""':
        end = j
        break
assert end is not None, "找不到 PAGE 结束行"

html = "\n".join(lines[start + 1:end])
io.open(HTML, "w", encoding="utf-8", newline="\n").write(html + "\n")
print("index.html 写出:", len(html), "字符，源行", start + 1, "-", end + 1)

loader = [
    'PAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")',
    '',
    '',
    'def page_html():',
    '    """前端页面独立放在 index.html，改样式/交互不用动后端。"""',
    '    with open(PAGE_FILE, encoding="utf-8") as fh:',
    '        return fh.read()',
]
new_lines = lines[:start] + loader + lines[end + 1:]

src = "\n".join(new_lines).replace(
    'return PAGE.replace("__VOICES__", opts)',
    'return page_html().replace("__VOICES__", opts)',
)
io.open(APP, "w", encoding="utf-8", newline="").write(src)
print("app.py 已改为读取 index.html")

# ---- 启动脚本收进项目目录 ----
moves = [
    (r"F:\Aigc\启动.bat", r"F:\Aigc\yanying\启动.bat"),
    (r"F:\Aigc\启动.ps1", r"F:\Aigc\yanying\启动.ps1"),
    (r"F:\Aigc\t2v.ps1", r"F:\Aigc\yanying\t2v.ps1"),
    (r"F:\Aigc\lipsync.ps1", r"F:\Aigc\yanying\lipsync.ps1"),
]
for src_p, dst_p in moves:
    if os.path.exists(dst_p):
        print("已存在，跳过:", dst_p)
        continue
    if os.path.exists(src_p):
        shutil.move(src_p, dst_p)
        print("移入:", dst_p)
    else:
        print("源不存在:", src_p)

# 启动.ps1 里的品牌注释
p = r"F:\Aigc\yanying\启动.ps1"
t = io.open(p, encoding="utf-8", newline="").read()
t = t.replace("# 一键启动：数字人视频本地服务（WSL + LatentSync + edge-tts）",
              "# 言影 YanYing 一键启动：WSL + LatentSync(口型) + IndexTTS-2/edge-tts(配音)")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("启动.ps1 注释已更新")
print("done")