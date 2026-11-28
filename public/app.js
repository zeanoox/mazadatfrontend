// Mazadat — Arabic mystery-lot auction game (web client)
'use strict';
const API = window.MAZADAT_API || (/mazads\.online$/.test(location.hostname) ? 'https://api.mazads.online'
  : /onrender\.com$/.test(location.hostname) ? 'https://mazadat-api.onrender.com' : (localStorage.getItem('api') || 'http://localhost:8787'));
const WSB = API.replace(/^http/, 'ws');
const $ = (s, r = document) => r.querySelector(s);
const app = $('#app');
const S = { access: localStorage.getItem('access'), refresh: localStorage.getItem('refresh'), me: null, meta: null, map: null, skew: 0, ws: null };
const fmt = (n) => Number(n || 0).toLocaleString('ar-EG');
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const rarAr = (r) => S.meta?.rarities[r]?.ar || r;
const catAr = (c) => S.meta?.categories[c]?.ar || c;
const lotOf = (t) => S.meta?.lots[t] || { ar: 'مزاد', icon: '📦' };
const stageOf = (k) => S.meta?.stages.find((s) => s.key === k);
const now = () => Date.now() + S.skew;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------- sound (synthesized, no assets)
let AC;
function tone(freqs, dur = 0.12, type = 'sine', vol = 0.08) {
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    freqs.forEach((f, i) => {
      const o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime + i * dur;
      o.type = type; o.frequency.value = f; g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur * 1.6);
      o.connect(g).connect(AC.destination); o.start(t); o.stop(t + dur * 1.7);
    });
  } catch {}
}
const SFX = { bid: () => tone([660, 880]), rival: () => tone([520], 0.06, 'square', 0.03), outbid: () => tone([440, 330], 0.15, 'square', 0.05), win: () => tone([523, 659, 784, 1047], 0.14, 'triangle'),
  lose: () => tone([392, 330, 262], 0.18), reward: () => tone([784, 988, 1175], 0.1, 'triangle'), flip: () => tone([900, 1200], 0.05, 'triangle', 0.05), gavel: () => tone([180, 120], 0.08, 'square', 0.12), coin: () => tone([1318, 1568], 0.06, 'triangle', 0.06) };

// ---------- ui helpers
function toast(msg, cls = '') { const t = document.createElement('div'); t.className = 'toast ' + cls; t.textContent = msg; $('#toasts').append(t); setTimeout(() => t.remove(), 3200); }
function modal(html, ribbon) { const m = $('#modal'); m.innerHTML = `<div class="mbox">${ribbon ? `<div class="ribbon">${ribbon}</div>` : ''}${html}</div>`; m.hidden = false; m.onclick = (e) => { if (e.target === m || e.target.closest('[data-close]')) closeModal(); }; }
function closeModal() { $('#modal').hidden = true; $('#modal').innerHTML = ''; }
function confetti() { for (let i = 0; i < 40; i++) { const c = document.createElement('div'); c.className = 'confetti'; c.textContent = ['🪙', '✨', '🎉', '💎', '⭐'][i % 5]; c.style.left = Math.random() * 100 + 'vw'; c.style.animationDuration = 2 + Math.random() * 2 + 's'; c.style.animationDelay = Math.random() * 0.6 + 's'; document.body.append(c); setTimeout(() => c.remove(), 5000); } }
const toAr = (s) => String(s).replace(/\d/g, (d) => '٠١٢٣٤٥٦٧٨٩'[d]);
function cdText(ms) { if (ms <= 0) return '٠٠:٠٠'; const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; const p = (n) => String(n).padStart(2, '0'); return toAr((h ? p(h) + ':' : '') + p(m) + ':' + p(x)); }
const dateAr = (t) => new Date(t).toLocaleString('ar-EG', { dateStyle: 'medium', timeStyle: 'short' });
const starStr = (n) => '⭐'.repeat(n) + '☆'.repeat(3 - n);
setInterval(() => {
  document.querySelectorAll('[data-end]').forEach((el) => {
    const start = +el.dataset.start || 0, end = +el.dataset.end, t = now();
    if (start > t) { el.textContent = '⏳ ' + cdText(start - t); el.classList.remove('hot'); return; }
    const left = end - t; el.textContent = '⏱️ ' + cdText(left); el.classList.toggle('hot', left > 0 && left < 15000);
  });
  S.roomTick?.();
}, 250);

// ---------- api
async function call(path, opts = {}, retry = true) {
  const headers = { 'content-type': 'application/json' };
  if (S.access) headers.authorization = 'Bearer ' + S.access;
  let r;
  for (let i = 0; ; i++) { // the server may be waking up from sleep: retry network failures for ~1 minute
    try { r = await fetch(API + path, { method: opts.method || (opts.body ? 'POST' : 'GET'), headers, body: opts.body ? JSON.stringify(opts.body) : undefined }); if (r.status !== 502 && r.status !== 503) break; } catch (e) { if (i >= 12) throw new Error('تعذر الاتصال بالخادم، حاول مجدداً'); }
    if (i >= 12) break;
    const sp = $('.splash p'); if (sp) sp.textContent = 'جاري تشغيل الخادم… قد يستغرق ذلك دقيقة';
    await sleep(5000);
  }
  if (r.status === 401 && retry && S.refresh && !path.startsWith('/api/auth')) { if (await refresh()) return call(path, opts, false); }
  const data = await r.json().catch(() => ({ error: 'تعذر الاتصال بالخادم' }));
  if (!r.ok) throw new Error(data.error || 'خطأ');
  return data;
}
async function refresh() {
  try { const t = await call('/api/auth/refresh', { body: { refresh: S.refresh } }, false); saveTokens(t); return true; } catch { logout(true); return false; }
}
function saveTokens(t) { S.access = t.access; S.refresh = t.refresh; localStorage.setItem('access', t.access); localStorage.setItem('refresh', t.refresh); }
function logout(silent) { if (!silent && S.refresh) call('/api/auth/logout', { body: { refresh: S.refresh } }).catch(() => {}); S.access = S.refresh = S.me = S.map = null; localStorage.removeItem('access'); localStorage.removeItem('refresh'); location.hash = '#/login'; }
async function loadMe() { S.me = await call('/api/me'); paintHeader(); return S.me; }
async function loadMap() { S.map = await call('/api/map'); return S.map; }
const unlocked = (key) => !S.map || S.map.find((s) => s.key === key)?.unlocked;
function paintHeader() {
  const u = S.me; if (!u) return;
  $('#h-coins').textContent = fmt(u.available); $('#h-level').textContent = fmt(u.level); $('#h-avatar').textContent = u.avatar;
}

// ---------- the lot scene (drawn with CSS: suitcase, garage, container, warehouse, villa)
function itemsHtml(items) {
  return items.map((i) => (i.visible === false || i.hidden ? '<span class="box"><span>؟</span></span>' : `<span class="it r-${i.rarity}">${i.icon}<i class="gl"></i></span>`)).join('');
}
function bidderHtml(b, { top, up, me, bubble }) {
  return `<div class="bd ${top ? 'top' : ''} ${up ? 'up' : ''} ${me ? 'me' : ''}">${bubble ? `<span class="bubble">🪙 ${fmt(bubble)}</span>` : ''}
    <span class="paddle"><span>${toAr(String(b.paddle || 0).padStart(3, '0'))}</span></span><span class="face">${esc(b.avatar || '🙂')}</span><span class="nm">${me ? 'أنت' : esc(b.name)}</span></div>`;
}
function scene(type, items, o = {}) {
  return `<div class="scene s-${type} ${o.big ? 'big' : ''}"><div class="room"></div>
    ${o.price != null ? `<div class="tag ${o.bump ? 'bump' : ''}">🪙 ${fmt(o.price)}</div>` : ''}
    <div class="items">${itemsHtml(items)}</div>${o.extra || ''}</div>`;
}

