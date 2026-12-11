#!/usr/bin/env python3
"""Video downloader backend: paste a link, get the available qualities or an MP3.

Standard library only. yt-dlp + ffmpeg do the extraction and conversion.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b1220">
<title>نزّل أي فيديو</title>
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<style>
  :root{
    --bg:#0b1220; --bg2:#0f1a2e; --card:#16233b; --card2:#1d2d49;
    --line:#26395c; --txt:#eaf1fb; --dim:#93a6c4;
    --acc:#38bdf8; --acc2:#22d3ee; --ok:#34d399; --bad:#f87171;
  }
  *{box-sizing:border-box; -webkit-tap-highlight-color:transparent}
  html,body{margin:0;padding:0}
  body{
    background:radial-gradient(1200px 600px at 50% -10%, #143055 0%, var(--bg) 55%) fixed;
    color:var(--txt);
    font-family:"Cairo","Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,sans-serif;
    min-height:100vh; padding:14px 14px calc(28px + env(safe-area-inset-bottom));
    line-height:1.6;
  }
  .wrap{max-width:560px;margin:0 auto}
  header{text-align:center;margin:6px 0 16px}
  header h1{margin:0;font-size:22px;letter-spacing:.2px}
  header p{margin:6px 0 0;color:var(--dim);font-size:13px}
  .logo{
    width:54px;height:54px;border-radius:16px;margin:0 auto 10px;
    background:linear-gradient(145deg,#22d3ee,#3b82f6);
    display:grid;place-items:center;box-shadow:0 8px 24px rgba(56,189,248,.25)
  }
  .logo svg{width:28px;height:28px}
  .tabs{display:flex;gap:8px;background:var(--bg2);padding:5px;border-radius:14px;margin-bottom:14px}
  .tab{
    flex:1;border:0;background:transparent;color:var(--dim);font:inherit;font-size:14px;
    padding:10px 6px;border-radius:10px;cursor:pointer
  }
  .tab.on{background:var(--card2);color:var(--txt);font-weight:600;box-shadow:0 2px 8px rgba(0,0,0,.25)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px}
  .field{display:flex;gap:8px;align-items:stretch}
  input[type=text],input[type=url]{
    flex:1;min-width:0;background:var(--bg2);border:1px solid var(--line);color:var(--txt);
    border-radius:12px;padding:13px 12px;font:inherit;font-size:14px;direction:ltr;text-align:left
  }
  input::placeholder{color:#63799c}
  input:focus{outline:none;border-color:var(--acc)}
  .paste{
    border:1px solid var(--line);background:var(--card2);color:var(--txt);border-radius:12px;
    padding:0 12px;font:inherit;font-size:13px;cursor:pointer;white-space:nowrap
  }
  .btn{
    width:100%;margin-top:10px;border:0;border-radius:12px;padding:14px;font:inherit;font-size:15px;
    font-weight:700;color:#04212f;background:linear-gradient(145deg,var(--acc2),var(--acc));
    cursor:pointer;transition:transform .08s
  }
  .btn:active{transform:scale(.985)}
  .btn:disabled{opacity:.55}
  .btn.ghost{background:transparent;color:var(--txt);border:1px solid var(--line)}
  .hint{color:var(--dim);font-size:12px;margin:10px 2px 0;text-align:center}
  .msg{display:none;margin-top:12px;border-radius:12px;padding:11px 12px;font-size:13.5px}
  .msg.err{display:block;background:rgba(248,113,113,.12);border:1px solid rgba(248,113,113,.35);color:#fecaca}
  .msg.info{display:block;background:rgba(56,189,248,.10);border:1px solid rgba(56,189,248,.3);color:#bae6fd}
  .result{margin-top:14px;display:none}
  .result.on{display:block}
  .media{display:flex;gap:12px;align-items:flex-start}
  .thumb{
    width:104px;height:64px;border-radius:10px;object-fit:cover;background:var(--bg2);flex:none
  }
  .meta{min-width:0;flex:1}
  .meta h2{margin:0 0 4px;font-size:14.5px;line-height:1.45;font-weight:600;
    display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
  .chip{font-size:11.5px;color:var(--dim);background:var(--bg2);border:1px solid var(--line);
    border-radius:999px;padding:2px 9px}
  .qlist{margin-top:14px;display:flex;flex-direction:column;gap:8px}
  .q{
    display:flex;align-items:center;gap:10px;background:var(--card2);border:1px solid var(--line);
    border-radius:12px;padding:12px;cursor:pointer;color:var(--txt);font:inherit;text-align:right;width:100%
  }
  .q:active{background:#24405f}
  .q .qname{font-weight:700;font-size:14px}
  .q .qsize{color:var(--dim);font-size:12px;margin-inline-start:6px}
  .q .spacer{flex:1}
  .q .dl{color:var(--acc);font-size:12.5px;font-weight:600}
  .q.audio{background:linear-gradient(145deg,#1b3a52,#17324a);border-color:#2b5673}
  .q.audio .dl{color:var(--acc2)}
  .busy{
    position:fixed;inset:0;background:rgba(6,12,22,.78);display:none;place-items:center;z-index:50;
    backdrop-filter:blur(3px)
  }
  .busy.on{display:grid}
  .busy .box{text-align:center;padding:22px 26px;background:var(--card);border:1px solid var(--line);
    border-radius:18px;max-width:280px}
  .spin{width:34px;height:34px;border-radius:50%;border:3px solid #2b3f61;border-top-color:var(--acc);
    margin:0 auto 12px;animation:sp .9s linear infinite}
  @keyframes sp{to{transform:rotate(360deg)}}
  .busy p{margin:0;font-size:13.5px;color:var(--txt)}
  .busy small{display:block;margin-top:6px;color:var(--dim);font-size:11.5px}
  .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:14px}
  .cell{position:relative;border-radius:10px;overflow:hidden;background:var(--bg2);aspect-ratio:1;
    border:1px solid var(--line);padding:0;cursor:pointer}
  .cell img{width:100%;height:100%;object-fit:cover;display:block}
  .cell .play{position:absolute;inset:0;display:grid;place-items:center;
    background:linear-gradient(180deg,rgba(0,0,0,.05),rgba(0,0,0,.35))}
  .cell .play span{width:28px;height:28px;border-radius:50%;background:rgba(0,0,0,.55);
    display:grid;place-items:center;font-size:12px}
  .cell .saving{position:absolute;inset:0;display:grid;place-items:center;background:rgba(0,0,0,.6);
    font-size:11px;color:#fff}
  footer{text-align:center;color:#4d5f7d;font-size:11px;margin-top:22px}
  .ighead{display:flex;align-items:center;gap:8px;margin-bottom:10px}
  .ighead img{width:42px;height:42px;border-radius:50%;object-fit:cover;border:2px solid var(--line)}
  .ighead b{font-size:14px}
  .note{font-size:12px;color:var(--dim);margin-top:10px;line-height:1.7}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="logo">
      <svg viewBox="0 0 24 24" fill="none" stroke="#04212f" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 3v12"/><path d="M7 11l5 5 5-5"/><path d="M4 20h16"/>
      </svg>
    </div>
    <h1>نزّل أي فيديو</h1>
    <p>حطّ اللينك، اختار الجودة، ونزّله على موبايلك</p>
  </header>

  <div class="tabs">
    <button class="tab on" id="tabVideo" onclick="showTab('video')">فيديو بلينك</button>
    <button class="tab" id="tabInsta" onclick="showTab('insta')">إنستجرام</button>
  </div>

  <!-- ===== video tab ===== -->
  <section id="paneVideo">
    <div class="card">
      <div class="field">
        <input id="url" type="url" inputmode="url" autocomplete="off" spellcheck="false"
               placeholder="https://www.tiktok.com/...">
        <button class="paste" onclick="pasteIt()">الصق</button>
      </div>
      <button class="btn" id="go" onclick="analyse()">حلّل اللينك</button>
      <p class="hint">يشتغل مع تيك توك، فيسبوك، تويتر/X، وأغلب مواقع الفيديو</p>
      <div class="msg" id="msgVideo"></div>
    </div>

    <div class="card result" id="result" style="margin-top:14px">
      <div class="media">
        <img class="thumb" id="thumb" alt="" referrerpolicy="no-referrer">
        <div class="meta">
          <h2 id="title"></h2>
          <div class="chips" id="chips"></div>
        </div>
      </div>
      <div class="qlist" id="qlist"></div>
    </div>
  </section>

  <!-- ===== instagram tab ===== -->
  <section id="paneInsta" style="display:none">
    <div class="card">
      <div class="field">
        <input id="iguser" type="text" inputmode="text" autocomplete="off" spellcheck="false"
               placeholder="اسم الحساب على إنستجرام" style="direction:ltr;text-align:left">
        <button class="paste" onclick="pasteUser()">الصق</button>
      </div>
      <button class="btn" id="iggo" onclick="loadInsta()">افتح الحساب</button>
      <div class="msg" id="msgInsta"></div>
      <div class="note" id="ignote" style="display:none"></div>
    </div>
    <div class="card" id="igresult" style="margin-top:14px;display:none">
      <div class="ighead">
        <img id="igpic" alt="" referrerpolicy="no-referrer">
        <b id="igname"></b>
      </div>
      <div class="grid" id="iggrid"></div>
      <p class="hint">دوس على أي صورة أو فيديو عشان تنزّله بأعلى جودة</p>
    </div>
  </section>

  <footer>التطبيق بيحمّل الفيديوهات اللي إنت مسموحلك تشوفها. احترم حقوق أصحابها.</footer>
</div>

<div class="busy" id="busy">
  <div class="box">
    <div class="spin"></div>
    <p id="busyText">بنجهّز الملف...</p>
    <small id="busySub">ثانية واحدة وخلاص</small>
  </div>
</div>

<script>
const $ = id => document.getElementById(id);
let current = null;
let busyTimer = null;

function showTab(which){
  const v = which === 'video';
  $('tabVideo').classList.toggle('on', v);
  $('tabInsta').classList.toggle('on', !v);
  $('paneVideo').style.display = v ? '' : 'none';
  $('paneInsta').style.display = v ? 'none' : '';
}

function msg(el, text, kind){
  const box = $(el);
  box.className = text ? ('msg ' + (kind || 'err')) : 'msg';
  box.textContent = text || '';
}

async function pasteIt(){
  try{
    const t = await navigator.clipboard.readText();
    if(t){ $('url').value = t.trim(); }
  }catch(e){
    $('url').focus();
    msg('msgVideo', 'مقدرتش أقرا الحافظة. الصق اللينك بإيدك (ضغطة طويلة ← لصق).', 'info');
  }
}

function pasteUser(){
  navigator.clipboard.readText().then(t => {
    if(t) $('iguser').value = t.trim().replace(/^.*instagram\.com\//,'').replace(/\/.*$/,'').replace(/^@/,'');
  }).catch(()=> $('iguser').focus());
}

function busy(on, text, sub){
  $('busy').classList.toggle('on', !!on);
  if(text) $('busyText').textContent = text;
  if(sub) $('busySub').textContent = sub;
  if(on){
    let s = 0;
    clearInterval(busyTimer);
    busyTimer = setInterval(()=>{ s++; $('busySub').textContent = 'ثانية ' + s; }, 1000);
  }else{
    clearInterval(busyTimer);
  }
}

function fmtDur(sec){
  sec = Math.round(sec||0);
  if(!sec) return '';
  const m = Math.floor(sec/60), s = sec%60;
  return m + ':' + String(s).padStart(2,'0');
}

async function analyse(){
  const url = $('url').value.trim();
  msg('msgVideo','');
  $('result').classList.remove('on');
  if(!/^https?:\/\//i.test(url)){
    msg('msgVideo','حطّ لينك الفيديو الأول (لازم يبدأ بـ http)');
    return;
  }
  $('go').disabled = true;
  busy(true, 'بقرا اللينك...', 'ثانية واحدة');
  try{
    const r = await fetch('/api/info', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url})
    });
    const d = await r.json();
    if(!d.ok){ msg('msgVideo', d.error || 'حصلت مشكلة'); return; }
    render(d);
  }catch(e){
    msg('msgVideo','النت فصل أو السيرفر مش رد. جرّب تاني.');
  }finally{
    $('go').disabled = false;
    busy(false);
  }
}

function render(d){
  current = d;
  $('title').textContent = d.title || 'فيديو';
  const chips = [];
  if(d.platform) chips.push(d.platform);
  if(d.duration) chips.push(fmtDur(d.duration));
  if(d.uploader) chips.push(d.uploader);
  $('chips').innerHTML = chips.map(c => '<span class="chip">'+esc(c)+'</span>').join('');
  const t = $('thumb');
  if(d.thumb){ t.src = d.thumb; t.style.display=''; } else { t.style.display='none'; }

  const list = $('qlist');
  list.innerHTML = '';
  (d.formats||[]).forEach(f => {
    const b = document.createElement('button');
    b.className = 'q';
    b.onclick = () => prepare('video', f.height, f.label, f.fid, f.has_audio);
    b.innerHTML = '<span class="qname">'+esc(f.label)+'</span>'+
      (f.dims?'<span class="qsize">'+esc(f.dims)+'</span>':'')+
      (f.size?'<span class="qsize">'+esc(f.size)+'</span>':'')+
      '<span class="spacer"></span><span class="dl">تحميل</span>';
    list.appendChild(b);
  });
  const a = document.createElement('button');
  a.className = 'q audio';
  a.onclick = () => prepare('audio', null, 'MP3');
  a.innerHTML = '<span class="qname">صوت MP3</span>'+
    '<span class="spacer"></span><span class="dl">تحميل</span>';
  list.appendChild(a);

  if(!(d.formats||[]).length && !d.has_audio){
    msg('msgVideo','مفيش جودات ظاهرة للفيديو ده. جرّب لينك تاني.');
  }
  $('result').classList.add('on');
  $('result').scrollIntoView({behavior:'smooth', block:'start'});
}

function esc(s){
  return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}

async function prepare(mode, height, label, fid, hasAudio){
  if(!current) return;
  msg('msgVideo','');
  busy(true, mode === 'audio' ? 'بنحوّل الصوت MP3...' : 'بننزّل جودة ' + label + '...',
       'ممكن ياخد شوية على حسب حجم الفيديو');
  try{
    const r = await fetch('/api/prepare', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url: current.webpage_url, mode, height, fid, has_audio: !!hasAudio, title: current.title})
    });
    const d = await r.json();
    if(!d.ok){
      busy(false);
      msg('msgVideo', d.error || 'مقدرتش أجهّز الملف');
      return;
    }
    $('busyText').textContent = 'جاري التنزيل على موبايلك...';
    $('busySub').textContent = d.size ? ('الحجم ' + d.size) : '';
    const a = document.createElement('a');
    a.href = d.url;
    a.download = d.name || '';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(()=> busy(false), 1200);
  }catch(e){
    busy(false);
    msg('msgVideo','حصلت مشكلة في التحميل. جرّب تاني.');
  }
}

async function loadInsta(){
  const user = $('iguser').value.trim().replace(/^@/,'');
  msg('msgInsta','');
  $('igresult').style.display = 'none';
  if(!user){ msg('msgInsta','اكتب اسم الحساب الأول'); return; }
  $('iggo').disabled = true;
  busy(true, 'بفتح الحساب...', 'ثانية واحدة');
  try{
    const r = await fetch('/api/ig', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({username: user})
    });
    const d = await r.json();
    if(!d.ok){ msg('msgInsta', d.error || 'مقدرتش أفتح الحساب'); return; }
    renderIg(d);
  }catch(e){
    msg('msgInsta','النت فصل أو السيرفر مش رد. جرّب تاني.');
  }finally{
    $('iggo').disabled = false;
    busy(false);
  }
}

function renderIg(d){
  $('igname').textContent = '@' + d.username;
  const pic = $('igpic');
  const first = (d.items||[]).find(i => i.thumb) || (d.items||[])[0];
  if(first && first.thumb){ pic.src = first.thumb; pic.style.display=''; } else { pic.style.display='none'; }
  const g = $('iggrid');
  g.innerHTML = '';
  (d.items||[]).forEach((it, i) => {
    const cell = document.createElement('button');
    cell.className = 'cell';
    cell.innerHTML = (it.thumb ? '<img src="'+esc(it.thumb)+'" referrerpolicy="no-referrer" alt="">' : '') +
      (it.type === 'video' ? '<span class="play"><span>▶</span></span>' : '');
    cell.onclick = () => saveIg(it, cell, i);
    g.appendChild(cell);
  });
  $('igresult').style.display = '';
}

function saveIg(it, cell, i){
  const href = '/api/ig-media?u=' + encodeURIComponent(it.url) + '&n=' + encodeURIComponent(it.name + '-' + (i+1));
  const a = document.createElement('a');
  a.href = href;
  a.download = '';
  document.body.appendChild(a);
  a.click();
  a.remove();
  const tag = document.createElement('div');
  tag.className = 'saving';
  tag.textContent = 'بينزل...';
  cell.appendChild(tag);
  setTimeout(()=> tag.remove(), 4000);
}

$('url').addEventListener('keydown', e => { if(e.key === 'Enter') analyse(); });
$('iguser').addEventListener('keydown', e => { if(e.key === 'Enter') loadInsta(); });
</script>
</body>
</html>
"""

