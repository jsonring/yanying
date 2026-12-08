import json, time, urllib.request, websocket

TEXT = "家人们，现在在本地搭建一个生成数字人视频也太简单了，来看效果~"

def page_ws():
    data = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list'))
    for t in data:
        if t.get('type') == 'page' and '7860' in t.get('url', ''):
            return t['webSocketDebuggerUrl']
    raise SystemExit('no page')

ws = websocket.create_connection(page_ws(), timeout=30)
_id = [0]

def cmd(method, **params):
    _id[0] += 1
    ws.send(json.dumps({'id': _id[0], 'method': method, 'params': params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == _id[0]:
            return msg

def js(expr):
    r = cmd('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)
    return r.get('result', {}).get('result', {}).get('value')

def wait_until(t0, sec):
    left = t0 + sec - time.time()
    if left > 0:
        time.sleep(left)

# 复位页面到干净首页
js("location.reload()")
time.sleep(2.2)
js("window.scrollTo(0,0)")
time.sleep(0.4)

# 开始录屏
req = urllib.request.Request('http://127.0.0.1:7860/api/record?mode=screen&seconds=15', method='POST')
rec = json.load(urllib.request.urlopen(req))
rid = rec['id']
print('rec_id=' + rid, flush=True)
t0 = time.time()

# 1) 点文案框并逐字输入
wait_until(t0, 0.9)
js("document.getElementById('text').focus()")
time.sleep(0.35)
for ch in TEXT:
    cmd('Input.insertText', text=ch)
    time.sleep(0.045)

# 2) 切到「我的音色（克隆）」
wait_until(t0, 3.4)
js("document.getElementById('vtabClone').click()")
time.sleep(1.6)

# 慢慢把音色列表滚进视野
js("document.getElementById('voiceList').scrollIntoView({block:'center', behavior:'smooth'})")
wait_until(t0, 5.6)

# 3) 选中「高育良」
ok = js("""(() => {
  const items = [...document.querySelectorAll('.vitem')];
  const t = items.find(d => d.querySelector('b') && d.querySelector('b').textContent.trim() === '高育良');
  if (!t) return 'notfound:' + items.length;
  t.scrollIntoView({block:'center', behavior:'smooth'});
  t.dataset.demo = 'target';
  return 'ok';
})()""")
print('pick=' + str(ok), flush=True)
wait_until(t0, 7.0)
js("""(() => {
  const t = document.querySelector('.vitem[data-demo="target"]');
  if (t) { const b = t.querySelector('b'); (b || t).click(); }
  return 'clicked';
})()""")
wait_until(t0, 8.6)

# 4) 滚到「开始生成」并停留
js("document.getElementById('go').scrollIntoView({block:'center', behavior:'smooth'})")
wait_until(t0, 10.2)
js("window.scrollBy(0, -40)")
wait_until(t0, 14.6)
print('done', flush=True)
ws.close()