// ---------- components
function lotCard(a) {
  const L = lotOf(a.lot_type), st = stageOf(a.location), live = a.status === 'open' && a.starts_at <= now();
  const locked = a.status === 'open' && !unlocked(a.location);
  const hidden = (a.preview || []).filter((p) => p.hidden).length;
  return `<a class="card lot" href="#/room/${a.id}">
    ${scene(a.lot_type, a.preview || [], { price: a.current_bid || a.start_price, extra: `
      <span class="corner s">${a.status === 'ended' ? `<span class="pillt">${a.winner_name ? '🏆 ' + esc(a.winner_name) : 'لم تُبع'}</span>` : `<span class="pillt cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></span>`}</span>
      ${a.featured ? '<span class="feat">⭐ مميز</span>' : ''}
      ${locked ? `<div class="lock">🔒<br>افتح ${esc(st?.ar)} أولاً</div>` : ''}` })}
    <div class="body"><div class="row"><span class="nm">${L.icon} ${L.ar}</span>${st ? `<span class="chip">${st.icon} ${st.ar}</span>` : ''}</div>
      <div class="row"><span class="mut">القيمة المقدّرة</span><b>🪙 ${fmt(a.est_min)} – ${fmt(a.est_max)}</b></div>
      <div class="row small"><span>📦 ${fmt((a.preview || []).length)} قطع${hidden ? ` (${fmt(hidden)} مخفية)` : ''}</span><span>${live ? '<b class="neg">● مباشر</b>' : a.status === 'ended' ? (a.total_value ? `قيمتها 🪙 ${fmt(a.total_value)}` : '') : '⏳ قادم'}</span></div>
    </div></a>`;
}
function itemCard(i, { locked, sell } = {}) {
  return `<div class="card icard r-${i.rarity} ${locked ? 'locked' : ''}" style="box-shadow:0 6px 0 var(--ink),inset 0 0 0 4px var(--r)">
    <div class="e">${i.icon}</div><div class="n">${esc(i.name)}</div>
    <div style="margin:4px 0"><span class="chip rar">${rarAr(i.rarity)}</span> ${i.condition && !locked ? `<span class="chip">${S.meta.conditions[i.condition]?.ar || ''}</span>` : ''}</div>
    ${locked ? '' : `<div class="price disp" style="font-size:20px">🪙 ${fmt(i.value)}</div>`}
    ${sell ? `<button class="btn ok sm full" data-sell="${i.id}" style="margin-top:6px">بيع 🪙 ${fmt(i.value)}</button>` : ''}
    ${i.sold_price ? `<div class="small mut">بِيعت بـ ${fmt(i.sold_price)}</div>` : ''}</div>`;
}

// ---------- views
const V = {};

V.login = () => {
  let mode = 'login';
  const draw = () => {
    app.innerHTML = `<div class="auth"><div class="hero">🔨</div><h1 class="title" style="text-align:center;font-size:52px">مزادات</h1>
    <p style="text-align:center;color:#fff;font-weight:800;text-shadow:0 2px 0 var(--ink)">زايد على حقائب وكراجات وحاويات مجهولة… اكتشف الكنوز بداخلها، بِعها واصنع ثروتك! 🧳🚢🏰</p>
    <form id="f" class="panel" style="margin-top:16px"><div class="tabs"><button type="button" data-m="login" class="${mode === 'login' ? 'on' : ''}">تسجيل الدخول</button><button type="button" data-m="register" class="${mode === 'register' ? 'on' : ''}">حساب جديد</button></div>
    ${mode === 'register' ? `<label>اسم المستخدم</label><input class="inp" name="username" required minlength="3" maxlength="20" autocomplete="username">
      <label>البريد الإلكتروني</label><input class="inp" name="email" type="email" required autocomplete="email">`
      : `<label>اسم المستخدم أو البريد</label><input class="inp" name="login" required autocomplete="username">`}
    <label>كلمة المرور</label><input class="inp" name="password" type="password" required minlength="8" autocomplete="${mode === 'login' ? 'current-password' : 'new-password'}">
    <div class="err" id="err"></div><button class="btn pri full xl" id="sb">${mode === 'login' ? 'ادخل اللعبة' : 'ابدأ واحصل على ٥٬٠٠٠ 🪙'}</button>
    <p class="mut small" style="margin-top:12px;text-align:center">العملات والعناصر افتراضية بالكامل ولا يمكن استبدالها بأموال حقيقية.</p></form></div>`;
    app.querySelectorAll('[data-m]').forEach((b) => (b.onclick = () => { mode = b.dataset.m; draw(); }));
    $('#f').onsubmit = async (e) => {
      e.preventDefault(); const fd = Object.fromEntries(new FormData(e.target)); $('#sb').disabled = true; $('#err').textContent = '';
      try {
        const r = await call('/api/auth/' + mode, { body: fd }); saveTokens(r); S.me = r.user; paintHeader(); location.hash = '#/map';
        if (mode === 'register') { toast('مرحباً بك! حصلت على هدية التسجيل 🎁', 'gold'); SFX.reward(); setTimeout(tutorial, 900); }
        else if (S.me.daily_available) setTimeout(dailyModal, 900);
      } catch (er) { $('#err').textContent = er.message; $('#sb').disabled = false; }
    };
  };
  draw();
};

function tutorial() {
  modal(`<div class="em">🧳📦🔨</div><h2 style="justify-content:center">كيف تلعب؟</h2>
    <div class="list" style="text-align:start">
      <div class="li">🗺️<div class="grow"><b>اختر مدينة من الخريطة</b><div class="small mut">ابدأ من الرياض وافتح مدناً جديدة بالفوز في المزادات</div></div></div>
      <div class="li">👀<div class="grow"><b>افحص المزاد</b><div class="small mut">بعض القطع ظاهرة والباقي داخل صناديق 📦 — والقيمة المقدّرة تساعدك</div></div></div>
      <div class="li">🙋<div class="grow"><b>ارفع لوحتك وزايد</b><div class="small mut">نافس المزايدين قبل «مرة ثالثة… بيعت!»</div></div></div>
      <div class="li">💰<div class="grow"><b>افتح الغنيمة وبِعها</b><div class="small mut">إذا كانت القيمة أعلى مما دفعت فقد ربحت!</div></div></div>
    </div><button class="btn pri full xl" style="margin-top:14px" data-close id="tgo">هيا نبدأ!</button>`, 'أهلاً بالمزايد الجديد');
  $('#tgo').addEventListener('click', () => { if (S.me?.daily_available) setTimeout(dailyModal, 400); });
}