STATIC = os.path.join(HERE, "static")
WORK = os.path.join(tempfile.gettempdir(), "vdl-work")
os.makedirs(WORK, exist_ok=True)

YTDLP_BIN = os.environ.get("YTDLP_BIN") or ""
FFMPEG = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or "ffmpeg"
INFO_TIMEOUT = int(os.environ.get("INFO_TIMEOUT", "100"))
DL_TIMEOUT = int(os.environ.get("DL_TIMEOUT", "900"))
MAX_ITEMS = 24

# token -> {path, name, created}
FILES = {}
FILES_LOCK = threading.Lock()


def ytdlp_cmd():
    if YTDLP_BIN:
        return [YTDLP_BIN]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except Exception:
        return ["yt-dlp"]


def run_ytdlp(args, timeout):
    cmd = ytdlp_cmd() + [
        "--no-warnings",
        "--no-playlist",
        "--no-progress",
        "--socket-timeout", "20",
        "--retries", "3",
        "--ffmpeg-location", os.path.dirname(FFMPEG) or ".",
    ] + args
    env = dict(os.environ)
    env.setdefault("HOME", "/tmp")
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    return p


def human_size(n):
    if not n:
        return None
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%.1f %s" % (n, unit)) if unit != "B" else ("%d B" % n)
        n /= 1024.0
    return None


