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

# ===== UI：样式 =====
rep(
'''  .toplink { float:right; font-size:12.5px; color:#2563eb; cursor:pointer; margin-top:4px; }''',
'''  .toplink { float:right; font-size:12.5px; color:#2563eb; cursor:pointer; margin-top:4px; }
  .vtabs { display:flex; gap:6px; margin-bottom:8px; }
  .vtab { flex:1; text-align:center; padding:7px; font-size:12px; border:1px solid #dfe3e8;
          border-radius:8px; background:#fafbfc; color:#6b7280; cursor:pointer; }
  .vtab.on { border-color:#2563eb; background:#eff6ff; color:#1d4ed8; font-weight:600; }
  .vlist { display:flex; flex-direction:column; gap:8px; margin-bottom:8px; }
  .vitem { border:1px solid #e5e7eb; border-radius:10px; padding:8px 10px; background:#fff; }
  .vhead { display:flex; align-items:center; gap:8px; font-size:13px; }
  .vhead b { flex:1; font-weight:600; }
  .vhead span { color:#9ca3af; font-size:11.5px; }
  .vhead a { color:#dc2626; font-size:12px; cursor:pointer; }
  .vitem audio { width:100%; height:30px; margin-top:6px; }
  .vitem.sel { border-color:#2563eb; box-shadow:0 0 0 2px #dbeafe; }
  #voiceForm input[type=text] { width:100%; padding:9px; border:1px solid #dfe3e8; border-radius:9px;
                                font-size:13px; margin-bottom:8px; }
  .empty { font-size:12.5px; color:#9ca3af; padding:10px 0; }''')

# ===== UI：音色区块 =====
rep(
'''    <div class="row">
      <div>
        <label>音色</label>
        <select id="voice">__VOICES__</select>
      </div>
      <div>
        <label>语速</label>
        <select id="rate">
          <option value="-15%">慢一点（-15%）</option>
          <option value="-5%">稍慢（-5%）</option>
          <option value="+0%" selected>正常</option>
          <option value="+10%">稍快（+10%）</option>
          <option value="+20%">快（+20%）</option>
        </select>
      </div>
    </div>''',
'''    <div class="row">
      <div>
        <label>音色</label>
        <div class="vtabs">
          <div class="vtab on" id="vtabBuiltin">内置音色</div>
          <div class="vtab" id="vtabClone">我的音色（克隆）</div>
        </div>
        <div id="builtinBox">
          <select id="voice">__VOICES__</select>
        </div>
        <div id="cloneBox" style="display:none">
          <div class="vlist" id="voiceList"></div>
          <button class="ghost" id="btnAddVoice">＋ 新增音色（上传音频 / 录一段）</button>
          <div id="voiceForm" style="display:none;margin-top:10px">
            <input type="text" id="voiceName" placeholder="给音色起个名字，比如「我自己」">
            <input type="file" id="voiceFile" accept="audio/*,video/*">
            <button class="ghost" id="btnMicRec">用麦克风录 8 秒</button>
            <div class="timer" id="micTimer">未开始</div>
            <button class="ghost" id="btnSaveVoice" style="background:#2563eb;color:#fff;border-color:#2563eb">保存音色</button>
          </div>
          <div class="hint">参考音频 5~15 秒最合适，一个人说话、安静环境、不要有背景音乐。也可以上传一段有说话声的视频，会自动抽音轨。</div>
        </div>
      </div>
      <div>
        <label>语速</label>
        <select id="rate">
          <option value="-15%">慢一点（-15%）</option>
          <option value="-5%">稍慢（-5%）</option>
          <option value="+0%" selected>正常</option>
          <option value="+10%">稍快（+10%）</option>
          <option value="+20%">快（+20%）</option>
        </select>
      </div>
    </div>''')