// World map: cities are stages connected by a winding road.
V.map = async () => {
  app.innerHTML = '<div class="splash">🗺️<p>جاري تحميل الخريطة…</p></div>';
  const [map, d] = await Promise.all([loadMap(), call('/api/auctions')]);
  S.skew = d.now - Date.now();
  const cur = [...map].reverse().find((s) => s.unlocked) || map[0];
  const road = map.map((s) => `${s.x},${s.y}`).join(' ');
  const doneRoad = map.filter((s) => s.unlocked).map((s) => `${s.x},${s.y}`).join(' ');
  const totalStars = map.reduce((t, s) => t + s.stars, 0);
  app.innerHTML = `<div class="row" style="margin-bottom:10px"><h1 class="title" style="margin:0">🗺️ خريطة المزادات</h1><span class="pillt" style="font-size:18px">⭐ ${fmt(totalStars)} / ${fmt(map.length * 3)}</span></div>
    <div class="map">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0,4 C8,6 20,12 30,22 C34,34 31,52 26,70 C22,84 16,94 12,100 L0,100 Z" fill="#f4d58d" stroke="#2b1a0e" stroke-width="3" vector-effect="non-scaling-stroke"/>
        <path d="M34,10 C44,6 52,10 54,22 C64,20 74,22 80,30 C88,40 96,58 99,76 C92,92 72,99 54,94 C46,84 40,66 36,46 C34,34 32,22 34,10 Z" fill="#f4d58d" stroke="#2b1a0e" stroke-width="3" vector-effect="non-scaling-stroke"/>
        <path d="M40,30 C50,28 60,34 66,44 C70,56 64,70 56,80 C50,70 44,56 40,30 Z" fill="#eac476" opacity=".7"/>
        <path d="M4,30 C10,26 18,30 20,40 C16,46 8,44 4,30 Z" fill="#eac476" opacity=".7"/>
        <polyline points="${road}" fill="none" stroke="#2b1a0e" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke" opacity=".55"/>
        <polyline points="${road}" fill="none" stroke="#fff" stroke-width="4" stroke-dasharray="2 10" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
        <polyline points="${doneRoad}" fill="none" stroke="#ffc83d" stroke-width="5" stroke-dasharray="2 10" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
      </svg>
      <span class="boat" style="top:88%">⛴️</span><span class="boat" style="top:6%;animation-duration:46s;animation-delay:-20s">🚤</span>
      <span class="cloud" style="top:12%">☁️</span><span class="cloud" style="top:62%;animation-duration:70s;animation-delay:-30s">☁️</span>
      <span style="position:absolute;top:64%;left:56%;font-size:26px">🐪</span><span style="position:absolute;top:42%;left:14%;font-size:24px">🌴</span><span style="position:absolute;top:86%;left:72%;font-size:24px">🌵</span><span style="position:absolute;top:24%;left:56%;font-size:22px">🌴</span>
      ${map.map((s) => `<a class="node ${s.unlocked ? '' : 'locked'} ${s.key === cur.key ? 'cur' : ''}" style="left:${s.x}%;top:${s.y}%" href="${s.unlocked ? '#/stage/' + s.key : '#/map'}" data-locked="${s.unlocked ? '' : s.index}">
        ${s.key === cur.key ? `<span class="me">${esc(S.me.avatar)}</span>` : ''}
        <span class="pin">${s.icon}<span class="num">${fmt(s.index)}</span>${s.unlocked && s.live ? `<span class="live">● ${fmt(s.live)}</span>` : ''}</span>
        <span class="lbl">${s.ar}</span><span class="stars">${s.unlocked ? starStr(s.stars) : ''}</span></a>`).join('')}
    </div>
    <div class="panel" style="margin-top:16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <span style="font-size:44px">${cur.icon}</span><div style="flex:1;min-width:180px"><b class="disp" style="font-size:24px">المرحلة ${fmt(cur.index)}: ${cur.ar}</b>
      <div class="progress" style="background:#ddd"><i style="width:${Math.min(100, (cur.wins / cur.goal) * 100)}%"></i><span style="color:#fff">${fmt(Math.min(cur.wins, cur.goal))} / ${fmt(cur.goal)} فوز ${cur.index < map.length ? 'لفتح المدينة التالية' : ''}</span></div></div>
      <a class="btn pri xl" href="#/stage/${cur.key}">العب الآن ▶</a></div>
    ${S.me.daily_available ? '<button class="btn ok full" id="dly" style="margin-top:14px">🎁 استلم المكافأة اليومية</button>' : ''}
    <h2 class="title">🔥 مزادات مباشرة في مدنك</h2>
    <div class="grid">${d.live.filter((a) => unlocked(a.location)).slice(0, 6).map(lotCard).join('') || '<div class="empty">لا توجد مزادات مباشرة حالياً</div>'}</div>`;
  app.querySelectorAll('[data-locked]').forEach((n) => n.dataset.locked && (n.onclick = (e) => {
    e.preventDefault(); const s = map[+n.dataset.locked - 1], p = map[+n.dataset.locked - 2];
    toast(`🔒 افتح ${s.ar} بالفوز بـ ${fmt(p.goal)} مزادات في ${p.ar}`, 'bad');
  }));
  const b = $('#dly'); if (b) b.onclick = dailyModal;
  clearTimeout(S.lobbyT); S.lobbyT = setTimeout(() => { if (/^#\/(map)?$/.test(location.hash || '#/')) render(); }, 20000);
};

V.stage = async (key) => {
  if (!S.map) await loadMap();
  const st = S.map.find((s) => s.key === key);
  if (!st) { location.hash = '#/map'; return; }
  const d = await call('/api/auctions?stage=' + key); S.skew = d.now - Date.now();
  app.innerHTML = `<a href="#/map" class="btn sm">→ الخريطة</a>
    <div class="stage-hero" style="margin-top:12px;--c1:${st.c1};--c2:${st.c2}"><span class="big">${st.icon}</span>
      <div class="row" style="justify-content:flex-start;gap:10px"><span style="font-size:54px;filter:drop-shadow(0 4px 0 var(--ink))">${st.icon}</span>
      <div><div class="disp" style="font-size:18px;text-shadow:0 2px 0 var(--ink)">المرحلة ${fmt(st.index)}</div><h1>${st.ar}</h1></div>
      <span class="disp" style="margin-inline-start:auto;font-size:26px;filter:drop-shadow(0 2px 0 var(--ink))">${starStr(st.stars)}</span></div>
      <div class="disp" style="text-shadow:0 2px 0 var(--ink);margin-top:6px">المزادات هنا: ${st.lots.map((t) => lotOf(t).icon + ' ' + lotOf(t).ar).join(' · ')}</div>
      <div class="progress"><i style="width:${Math.min(100, (st.wins / st.goal) * 100)}%"></i><span>${fmt(st.wins)} / ${fmt(st.goal)} فوز ${st.done ? '✅ مكتملة' : ''}</span></div></div>
    ${!st.unlocked ? '<div class="empty" style="margin-top:14px">🔒 هذه المدينة مقفلة</div>' : ''}
    <h2 class="title">🔴 مباشر الآن</h2><div class="grid">${d.live.map(lotCard).join('') || '<div class="empty">ستبدأ مزادات جديدة خلال لحظات…</div>'}</div>
    ${d.upcoming.length ? `<h2 class="title">⏳ قريباً</h2><div class="grid">${d.upcoming.map(lotCard).join('')}</div>` : ''}
    ${d.ended.length ? `<h2 class="title">🏁 انتهت مؤخراً</h2><div class="grid">${d.ended.map(lotCard).join('')}</div>` : ''}`;
  clearTimeout(S.lobbyT); S.lobbyT = setTimeout(() => { if (location.hash === '#/stage/' + key) render(); }, 15000);
};

function dailyModal() {
  const s = S.me.last_daily && new Date(Date.now() - 864e5).toISOString().slice(0, 10) === S.me.last_daily ? Math.min(S.me.daily_streak + 1, 7) : 1;
  modal(`<div class="em">🎁</div><p class="mut" style="font-weight:700">ادخل يومياً لزيادة مكافأتك حتى اليوم السابع!</p>
    <div class="days">${[1, 2, 3, 4, 5, 6, 7].map((d) => `<div class="${d <= s ? 'on' : ''}">يوم ${fmt(d)}<br>🪙${fmt(400 + d * 100)}</div>`).join('')}</div>
    <button class="btn ok full xl" id="claim">استلم 🪙 ${fmt(400 + s * 100)}</button><div class="err" id="cerr"></div>`, 'المكافأة اليومية');
  $('#claim').onclick = async () => {
    try { const r = await call('/api/daily', { method: 'POST' }); S.me = r.user; paintHeader(); closeModal(); SFX.reward(); confetti(); toast(`+${fmt(r.amount)} 🪙`, 'gold'); if (/map/.test(location.hash)) render(); }
    catch (e) { $('#cerr').textContent = e.message; }
  };
}

V.room = async (id) => {
  let st = null, pending = null, rid = 0, tries = 0, endedShown = false, alive = true, up = null, lastCall = '';
  app.innerHTML = '<div class="splash">🔨<p>جاري الدخول إلى قاعة المزاد…</p></div>';
  if (!S.map) await loadMap().catch(() => {});
  const connect = () => {
    const ws = new WebSocket(`${WSB}/ws/${id}?token=${encodeURIComponent(S.access)}`);
    S.ws = ws;
    ws.onopen = () => { tries = 0; };
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.t === 'state') {
        S.skew = m.now - Date.now(); const prev = st; st = m;
        const ev = m.event;
        if (ev?.kind === 'bid') {
          up = { name: ev.name, amount: ev.amount, at: Date.now() };
          if (ev.name !== S.me.username) { if (ev.outbid === S.me.username) { SFX.outbid(); toast(`⚠️ ${ev.name} زايد عليك!`, 'bad'); loadMe(); } else SFX.rival(); }
          if (ev.extended) toast('⏱️ مزايدة متأخرة! تم تمديد الوقت', 'gold');
        }
        draw(prev);
        if (ev?.kind === 'ended' && !endedShown) { endedShown = true; endScreen(); }
        if (ev?.kind === 'cancelled') { toast('تم إلغاء هذا المزاد وإعادة العملات المحجوزة'); loadMe(); }
      } else if (m.t === 'viewers') { const v = $('#viewers'); if (v) v.textContent = fmt(m.n); }
      else if (m.t === 'bid_ok' && m.rid === pending) { pending = null; SFX.bid(); loadMe().then(() => draw()); }
      else if (m.t === 'bid_err' && m.rid === pending) { pending = null; toast(m.msg, 'bad'); draw(); }
    };
    ws.onclose = async () => {
      if (!alive) return;
      pending = null;
      if (tries === 0 && S.refresh) await refresh();
      if (++tries > 6) { app.innerHTML = '<div class="empty">انقطع الاتصال بالمزاد. <a href="" class="price">أعد التحميل</a></div>'; return; }
      setTimeout(connect, Math.min(1000 * 2 ** tries, 10000));
    };
  };
  const bid = (amount) => {
    if (pending || !S.ws || S.ws.readyState !== 1) return;
    pending = ++rid; S.ws.send(JSON.stringify({ t: 'bid', amount, rid: pending }));
    up = { name: S.me.username, amount, at: Date.now() }; draw();
    setTimeout(() => { if (pending === rid) { pending = null; toast('لم يصل تأكيد الخادم، حاول مجدداً', 'bad'); draw(); } }, 8000);
  };
  // Auctioneer: "going once, going twice, sold!" in the final seconds.
  S.roomTick = () => {
    const el = $('#call'); if (!el || !st) return;
    const a = st.a, left = a.ends_at - now();
    let txt = '';
    if (a.status === 'ended') txt = a.winner_name ? '🔨 بيعت!' : 'لم تُبع';
    else if (a.status === 'open' && a.starts_at <= now() && left <= 10000 && left > 0) txt = left > 6700 ? 'مرة أولى!' : left > 3400 ? 'مرة ثانية!' : 'مرة ثالثة…';
    if (txt !== lastCall) { lastCall = txt; el.innerHTML = txt ? `<div class="call">${txt}</div>` : ''; if (txt) SFX.gavel(); }
  };
  const endScreen = async () => {
    const a = st.a, mine = a.winner_name === S.me.username, joined = st.bids.some((b) => b.name === S.me.username);
    if (!mine && !joined) return;
    const total = st.lot.reduce((s, i) => s + (i.value || 0), 0), paid = a.final_price || 0, profit = total - paid;
    const cards = st.lot.map((i, k) => `<div class="flip r-${i.rarity}" id="fl${k}"><div class="in"><div class="f">؟</div><div class="b"><div class="e">${i.icon}</div><div class="n">${esc(i.name)}</div><span class="chip" style="font-size:11px">${i.cond_ar || ''}</span><div class="v">🪙 ${fmt(i.value)}</div></div></div></div>`).join('');
    if (mine) {
      SFX.win(); confetti();
      modal(`<p style="font-weight:800">فزت بـ ${lotOf(a.lot_type).icon} ${lotOf(a.lot_type).ar} مقابل <span class="price">🪙 ${fmt(paid)}</span></p>
        <div class="reveal-grid">${cards}</div>
        <div id="sum" style="opacity:0;transition:opacity .4s"><div class="summary"><div><span class="small">القيمة</span><b class="price">${fmt(total)}</b></div><div><span class="small">دفعت</span><b>${fmt(paid)}</b></div><div><span class="small">${profit >= 0 ? 'الربح' : 'الخسارة'}</span><b class="${profit >= 0 ? 'pos' : 'neg'}">${profit >= 0 ? '+' : '−'}${fmt(Math.abs(profit))}</b></div></div>
        <div class="row" style="margin-top:14px"><button class="btn" data-close>احتفظ بها 📦</button><button class="btn ok" id="sellall">بيع الكل 🪙 ${fmt(total)}</button></div></div>
        <button class="btn pri full xl" id="openit" style="margin-top:6px">افتح الغنيمة! 🔓</button>`, '🏆 مبروك!');
      $('#openit').onclick = async () => {
        $('#openit').remove();
        for (let k = 0; k < st.lot.length; k++) { await sleep(450); $('#fl' + k)?.classList.add('open'); SFX.flip(); }
        await sleep(500); $('#sum').style.opacity = 1; (profit >= 0 ? SFX.coin : SFX.lose)();
        if (profit > 0) confetti();
      };
      $('#sellall').onclick = async () => {
        const inv = await call('/api/inventory');
        const ids = inv.filter((i) => i.auction_id === a.id && !i.sold_at).map((i) => i.id);
        if (!ids.length) { closeModal(); return; }
        const r = await call('/api/inventory/sell', { body: { ids } }); S.me = r.user; paintHeader(); closeModal(); SFX.coin(); toast(`💰 بعت ${fmt(r.sold)} قطع بـ ${fmt(r.amount)} 🪙`, 'gold');
      };
      const before = (S.map || []).filter((s) => s.unlocked).length;
      await loadMe(); await loadMap();
      const opened = S.map.filter((s) => s.unlocked);
      if (opened.length > before) setTimeout(() => { const n = opened[opened.length - 1]; toast(`🎉 فتحت مدينة جديدة: ${n.ar}!`, 'gold'); SFX.reward(); }, 2500);
    } else {
      SFX.lose();
      modal(`<p style="font-weight:800">فاز <b>${esc(a.winner_name || 'لا أحد')}</b> بسعر 🪙 ${fmt(paid)}</p><p class="mut">هذا ما كان بداخلها:</p>
        <div class="reveal-grid">${cards.replace(/class="flip /g, 'class="flip open ')}</div>
        <p class="disp" style="font-size:20px">القيمة الحقيقية 🪙 ${fmt(total)} ${total < paid ? '— خسر الفائز! 😅' : '— صفقة رابحة للفائز'}</p>
        <p class="mut small">تمت إعادة عملاتك المحجوزة إلى رصيدك.</p><a class="btn pri full" style="margin-top:12px" href="#/stage/${a.location}" data-close>مزاد آخر</a>`, 'انتهى المزاد');
      loadMe();
    }
  };
  const draw = (prev) => {
    if (!st || !location.hash.startsWith('#/room/')) return;
    const a = st.a, t = now(), live = a.status === 'open' && a.starts_at <= t && a.ends_at > t, L = lotOf(a.lot_type), stg = stageOf(a.location);
    const min = a.current_bid ? a.current_bid + a.increment : a.start_price;
    const mine = a.top_name === S.me.username, avail = S.me.available + (mine ? a.current_bid : 0);
    const locked = !unlocked(a.location);
    const dis = !live || !!pending || mine || locked;
    const people = [...st.bidders];
    if (!people.some((b) => b.name === S.me.username)) people.push({ name: S.me.username, avatar: S.me.avatar, paddle: S.me.paddle });
    const fresh = up && Date.now() - up.at < 1600;
    const bidders = `<div class="bidders">${people.map((b) => bidderHtml(b, { top: b.name === a.top_name, up: fresh && up.name === b.name, me: b.name === S.me.username, bubble: fresh && up.name === b.name ? up.amount : 0 })).join('')}</div>`;
    const lot = a.status === 'open' ? st.lot : st.lot.map((i) => ({ ...i, visible: true }));
    app.innerHTML = `<div class="row"><a href="#/stage/${a.location}" class="btn sm">→ ${stg ? stg.icon + ' ' + stg.ar : 'رجوع'}</a><span class="pillt">👁️ <span id="viewers">${fmt(st.viewers)}</span></span></div>
    <div class="room-wrap" style="margin-top:12px">
      <div>${scene(a.lot_type, lot, { big: true, price: a.final_price || a.current_bid || a.start_price, bump: prev && prev.a.current_bid !== a.current_bid, extra: bidders + '<div id="call"></div>' })}</div>
      <div class="panel">
        <div class="row"><h1 style="margin:0">${L.icon} ${L.ar}</h1>${a.featured ? '<span class="chip" style="background:var(--gold)">⭐ مميز</span>' : ''}</div>
        <div class="hint" style="margin:8px 0">🔎 القيمة المقدّرة: <b class="price">🪙 ${fmt(a.est_min)} – ${fmt(a.est_max)}</b></div>
        <div class="row"><span>📦 ${fmt(st.lot.length)} قطع — ${fmt(st.lot.filter((i) => !i.visible).length)} مخفية</span><span class="mut">👥 ${fmt(a.bidders)} زايدوا</span></div>
        <div style="text-align:center;margin:12px 0 4px">
          ${a.status === 'ended' ? `<div class="bigcd disp">🏁 انتهى</div><p class="disp" style="font-size:22px">${a.winner_name ? `🏆 ${esc(a.winner_name)} — 🪙 ${fmt(a.final_price)}` : 'لم يُبَع'}</p>${a.total_value ? `<p>القيمة الحقيقية: <b class="price">🪙 ${fmt(a.total_value)}</b></p>` : ''}`
          : a.status === 'cancelled' ? '<div class="bigcd disp">أُلغي</div>'
          : `<div class="bigcd disp"><span class="cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></span></div>
             <div style="margin-top:6px;font-weight:800">${a.top_name ? (mine ? '🥇 <span class="pos">أنت صاحب أعلى مزايدة!</span>' : `أعلى مزايدة: ${esc(a.top_avatar || '')} <b>${esc(a.top_name)}</b>`) : 'لا مزايدات بعد — كن الأول!'}</div>`}
        </div>
        ${a.status === 'open' ? `
          <div class="row"><span class="mut">رصيدك المتاح</span><b>🪙 ${fmt(S.me.available)}</b></div>
          <div class="bidbtns">${[min, min + a.increment * 2, min + a.increment * 5].map((v, k) => `<button class="btn ${k ? 'blue' : ''}" data-bid="${v}" ${dis || v > avail ? 'disabled' : ''}>${k ? '+' + fmt(v - (a.current_bid || 0)) : fmt(v)}</button>`).join('')}</div>
          <button class="btn pri full xl" data-bid="${min}" ${dis || min > avail ? 'disabled' : ''}>${pending ? '<span class="spin"></span> جارٍ…' : locked ? '🔒 المدينة مقفلة' : mine ? 'أنت في الصدارة 🥇' : live ? `🙋 زايد ${fmt(min)}` : 'لم يبدأ المزاد بعد'}</button>
          ${min > avail && !mine && live && !locked ? '<p class="err">رصيدك غير كافٍ. بِع بعض القطع من مخزنك أو استلم مكافأتك اليومية.</p>' : ''}` : `<a class="btn pri full" href="#/stage/${a.location}">مزادات أخرى</a>`}
        <h2 style="font-size:20px;margin:16px 0 8px">📜 المزايدات</h2>
        <div class="feed">${st.bids.length ? st.bids.map((b) => `<div><span class="avatar" style="width:30px;height:30px;font-size:17px;border-width:2px">${esc(b.avatar)}</span>${b.name === S.me.username ? '<span class="pos">أنت</span>' : esc(b.name)}<b>🪙 ${fmt(b.amount)}</b></div>`).join('') : '<p class="mut small">لا توجد مزايدات بعد</p>'}</div>
      </div>
    </div>`;
    lastCall = ''; S.roomTick();
    app.querySelectorAll('[data-bid]').forEach((b) => (b.onclick = () => bid(+b.dataset.bid)));
    if (fresh) setTimeout(() => { if (up && Date.now() - up.at >= 1600) draw(); }, 1700);
  };
  S.cleanup = () => { alive = false; S.roomTick = null; try { S.ws?.close(); } catch {} S.ws = null; };
  connect();
};

V.storage = async () => {
  const [inv, items] = await Promise.all([call('/api/inventory'), call('/api/items')]);
  const unsold = inv.filter((i) => !i.sold_at), sold = inv.filter((i) => i.sold_at);
  const found = new Set(inv.map((i) => i.item_id));
  let tab = S.storageTab || 'sell';
  const draw = () => {
    S.storageTab = tab;
    const total = unsold.reduce((s, i) => s + i.value, 0);
    const cats = Object.keys(S.meta.categories);
    app.innerHTML = `<h1 class="title">📦 مخزني</h1>
    <div class="stats"><div class="stat">قطع في المخزن<b>${fmt(unsold.length)}</b></div><div class="stat">قيمتها<b class="price">🪙 ${fmt(total)}</b></div><div class="stat">اكتشفت<b>${fmt(found.size)} / ${fmt(items.length)}</b></div></div>
    <div class="tabs" style="margin-top:14px"><button data-t="sell" class="${tab === 'sell' ? 'on' : ''}">💰 للبيع</button>${cats.map((c) => `<button data-t="${c}" class="${tab === c ? 'on' : ''}">${S.meta.categories[c].icon} ${catAr(c)} ${fmt(items.filter((i) => i.category === c && found.has(i.id)).length)}/${fmt(items.filter((i) => i.category === c).length)}</button>`).join('')}<button data-t="sold" class="${tab === 'sold' ? 'on' : ''}">🧾 المبيعات</button></div>
    ${tab === 'sell' ? (unsold.length ? `<button class="btn ok full xl" id="sellall" style="margin-bottom:14px">بيع الكل 🪙 ${fmt(total)}</button><div class="grid sm">${unsold.map((i) => itemCard(i, { sell: true })).join('')}</div>`
        : '<div class="empty">مخزنك فارغ. <a href="#/map" class="price">فُز بمزاد</a> لتملأه بالكنوز!</div>')
      : tab === 'sold' ? (sold.length ? `<div class="grid sm">${sold.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">لم تبع شيئاً بعد</div>')
      : `<div class="grid sm">${items.filter((i) => i.category === tab).map((i) => itemCard(i, { locked: !found.has(i.id) })).join('')}</div>`}`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    const sellIds = async (ids) => {
      const r = await call('/api/inventory/sell', { body: { ids } }); S.me = r.user; paintHeader(); SFX.coin(); toast(`💰 +${fmt(r.amount)} 🪙`, 'gold'); render();
    };
    const sa = $('#sellall'); if (sa) sa.onclick = () => sellIds(unsold.map((i) => i.id)).catch((e) => toast(e.message, 'bad'));
    app.querySelectorAll('[data-sell]').forEach((b) => (b.onclick = () => { b.disabled = true; sellIds([b.dataset.sell]).catch((e) => toast(e.message, 'bad')); }));
  };
  draw();
};

V.shop = async () => {
  const p = await call('/api/shop/packages');
  app.innerHTML = `<h1 class="title">🛒 المتجر</h1>
    <div class="panel"><b class="disp" style="font-size:22px">🎁 عملات مجانية</b>
      <div class="list" style="margin-top:10px">
        <div class="li">🎁<div class="grow"><b>المكافأة اليومية</b><div class="small mut">حتى ١٬١٠٠ عملة يومياً مع سلسلة الدخول</div></div>${S.me.daily_available ? '<button class="btn sm ok" id="dly">استلم</button>' : '<span class="small mut">تم ✅</span>'}</div>
        <div class="li">💰<div class="grow"><b>بِع غنائمك</b><div class="small mut">كل قطعة في مخزنك تساوي عملات</div></div><a class="btn sm" href="#/storage">المخزن</a></div>
      </div></div>
    <h2 class="title">🪙 حزم العملات</h2>
    <div class="grid sm">${p.map((x, i) => `<div class="card icard"><div class="e">${['🪙', '💰', '💎', '👑', '🏆'][i] || '🪙'}</div><div class="n">${esc(x.name)}</div><div class="price disp" style="font-size:22px">🪙 ${fmt(x.coins)}</div><button class="btn sm full" disabled style="margin-top:6px">قريباً</button></div>`).join('')}</div>
    <p class="empty" style="margin-top:14px">🚀 شراء العملات سيتوفر قريباً في تطبيق أندرويد عبر Google Play. العملات افتراضية ولا يمكن سحبها أو استبدالها بأموال.</p>`;
  const b = $('#dly'); if (b) b.onclick = dailyModal;
};

V.leaderboard = async () => {
  let by = 'wins';
  const draw = async () => {
    const rows = await call('/api/leaderboard?by=' + by);
    app.innerHTML = `<h1 class="title">🏆 المتصدرون</h1><div class="tabs"><button data-b="wins" class="${by === 'wins' ? 'on' : ''}">الأكثر فوزاً</button><button data-b="level" class="${by === 'level' ? 'on' : ''}">أعلى مستوى</button><button data-b="value" class="${by === 'value' ? 'on' : ''}">أغنى مخزن</button></div>
    <div class="list">${rows.length ? rows.map((r, i) => `<a class="li" href="#/u/${encodeURIComponent(r.username)}"><span class="rank">${i < 3 ? ['🥇', '🥈', '🥉'][i] : fmt(i + 1)}</span><span class="avatar">${esc(r.avatar)}</span><div class="grow"><b>${esc(r.username)}</b><div class="mut small">المستوى ${fmt(r.level)}</div></div><b class="price disp" style="font-size:20px">${by === 'wins' ? fmt(r.score) + ' فوز' : by === 'level' ? fmt(r.score) + ' XP' : '🪙 ' + fmt(r.score)}</b></a>`).join('') : '<div class="empty">لا يوجد متصدرون بعد — كن الأول!</div>'}</div>`;
    app.querySelectorAll('[data-b]').forEach((b) => (b.onclick = () => { by = b.dataset.b; draw(); }));
  };
  await draw();
};

const AVATARS = ['🧔🏻', '👨🏽', '👩🏻', '🧕🏽', '👳🏻‍♂️', '👱🏽‍♀️', '👨🏻‍🦰', '👩🏾‍🦱', '🧑🏼‍🎤', '🕵🏻‍♀️', '👷🏽', '🤵🏻', '🦅', '🦁', '🐆', '👑'];
const TX = { signup_bonus: 'هدية التسجيل', daily_reward: 'مكافأة يومية', bid_reserve: 'حجز لمزايدة', bid_release: 'إعادة عملات محجوزة', auction_win: 'دفع قيمة مزاد', admin_grant: 'منحة من الإدارة', purchase: 'شراء عملات', item_sale: 'بيع قطعة' };

V.profile = async () => {
  const u = await loadMe();
  const [hist, tx, friends] = await Promise.all([call('/api/history'), call('/api/wallet/transactions'), call('/api/friends')]);
  let tab = 'hist';
  const pct = Math.min(100, ((u.xp - u.level_xp) / (u.next_level_xp - u.level_xp)) * 100);
  const draw = () => {
    app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><button class="avatar" id="av" style="width:80px;height:80px;font-size:44px;cursor:pointer">${esc(u.avatar)}</button>
      <div style="flex:1;min-width:200px"><h1 style="margin:0">${esc(u.username)} <span class="chip">🙋 لوحتك ${toAr(String(u.paddle || 0).padStart(3, '0'))}</span></h1><div class="mut small">المستوى ${fmt(u.level)} · ${fmt(u.xp)} XP · عضو منذ ${new Date(u.created_at).toLocaleDateString('ar-EG')}</div>
      <div class="xpbar" style="margin-top:8px"><i style="width:${pct}%"></i></div><div class="mut small" style="margin-top:4px">${fmt(u.next_level_xp - u.xp)} XP للمستوى التالي</div></div>
      <div style="display:flex;flex-direction:column;gap:8px">${u.role === 'admin' ? '<a class="btn sm blue" href="#/admin">⚙️ الإدارة</a>' : ''}<button class="btn sm bad" id="lo">خروج</button></div></div>
    <div class="stats" style="margin-top:14px"><div class="stat">إجمالي الرصيد<b class="price">🪙 ${fmt(u.balance)}</b></div><div class="stat">المحجوز<b>🔒 ${fmt(u.reserved)}</b></div>
    <div class="stat">مرات الفوز<b>🏆 ${fmt(u.wins)}</b></div><div class="stat">مزادات شاركت بها<b>🔨 ${fmt(u.joined)}</b></div><div class="stat">قيمة المخزن<b>📦 ${fmt(u.collection_value)}</b></div></div>
    <div class="tabs" style="margin-top:16px"><button data-t="hist" class="${tab === 'hist' ? 'on' : ''}">سجل المزادات</button><button data-t="tx" class="${tab === 'tx' ? 'on' : ''}">المعاملات</button><button data-t="fr" class="${tab === 'fr' ? 'on' : ''}">الأصدقاء</button></div>
    <div class="list">${tab === 'hist' ? (hist.length ? hist.map((h) => { const L = lotOf(h.lot_type), sg = stageOf(h.location); return `<a class="li" href="#/room/${h.id}"><span style="font-size:30px">${h.icon || L.icon}</span><div class="grow"><b>${esc(h.item_name || L.ar)}</b> ${sg ? `<span class="chip">${sg.icon} ${sg.ar}</span>` : ''}<div class="mut small">${fmt(h.my_bids)} مزايدة · أعلى مزايدة لك 🪙 ${fmt(h.my_bid)}${h.won && h.total_value ? ` · القيمة 🪙 ${fmt(h.total_value)}` : ''}</div></div>${h.status === 'open' ? '<span class="price">جارٍ</span>' : h.won ? `<b class="${!h.total_value || h.total_value >= h.final_price ? 'pos' : 'neg'}">🏆 ${h.total_value ? (h.total_value >= h.final_price ? '+' : '−') + fmt(Math.abs(h.total_value - h.final_price)) : 'فزت'}</b>` : '<span class="mut">خسرت</span>'}</a>`; }).join('') : '<div class="empty">لم تشارك في أي مزاد بعد</div>')
      : tab === 'tx' ? tx.map((t) => `<div class="li"><div class="grow"><b>${TX[t.type] || t.type}</b><div class="mut small">${dateAr(t.created_at)}</div></div><b class="${t.amount >= 0 ? 'pos' : 'neg'}">${t.amount >= 0 ? '+' : '−'}${fmt(Math.abs(t.amount))}</b><span class="mut small">الرصيد ${fmt(t.new_balance)}</span></div>`).join('')
      : `<form id="ff" class="li"><input class="inp" name="u" placeholder="اسم مستخدم صديقك"><button class="btn sm pri">إضافة</button></form>${friends.map((f) => `<div class="li"><span class="avatar">${esc(f.avatar)}</span><a class="grow" href="#/u/${encodeURIComponent(f.username)}"><b>${esc(f.username)}</b><div class="mut small">المستوى ${fmt(f.level)}</div></a><button class="btn sm bad" data-rm="${esc(f.username)}">إزالة</button></div>`).join('') || '<div class="empty">لا يوجد أصدقاء بعد</div>'}`}</div>`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    $('#lo').onclick = () => logout();
    $('#av').onclick = () => { modal(`<div class="emo-pick">${AVATARS.map((e) => `<button data-e="${e}">${e}</button>`).join('')}</div>`, 'اختر شخصيتك'); document.querySelectorAll('[data-e]').forEach((b) => (b.onclick = async () => { S.me = await call('/api/me', { method: 'PATCH', body: { avatar: b.dataset.e } }); paintHeader(); closeModal(); render(); })); };
    const ff = $('#ff'); if (ff) ff.onsubmit = async (e) => { e.preventDefault(); try { await call('/api/friends', { body: { username: e.target.u.value.trim() } }); toast('تمت إضافة الصديق', 'good'); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); } catch (er) { toast(er.message, 'bad'); } };
    app.querySelectorAll('[data-rm]').forEach((b) => (b.onclick = async () => { await call('/api/friends/' + encodeURIComponent(b.dataset.rm), { method: 'DELETE' }); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); }));
  };
  draw();
};