def platform_of(info):
    ex = (info.get("extractor_key") or info.get("extractor") or "").lower()
    if "youtube" in ex:
        return "يوتيوب"
    if "tiktok" in ex:
        return "تيك توك"
    if "twitter" in ex or ex == "x":
        return "تويتر / X"
    if "facebook" in ex:
        return "فيسبوك"
    if "instagram" in ex:
        return "إنستجرام"
    return (info.get("extractor_key") or "موقع").strip()[:20]


def friendly_error(err):
    e = (err or "").lower()
    if "sign in to confirm" in e or "not a bot" in e:
        return ("يوتيوب رافض التحميل من سيرفر التطبيق دلوقتي "
                "(بيطلب تسجيل دخول عشان يتأكد إنك مش بوت). جرّب لينك تاني، "
                "أو نزّل الفيديو ده من على الموبايل على طول.")
    if "login required" in e or "rate-limit" in e or "429" in e:
        return "الموقع ده بيطلب تسجيل دخول أو بيحدّ الطلبات دلوقتي. جرّب تاني بعد شوية."
    if "unsupported url" in e:
        return "اللينك ده مش لينك فيديو أعرفه. جرّب لينك الفيديو نفسه."
    if "private" in e:
        return "الفيديو ده خاص (Private) ومش متاح للتحميل."
    if "not available" in e or "unavailable" in e or "removed" in e:
        return "الفيديو ده مش متاح أو اتحذف."
    if "timed out" in e or "timeout" in e:
        return "الموقع خد وقت طويل في الرد. جرّب تاني."
    return "مقدرتش أتعامل مع اللينك ده. اتأكد إنه لينك فيديو شغال وجرّب تاني."


