import re, subprocess, json
slugs = ["speaking","talking","interview","presenter","video-call","business-woman","business-man","explaining","explaining-something","gesturing","office-worker","student"]
seen = {}
for s in slugs:
    u = "https://mixkit.co/free-stock-video/%s/" % s
    r = subprocess.run(["curl","-s","-L","-A","Mozilla/5.0",u], capture_output=True, text=True, encoding="utf-8", errors="replace")
    html = r.stdout or ""
    for m in re.finditer(r'<a href="(/free-stock-video/[^"]+)" class="item-grid-video-player__overlay-link">\s*([^<]+?)\s*</a>', html):
        href, title = m.group(1), m.group(2).strip()
        vid = re.search(r'-(\d+)/$', href)
        if vid:
            seen.setdefault(vid.group(1), (title, s))
print("total", len(seen))
for k, v in seen.items():
    print(k, "|", v[1], "|", v[0])
json.dump(seen, open("/mnt/f/Aigc/yanying/mixkit_list2.json","w"), ensure_ascii=False)