# ===== UI：脚本逻辑 =====
rep(
'''$('openSys').onclick = () => fetch('/api/open-browser?target=chrome', { method: 'POST' }).catch(() => {});''',
'''$('openSys').onclick = () => fetch('/api/open-browser?target=chrome', { method: 'POST' }).catch(() => {});

// ---------- 音色：内置 / 我的音色 ----------
let voiceMode = 'builtin';
let curVoice = null;      // 当前选中的克隆音色 id
let micRecId = null;
const voiceCache = [];

async function loadVoices() {
  let r;
  try { r = await (await fetch('/api/voices')).json(); } catch (e) { return; }
  voiceCache.length = 0;
  r.voices.forEach(v => voiceCache.push(v));
  renderVoices();
}

function renderVoices() {
  const box = $('voiceList');
  box.innerHTML = '';
  if (!voiceCache.length) {
    box.innerHTML = '<div class="empty">还没有自己的音色，点下面新增一个。</div>';
    return;
  }
  voiceCache.forEach(v => {
    const d = document.createElement('div');
    d.className = 'vitem' + (curVoice === v.id ? ' sel' : '');
    d.innerHTML = '<div class="vhead"><b>' + v.name + '</b><span>' + v.seconds + ' 秒</span>' +
                  '<a data-del="' + v.id + '">删除</a></div>' +
                  '<audio controls preload="none" src="/voices/' + v.id + '.wav"></audio>';
    d.onclick = e => {
      if (e.target.dataset.del) return;
      if (e.target.tagName === 'AUDIO' || e.target.closest('audio')) return;
      curVoice = v.id;
      renderVoices();
    };
    const del = d.querySelector('[data-del]');
    del.onclick = async e => {
      e.stopPropagation();
      if (!confirm('删掉音色「' + v.name + '」？')) return;
      await fetch('/api/voices/' + v.id, { method: 'DELETE' });
      if (curVoice === v.id) curVoice = null;
      loadVoices();
    };
    box.appendChild(d);
  });
}

$('vtabBuiltin').onclick = () => {
  voiceMode = 'builtin';
  $('vtabBuiltin').classList.add('on'); $('vtabClone').classList.remove('on');
  $('builtinBox').style.display = 'block'; $('cloneBox').style.display = 'none';
};
$('vtabClone').onclick = () => {
  voiceMode = 'clone';
  $('vtabClone').classList.add('on'); $('vtabBuiltin').classList.remove('on');
  $('builtinBox').style.display = 'none'; $('cloneBox').style.display = 'block';
  loadVoices();
};

$('btnAddVoice').onclick = () => {
  const f = $('voiceForm');
  f.style.display = f.style.display === 'none' ? 'block' : 'none';
};

$('btnMicRec').onclick = async () => {
  const t = $('micTimer');
  t.className = 'timer run';
  t.textContent = '正在录音…';
  $('btnMicRec').disabled = true;
  let r;
  try { r = await (await fetch('/api/record-audio?seconds=8', { method: 'POST' })).json(); }
  catch (e) { r = { error: String(e) }; }
  $('btnMicRec').disabled = false;
  t.className = 'timer';
  if (r.error) { t.textContent = '录音失败'; showBanner(r.error); return; }
  micRecId = r.id;
  t.textContent = '录好了（' + r.seconds + ' 秒），可以保存音色';
};

$('btnSaveVoice').onclick = async () => {
  const name = $('voiceName').value.trim();
  const f = $('voiceFile').files[0];
  if (!f && !micRecId) return showBanner('先选一段音频，或者用麦克风录一段');
  const fd = new FormData();
  fd.append('name', name || '我的音色');
  if (f) fd.append('audio', f, f.name);
  if (micRecId && !f) fd.append('rec_id', micRecId);
  $('btnSaveVoice').disabled = true;
  $('btnSaveVoice').textContent = '保存中…（首次会慢一点）';
  let r;
  try { r = await (await fetch('/api/voices', { method: 'POST', body: fd })).json(); }
  catch (e) { r = { error: String(e) }; }
  $('btnSaveVoice').disabled = false;
  $('btnSaveVoice').textContent = '保存音色';
  if (r.error) return showBanner(r.error);
  micRecId = null;
  $('voiceName').value = ''; $('voiceFile').value = '';
  $('voiceForm').style.display = 'none';
  $('micTimer').textContent = '未开始';
  $('banner').classList.remove('show');
  curVoice = r.id;
  loadVoices();
};''')

rep(
'''  fd.append('text', text);
  fd.append('voice', $('voice').value);
  fd.append('rate', $('rate').value);''',
'''  fd.append('text', text);
  if (voiceMode === 'clone') {
    if (!curVoice) return setMsg('先选一个你自己的音色（没有就点「新增音色」）', true);
    fd.append('voice', 'clone:' + curVoice);
  } else {
    fd.append('voice', $('voice').value);
  }
  fd.append('rate', $('rate').value);''')

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched", n, "spots")