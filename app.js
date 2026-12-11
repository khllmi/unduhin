/* Unduhin — tampilan; semua unduhan dikerjakan oleh helper lokal. Teks ada di i18n.js */
'use strict';

const LOCAL = ['127.0.0.1', 'localhost'].includes(location.hostname) && location.port === '8899';
const HELPER = LOCAL ? '' : 'http://127.0.0.1:8899';
const $ = (id) => document.getElementById(id);
const PLAT = {
  youtube: ['YouTube', /(^|\.)(youtube\.com|youtu\.be|youtube-nocookie\.com)$/],
  tiktok: ['TikTok', /(^|\.)tiktok\.com$/],
  instagram: ['Instagram', /(^|\.)instagram\.com$/],
  vk: ['VK', /(^|\.)(vk\.com|vk\.ru|vkvideo\.ru)$/],
  facebook: ['Facebook', /(^|\.)(facebook\.com|fb\.watch|fb\.com)$/]
};
let helper = null;   // info dari /api/ping
let current = null;  // info video
let lastMsg = null;  // [fungsi teks, jenis] agar bisa diterjemahkan ulang
let lastProg = null; // [persen, fungsi teks]

/* ---------- bahasa ---------- */
function applyLang(l) {
  LANG = STR[l] ? l : 'id';
  try { localStorage.setItem('unduhin.lang', LANG); } catch (e) { /* abaikan */ }
  document.documentElement.lang = LANG;
  document.title = T('docTitle');
  document.querySelectorAll('[data-i18n]').forEach((el) => { el.innerHTML = T(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-title]').forEach((el) => { el.title = T(el.dataset.i18nTitle); });
  document.querySelectorAll('[data-i18n-aria]').forEach((el) => { el.setAttribute('aria-label', T(el.dataset.i18nAria)); });
  document.querySelectorAll('.lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === LANG)));
  renderStatus();
  if (current) renderChoices(current);
  if (lastMsg) msg(lastMsg[0], lastMsg[1]);
  if (lastProg) setProg(lastProg[0], lastProg[1]);
}
document.querySelectorAll('.lang button').forEach((b) => b.addEventListener('click', () => applyLang(b.dataset.lang)));

class HelperError extends Error {
  constructor(code, detail) { super(detail || code); this.code = code; this.detail = detail; }
}
function errText(e) {
  if (e instanceof HelperError) {
    const base = T('err')[e.code];
    if (!base) return e.detail || e.code;
    const showDetail = ['update', 'generic', 'private'].includes(e.code) && e.detail && e.detail !== e.code;
    return showDetail ? `${base} (${T('detail')}: ${e.detail.slice(0, 200)})` : base;
  }
  if (e && e.httpStatus) return T('httpErr')(e.httpStatus);
  if (e && (e.message === 'Failed to fetch' || e.name === 'TypeError')) return T('unreachable');
  return (e && e.message) || String(e);
}

function detect(u) {
  try {
    const h = new URL(u).hostname.toLowerCase();
    for (const [k, [, re]] of Object.entries(PLAT)) if (re.test(h)) return k;
  } catch (e) { /* bukan URL */ }
  return null;
}
// t: fungsi yang menghasilkan teks (supaya ikut berganti bahasa) atau string kosong
function msg(t, kind) {
  const m = $('msg');
  const text = typeof t === 'function' ? t() : t;
  lastMsg = text ? [t, kind] : null;
  m.hidden = !text; m.textContent = text || ''; m.className = 'msg ' + (kind || '');
}
function dur(s) {
  if (!s) return '';
  s = Math.round(s);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0');
}
async function api(path, opt) {
  const r = await fetch(HELPER + path, opt);
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (d.code) throw new HelperError(d.code, d.error);
    const e = new Error('HTTP ' + r.status); e.httpStatus = r.status; throw e;
  }
  return d;
}

/* ---------- status helper ---------- */
let helperState = 'checking';
function renderStatus() {
  const st = $('status');
  st.className = 'status ' + (helperState === 'on' ? 'on' : 'off');
  st.querySelector('span').textContent = T(helperState === 'on' ? 'online' : helperState === 'off' ? 'offline' : 'checking');
  st.title = helper ? T('helperInfo')(helper.yt_dlp, helper.ffmpeg) : T('statusTitle');
}
async function checkHelper() {
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 2500);
    helper = await api('/api/ping', { signal: ctl.signal });
    clearTimeout(t);
    helperState = 'on';
    $('setup').hidden = true;
  } catch (e) {
    helper = null;
    helperState = 'off';
    $('setup').hidden = false;
  }
  renderStatus();
  return !!helper;
}

