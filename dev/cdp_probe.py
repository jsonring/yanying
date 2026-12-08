import json, urllib.request, websocket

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

print(js("""(() => {
  const els=[...document.querySelectorAll('*')].filter(e=>e.children.length===0 && /内置音色|我的音色/.test(e.textContent));
  return els.map(e=>e.tagName+'|cls='+e.className+'|parent='+(e.parentElement.className)+'|txt='+e.textContent.trim()).join('\\n');
})()"""))
print('--- click tab ---')
print(js("""(() => {
  const el=[...document.querySelectorAll('*')].find(e=>e.children.length===0 && e.textContent.trim()==='我的音色（克隆）');
  (el.closest('button')||el).click();
  return 'clicked';
})()"""))
print('--- cards ---')
print(js("""(() => {
  const els=[...document.querySelectorAll('*')].filter(e=>e.children.length===0 && e.textContent.trim().startsWith('高育良'));
  return els.map(e=>e.tagName+'|cls='+e.className+'|parentCls='+e.parentElement.className+'|gpCls='+e.parentElement.parentElement.className).join('\\n');
})()"""))
print('--- card html sample ---')
print(js("""(() => {
  const el=[...document.querySelectorAll('*')].find(e=>e.children.length===0 && e.textContent.trim().startsWith('高育良'));
  return el ? el.parentElement.parentElement.outerHTML.slice(0,600) : 'none';
})()"""))
ws.close()