def build_formats(info):
    """Collapse yt-dlp formats into the qualities a person actually picks.

    Portrait clips (TikTok, Reels) report height=1280 for a 720x1280 video, so the
    quality label uses the short side, which is the number people recognise. Some
    sites (Facebook) report a bare "hd"/"sd" with no resolution at all.
    """
    fmts = info.get("formats") or []
    by_q = {}
    audio_best = 0
    for f in fmts:
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        has_video = vcodec not in (None, "none") or (vcodec is None and acodec is None)
        sz = f.get("filesize") or f.get("filesize_approx") or 0
        if not has_video:
            if sz > audio_best:
                audio_best = sz
            continue
        fid = (f.get("format_id") or "").strip()
        if not fid or "download" in fid.lower():
            # watermarked "download" variant: never offer it
            continue
        if f.get("ext") not in ("mp4", "webm", "m4v", None):
            continue
        h, w = f.get("height"), f.get("width")
        has_audio = acodec not in (None, "none")
        if h:
            q = min(w, h) if w else h
            label, key = "%dp" % q, q
        else:
            q, label, key = 0, fid.upper(), "id:" + fid
        score = (1 if has_audio else 0, f.get("tbr") or 0, sz)
        cur = by_q.get(key)
        if cur is None or score > cur[0]:
            by_q[key] = (score, f, sz, has_audio, w, h, label)

    def order(k):
        v = by_q[k]
        return (v[5] or 0, v[2] or 0)

    out = []
    for k in sorted(by_q, key=order, reverse=True):
        score, f, sz, has_audio, w, h, label = by_q[k]
        total = sz + (0 if has_audio else audio_best)
        out.append({
            "height": h or 0,
            "fid": f.get("format_id"),
            "has_audio": has_audio,
            "label": label,
            "dims": ("%dx%d" % (w, h)) if (w and h) else None,
            "size": human_size(total) if total else None,
            "ext": "mp4",
            "fps": f.get("fps"),
        })
    has_any_audio = bool(audio_best) or any(
        (f.get("acodec") not in (None, "none")) for f in fmts)
    return out, has_any_audio