/* ---------- alur ---------- */
$('url').addEventListener('input', () => {
  const p = detect($('url').value.trim());
  document.querySelectorAll('.chips span').forEach((s) => s.classList.toggle('on', s.dataset.p === p));
});
$('paste').addEventListener('click', async () => {
  try { $('url').value = (await navigator.clipboard.readText()).trim(); $('url').dispatchEvent(new Event('input')); }
  catch (e) { $('url').focus(); msg(() => T('noClipboard'), 'warn'); }
});
$('recheck').addEventListener('click', checkHelper);

$('form').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const u = $('url').value.trim();
  if (!detect(u)) return msg(() => T('err').bad_link, 'err');
  if (!helper && !(await checkHelper())) return msg(() => T('runHelper'), 'err');
  $('result').hidden = true;
  $('go').disabled = true;
  msg(() => T('fetching'));
  try {
    current = await api('/api/info?url=' + encodeURIComponent(u));
    current.url = u;
    showInfo(current);
    msg('');
  } catch (e) {
    msg(() => errText(e), 'err');
  } finally { $('go').disabled = false; }
});

function showInfo(v) {
  $('thumb').src = v.thumbnail || 'favicon.svg';
  $('plat').textContent = (PLAT[v.platform] || ['Video'])[0];
  $('title').textContent = v.title;
  $('sub').textContent = [v.uploader, dur(v.duration)].filter(Boolean).join(' · ');
  renderChoices(v);
  $('ffnote').hidden = !!v.ffmpeg;
  $('prog').hidden = true; $('done').hidden = true; $('dl').disabled = false;
  $('result').hidden = false;
}

function choiceLabel(c) {
  if (c.id === 'best') return T('optBest');
  if (c.id === 'mp3') return T('optMp3');
  if (c.id === 'audio') return T('optAudio');
  const m = /^v(\d+)$/.exec(c.id);
  return m ? T('optVideo')(m[1]) : c.label;
}
function renderChoices(v) {
  const sel = $('choice');
  const keep = sel.value;
  sel.innerHTML = '';
  v.choices.forEach((c) => sel.add(new Option(choiceLabel(c), c.id)));
  if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
}

$('dl').addEventListener('click', async () => {
  if (!current) return;
  $('dl').disabled = true; $('done').hidden = true; $('prog').hidden = false;
  setProg(0, () => T('starting'));
  try {
    const { id } = await api('/api/download', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: current.url, choice: $('choice').value })
    });
    for (;;) {
      await new Promise((r) => setTimeout(r, 700));
      const j = await api('/api/progress?id=' + id);
      if (j.state === 'downloading') setProg(j.percent, () => `${T('downloading')} ${j.percent != null ? j.percent + '%' : ''}${j.speed ? ' · ' + j.speed : ''}${j.eta != null ? ' · ' + T('left') + ' ' + dur(j.eta) : ''}`);
      else if (j.state === 'processing') setProg(100, () => T('processing'));
      else if (j.state === 'error') throw new HelperError(j.code || 'generic', j.error);
      else if (j.state === 'done') {
        $('prog').hidden = true; lastProg = null;
        $('fname').textContent = j.filename; $('fsize').textContent = j.size ? '(' + j.size + ')' : '';
        $('folder').textContent = helper ? helper.folder : 'Downloads/Unduhin';
        $('save').href = HELPER + '/api/file?id=' + id;
        $('done').hidden = false;
        break;
      }
    }
  } catch (e) {
    $('prog').hidden = true; lastProg = null;
    msg(() => T('dlFailed') + errText(e), 'err');
  } finally { $('dl').disabled = false; }
});
function setProg(p, t) {
  lastProg = [p, t];
  $('pfill').style.width = (p || 0) + '%';
  $('ptext').textContent = typeof t === 'function' ? t() : t;
}

/* tautan cadangan: ZIP seluruh repo langsung dari GitHub (hanya saat di *.github.io) */
(function () {
  const h = location.hostname;
  if (!h.endsWith('.github.io')) return;
  const owner = h.split('.')[0];
  const seg = location.pathname.split('/').filter(Boolean)[0];
  const repo = seg && !seg.includes('.') ? seg : h;
  const a = $('ghZip');
  a.href = `https://github.com/${owner}/${repo}/archive/refs/heads/main.zip`;
  a.hidden = false;
})();

applyLang(LANG);
checkHelper();
setInterval(() => { if (!helper) checkHelper(); }, 5000);
