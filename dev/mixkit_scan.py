import re, subprocess, json
urls = [
 "https://mixkit.co/free-stock-video/woman-talking/",
 "https://mixkit.co/free-stock-video/man-talking/",
 "https://mixkit.co/free-stock-video/talking-head/",
 "https://mixkit.co/free-stock-video/vlog/",
 "https://mixkit.co/free-stock-video/selfie/",
]
seen = {}
for u in urls:
    html = subprocess.run(["curl","-s","-L","-A","Mozilla/5.0",u], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    for m in re.finditer(r'<a href="(/free-stock-video/[^"]+)" class="item-grid-video-player__overlay-link">\s*([^<]+?)\s*</a>', html):
        href, title = m.group(1), m.group(2).strip()
        vid = re.search(r'-(\d+)/$', href)
        if vid:
            seen[vid.group(1)] = (title, "https://mixkit.co" + href)
print(len(seen))
for k, v in list(seen.items())[:40]:
    print(k, "|", v[0])
json.dump({k: v for k, v in seen.items()}, open("/mnt/f/Aigc/yanying/mixkit_list.json","w"), ensure_ascii=False)