V.u = async (name) => {
  const p = await call('/api/users/' + encodeURIComponent(decodeURIComponent(name)));
  app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><span class="avatar" style="width:76px;height:76px;font-size:42px">${esc(p.avatar)}</span><div style="flex:1"><h1 style="margin:0">${esc(p.username)}</h1><div class="mut small">المستوى ${fmt(p.level)} · ${fmt(p.wins)} فوز · قيمة المخزن 🪙 ${fmt(p.collection_value)}</div></div>
    ${p.username !== S.me.username ? '<button class="btn sm pri" id="af">➕ صديق</button>' : ''}<button class="btn sm" id="sh">🔗 مشاركة</button></div>
    <h2 class="title">📦 المخزن</h2>${p.items.length ? `<div class="grid sm">${p.items.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">المخزن فارغ</div>'}`;
  const af = $('#af'); if (af) af.onclick = async () => { try { await call('/api/friends', { body: { username: p.username } }); toast('تمت إضافة الصديق', 'good'); } catch (e) { toast(e.message, 'bad'); } };
  $('#sh').onclick = async () => { const url = location.href, text = `شاهد مخزن ${p.username} في لعبة مزادات 🔨`; if (navigator.share) navigator.share({ title: 'مزادات', text, url }).catch(() => {}); else { await navigator.clipboard.writeText(url); toast('تم نسخ الرابط', 'good'); } };
};

V.admin = async () => {
  if (S.me.role !== 'admin') { location.hash = '#/map'; return; }
  let tab = 'stats';
  const draw = async () => {
    let body = '';
    if (tab === 'stats') {
      const s = await call('/api/admin/stats');
      const L = { users: 'اللاعبون', dau: 'نشطون يومياً', mau: 'نشطون شهرياً', auctions: 'إجمالي المزادات', live: 'مزادات مباشرة', circulation: 'العملات المتداولة', reserved: 'عملات محجوزة', purchases: 'عمليات الشراء', items: 'العناصر النشطة', revenue: 'الإيرادات' };
      body = `<div class="stats">${Object.entries(L).map(([k, l]) => `<div class="stat">${l}<b>${fmt(s[k])}</b></div>`).join('')}</div>`;
    } else if (tab === 'auctions') {
      const list = await call('/api/admin/auctions');
      body = `<form id="ca" class="panel"><h2 style="margin-top:0">إنشاء مزاد</h2><div class="stats">
        <div><label>المدينة</label><select class="inp" name="stage">${S.meta.stages.map((s) => `<option value="${s.key}">${s.icon} ${s.ar}</option>`).join('')}</select></div>
        <div><label>نوع المزاد</label><select class="inp" name="lot_type">${Object.entries(S.meta.lots).map(([k, l]) => `<option value="${k}">${l.icon} ${l.ar}</option>`).join('')}</select></div>
        <div><label>المدة (دقائق)</label><input class="inp" name="duration_min" type="number" value="5" min="1"></div><div><label>يبدأ بعد (دقائق)</label><input class="inp" name="start_in_min" type="number" value="0" min="0"></div></div>
        <label><input type="checkbox" name="featured"> مزاد مميز</label><button class="btn pri" style="margin-top:10px">إنشاء</button></form>
        <div class="panel" style="margin-top:14px;overflow:auto"><table><tr><th>المزاد</th><th>المدينة</th><th>الحالة</th><th>السعر</th><th>الفائز</th><th>البداية</th><th></th></tr>${list.map((a) => `<tr><td>${lotOf(a.lot_type).icon} ${lotOf(a.lot_type).ar}</td><td>${stageOf(a.location)?.ar || '—'}</td><td>${a.status}</td><td>${fmt(a.final_price || a.current_bid || a.start_price)}</td><td>${esc(a.winner_name || a.top_name || '—')}</td><td>${dateAr(a.starts_at)}</td><td>${a.status === 'open' ? `<button class="btn sm bad" data-cancel="${a.id}">إلغاء</button>` : ''}</td></tr>`).join('')}</table></div>`;
    } else if (tab === 'users') {
      const q = S.adminQ || '';
      const users = await call('/api/admin/users?q=' + encodeURIComponent(q));
      body = `<form id="us" class="li"><input class="inp" name="q" value="${esc(q)}" placeholder="ابحث باسم المستخدم أو البريد"><button class="btn sm">بحث</button></form>
        <div class="panel" style="margin-top:10px;overflow:auto"><table><tr><th>اللاعب</th><th>البريد</th><th>الرصيد</th><th>المحجوز</th><th>الحالة</th><th></th></tr>${users.map((u) => `<tr><td>${esc(u.username)}</td><td>${esc(u.email)}</td><td>${fmt(u.balance)}</td><td>${fmt(u.reserved)}</td><td>${u.status}</td><td><button class="btn sm" data-grant="${esc(u.username)}">منح عملات</button> ${u.role !== 'admin' ? `<button class="btn sm bad" data-ban="${esc(u.username)}" data-st="${u.status}">${u.status === 'active' ? 'حظر' : 'رفع الحظر'}</button>` : ''}</td></tr>`).join('')}</table></div>`;
    } else if (tab === 'items') {
      const items = await call('/api/admin/items');
      body = `<form id="ni" class="panel"><h2 style="margin-top:0">إضافة عنصر</h2><div class="stats"><div><label>الاسم</label><input class="inp" name="name" required></div><div><label>الرمز</label><input class="inp" name="icon" value="🎁"></div>
        <div><label>الفئة</label><select class="inp" name="category">${Object.keys(S.meta.categories).map((c) => `<option value="${c}">${catAr(c)}</option>`).join('')}</select></div><div><label>الندرة</label><select class="inp" name="rarity">${Object.keys(S.meta.rarities).map((r) => `<option value="${r}">${rarAr(r)}</option>`).join('')}</select></div><div><label>القيمة</label><input class="inp" name="value" type="number" required min="1"></div></div>
        <label>الوصف</label><input class="inp" name="description"><button class="btn pri" style="margin-top:10px">إضافة</button></form>
        <div class="panel" style="margin-top:14px;overflow:auto"><table><tr><th>#</th><th>العنصر</th><th>الفئة</th><th>الندرة</th><th>القيمة</th><th></th></tr>${items.map((i) => `<tr><td>${i.id}</td><td>${i.icon} ${esc(i.name)}</td><td>${catAr(i.category)}</td><td>${rarAr(i.rarity)}</td><td>${fmt(i.value)}</td><td><button class="btn sm" data-tog="${i.id}" data-a="${i.active}">${i.active ? 'إيقاف' : 'تفعيل'}</button></td></tr>`).join('')}</table></div>`;
    }
    app.innerHTML = `<h1 class="title">⚙️ لوحة الإدارة</h1><div class="tabs">${[['stats', 'الإحصائيات'], ['auctions', 'المزادات'], ['users', 'اللاعبون'], ['items', 'العناصر']].map(([k, l]) => `<button data-t="${k}" class="${tab === k ? 'on' : ''}">${l}</button>`).join('')}</div>${body}`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    const act = (fn) => async (e) => { e?.preventDefault?.(); try { await fn(e); toast('تم بنجاح', 'good'); draw(); } catch (er) { toast(er.message, 'bad'); } };
    const ca = $('#ca'); if (ca) ca.onsubmit = act(async (e) => { const f = Object.fromEntries(new FormData(e.target)); f.featured = !!f.featured; await call('/api/admin/auctions', { body: f }); });
    app.querySelectorAll('[data-cancel]').forEach((b) => (b.onclick = act(() => call(`/api/admin/auctions/${b.dataset.cancel}/cancel`, { method: 'POST' }))));
    const us = $('#us'); if (us) us.onsubmit = (e) => { e.preventDefault(); S.adminQ = e.target.q.value; draw(); };
    app.querySelectorAll('[data-grant]').forEach((b) => (b.onclick = act(async () => { const amount = prompt('عدد العملات المراد منحها لـ ' + b.dataset.grant); if (!amount) throw new Error('أُلغيت العملية'); await call('/api/admin/grant', { body: { username: b.dataset.grant, amount: +amount } }); })));
    app.querySelectorAll('[data-ban]').forEach((b) => (b.onclick = act(() => call('/api/admin/ban', { body: { username: b.dataset.ban, banned: b.dataset.st === 'active' } }))));
    const ni = $('#ni'); if (ni) ni.onsubmit = act(async (e) => { const f = Object.fromEntries(new FormData(e.target)); f.value = +f.value; await call('/api/admin/items', { body: f }); });
    app.querySelectorAll('[data-tog]').forEach((b) => (b.onclick = act(() => call('/api/admin/items/' + b.dataset.tog, { method: 'PATCH', body: { active: b.dataset.a !== '1' } }))));
  };
  await draw();
};

// ---------- router
async function render() {
  S.cleanup?.(); S.cleanup = null; clearTimeout(S.lobbyT);
  let [, view = 'map', arg] = location.hash.split('/');
  if (view === 'lobby') view = 'map';
  if (view === 'inventory') view = 'storage';
  const authed = !!S.access;
  $('#top').hidden = $('#nav').hidden = !authed || view === 'login';
  if (!authed && view !== 'login') { location.hash = '#/login'; return; }
  if (authed && view === 'login') { location.hash = '#/map'; return; }
  const navKey = view === 'stage' || view === 'room' ? 'map' : view;
  document.querySelectorAll('#nav a').forEach((a) => a.classList.toggle('on', a.dataset.v === navKey));
  try {
    if (!S.meta) S.meta = await call('/api/meta');
    if (authed && !S.me) { await loadMe(); if (S.me.daily_available) setTimeout(dailyModal, 700); }
    await (V[view] || V.map)(arg);
    window.scrollTo?.({ top: 0 });
  } catch (e) { app.innerHTML = `<div class="empty">⚠️ ${esc(e.message)}<br><br><button class="btn" onclick="render()">إعادة المحاولة</button></div>`; }
}
window.addEventListener('hashchange', render);
render();