class Handler(BaseHTTPRequestHandler):
    server_version = "vdl/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # ---------- helpers ----------
    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > 65536:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def serve_file(self, path, name, ctype):
        size = os.path.getsize(path)
        ascii_name = re.sub(r"[^A-Za-z0-9._-]", "_", name) or "video"
        quoted = urllib.parse.quote(name)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header(
            "Content-Disposition",
            "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (ascii_name, quoted),
        )
        self.end_headers()
        with open(path, "rb") as fh:
            shutil.copyfileobj(fh, self.wfile, 256 * 1024)

    # ---------- routes ----------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        if path in ("/", "/index.html"):
            return self.static("index.html")
        if path == "/health":
            return self.send_json({"ok": True})
        if path == "/api/dl":
            token = (qs.get("t") or [""])[0]
            with FILES_LOCK:
                item = FILES.get(token)
            if not item:
                return self.send_json({"ok": False, "error": "الملف مش موجود أو انتهت صلاحيته. جرّب تحمّل تاني."}, 404)
            try:
                return self.serve_file(item["path"], item["name"], item["type"])
            finally:
                def clean():
                    time.sleep(30)
                    with FILES_LOCK:
                        FILES.pop(token, None)
                    shutil.rmtree(os.path.dirname(item["path"]), ignore_errors=True)
                threading.Thread(target=clean, daemon=True).start()
        if path == "/api/ig-media":
            return self.ig_media((qs.get("u") or [""])[0], (qs.get("n") or ["media"])[0])
        return self.static(path.lstrip("/"))

    def static(self, rel):
        if rel in ("index.html", "/", ""):
            body = INDEX_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(body)
            return
        rel = os.path.normpath(rel)
        if rel.startswith("..") or os.path.isabs(rel):
            return self.send_json({"ok": False, "error": "bad path"}, 400)
        full = os.path.join(STATIC, rel)
        if not os.path.isfile(full):
            return self.send_json({"ok": False, "error": "not found"}, 404)
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".png": "image/png",
            ".svg": "image/svg+xml",
            ".webmanifest": "application/manifest+json",
            ".json": "application/json; charset=utf-8",
        }.get(os.path.splitext(full)[1], "application/octet-stream")
        with open(full, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/info":
            return self.api_info()
        if parsed.path == "/api/prepare":
            return self.api_prepare()
        if parsed.path == "/api/ig":
            return self.api_ig()
        return self.send_json({"ok": False, "error": "not found"}, 404)

    def api_info(self):
        data = self.read_json()
        url = (data.get("url") or "").strip()
        if not re.match(r"^https?://", url, re.I):
            return self.send_json({"ok": False, "error": "حطّ لينك الفيديو الأول (لازم يبدأ بـ http)"})
        try:
            p = run_ytdlp(["-J", "--flat-playlist" if False else "--no-playlist", url], INFO_TIMEOUT)
        except subprocess.TimeoutExpired:
            return self.send_json({"ok": False, "error": "الموقع خد وقت طويل في الرد. جرّب تاني."})
        if p.returncode != 0 or not p.stdout.strip():
            return self.send_json({"ok": False, "error": friendly_error(p.stderr[-2000:] if p.stderr else "")})
        try:
            info = json.loads(p.stdout)
        except Exception:
            return self.send_json({"ok": False, "error": "مقدرتش أقرا بيانات الفيديو ده."})
        if info.get("_type") == "playlist":
            entries = [e for e in (info.get("entries") or []) if e]
            if not entries:
                return self.send_json({"ok": False, "error": "مفيش فيديوهات في اللينك ده."})
            return self.send_json({"ok": False, "error": "اللينك ده فيه أكتر من فيديو. ابعت لينك فيديو واحد."})
        formats, has_audio = build_formats(info)
        return self.send_json({
            "ok": True,
            "title": info.get("title") or "فيديو",
            "platform": platform_of(info),
            "uploader": info.get("uploader") or info.get("channel") or "",
            "duration": info.get("duration") or 0,
            "thumb": info.get("thumbnail") or "",
            "webpage_url": info.get("webpage_url") or url,
            "formats": formats,
            "has_audio": has_audio,
        })

    def api_prepare(self):
        data = self.read_json()
        url = (data.get("url") or "").strip()
        mode = data.get("mode") or "video"
        height = data.get("height")
        if not re.match(r"^https?://", url, re.I):
            return self.send_json({"ok": False, "error": "اللينك مش صح."})
        token = uuid.uuid4().hex
        outdir = os.path.join(WORK, token)
        os.makedirs(outdir, exist_ok=True)
        if mode == "audio":
            args = ["-x", "--audio-format", "mp3", "--audio-quality", "0",
                    "-o", os.path.join(outdir, "audio.%(ext)s"), url]
        else:
            try:
                h = int(height)
            except Exception:
                h = 1080
            fid = (data.get("fid") or "").strip()
            if fid and re.match(r"^[A-Za-z0-9_.:-]{1,80}$", fid):
                sel = fid if data.get("has_audio") else "%s+bestaudio/%s/best" % (fid, fid)
            else:
                sel = "bv*+ba/b"
            args = ["-f", sel, "-S", "res:%d" % h,
                    "--merge-output-format", "mp4",
                    "-o", os.path.join(outdir, "video.%(ext)s"), url]
        try:
            p = run_ytdlp(args, DL_TIMEOUT)
        except subprocess.TimeoutExpired:
            shutil.rmtree(outdir, ignore_errors=True)
            return self.send_json({"ok": False, "error": "التحميل خد وقت أطول من اللازم. جرّب جودة أقل."})
        files = [f for f in os.listdir(outdir) if not f.endswith(".part")] if os.path.isdir(outdir) else []
        if p.returncode != 0 or not files:
            shutil.rmtree(outdir, ignore_errors=True)
            return self.send_json({"ok": False, "error": friendly_error(p.stderr[-2000:] if p.stderr else "")})
        files.sort(key=lambda f: os.path.getsize(os.path.join(outdir, f)), reverse=True)
        path = os.path.join(outdir, files[0])
        ext = os.path.splitext(path)[1].lower()
        ctype = {"mp3": "audio/mpeg", "m4a": "audio/mp4", "mp4": "video/mp4",
                 "webm": "video/webm", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "png": "image/png"}.get(ext.lstrip("."), "application/octet-stream")
        title = re.sub(r"[\\/:*?\"<>|]+", " ", (data.get("title") or "video")).strip()[:60] or "video"
        name = "%s%s" % (title, ext)
        with FILES_LOCK:
            FILES[token] = {"path": path, "name": name, "type": ctype, "created": time.time()}
        return self.send_json({
            "ok": True,
            "token": token,
            "name": name,
            "size": human_size(os.path.getsize(path)),
            "url": "/api/dl?t=" + token,
        })

    # ---------- instagram ----------
    def api_ig(self):
        data = self.read_json()
        user = (data.get("username") or "").strip().lstrip("@")
        user = re.sub(r"[^A-Za-z0-9._]", "", user)
        if not user:
            return self.send_json({"ok": False, "error": "اكتب يوزر إنستجرام الأول."})
        items, err = ig_profile(user)
        if not items:
            return self.send_json({"ok": False, "error": err or "مقدرتش أجيب صور الحساب ده."})
        return self.send_json({"ok": True, "username": user, "items": items})

    def ig_media(self, u, name):
        if not ig_allowed(u):
            return self.send_json({"ok": False, "error": "bad url"}, 400)
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA, "Referer": "https://www.instagram.com/"})
            with urllib.request.urlopen(req, timeout=60) as r:
                ctype = r.headers.get("Content-Type", "application/octet-stream")
                data = r.read()
        except Exception:
            return self.send_json({"ok": False, "error": "مقدرتش أنزّل الملف ده من إنستجرام."}, 502)
        ext = ".mp4" if "video" in ctype else ".jpg"
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:40] or "media"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition",
                         "attachment; filename=\"%s%s\"; filename*=UTF-8''%s%s" %
                         (safe, ext, urllib.parse.quote(safe), ext))
        self.end_headers()
        self.wfile.write(data)


UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def ig_allowed(u):
    try:
        host = urllib.parse.urlparse(u).hostname or ""
    except Exception:
        return False
    return host.endswith("cdninstagram.com") or host.endswith("fbcdn.net")


def ig_profile(user):
    """Instagram profile media. Public web endpoints, no login."""
    url = "https://www.instagram.com/%s/" % user
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        })
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception as e:
        code = getattr(e, "code", None)
        if code == 404:
            return [], "مفيش حساب بالاسم ده على إنستجرام."
        if code == 429:
            return [], "إنستجرام رافض الطلبات من السيرفر دلوقتي (Too Many Requests). جرّب بعد شوية."
        return [], "مقدرتش أوصل لصفحة الحساب على إنستجرام."
    if "loginForm" in html and "profilePage_" not in html:
        return [], "إنستجرام بيطلب تسجيل دخول عشان يعرض الحساب ده."
    items = parse_ig_html(html)
    if not items:
        return [], ("إنستجرام مش راضي يعرض منشورات الحساب من غير تسجيل دخول دلوقتي.")
    return items[:MAX_ITEMS], None


def parse_ig_html(html):
    items = []
    seen = set()
    # images / videos embedded in the profile page json
    for m in re.finditer(r'"display_url":"(https:[^"]+)"', html):
        u = m.group(1).encode().decode("unicode_escape")
        u = u.replace("\\u0026", "&").replace("\\/", "/")
        if u in seen:
            continue
        seen.add(u)
        items.append({"type": "image", "thumb": u, "url": u, "name": "photo"})
    for m in re.finditer(r'"video_url":"(https:[^"]+)"', html):
        u = m.group(1).encode().decode("unicode_escape").replace("\\u0026", "&").replace("\\/", "/")
        if u in seen:
            continue
        seen.add(u)
        items.append({"type": "video", "thumb": "", "url": u, "name": "video"})
    return items


def main():
    port = int(os.environ.get("PORT", "7860"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    sys.stderr.write("listening on %d\n" % port)
    srv.serve_forever()


if __name__ == "__main__":
    main()
