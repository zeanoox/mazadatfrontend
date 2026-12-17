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
const lotOf = (t) => S.meta?.lots[t] || { ar: 'مزاد', icon: '📦', sprite: 'suitcase' };
const stageOf = (k) => S.meta?.stages.find((s) => s.key === k);
const now = () => Date.now() + S.skew;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));


// ---------- art layer
// Content (items, characters, cities, lots) is 3D-rendered PNG->WebP.
// UI chrome (lock, star, trophy) stays inline SVG so it is crisp at 16px.
// `icon` is still sent by the API and is used as the fallback if a render
// is ever missing, so a bad deploy degrades to the old look instead of blank.
const BUILD = '20261217i';
const ART = '/art/';
function art(sprite, size, o = {}) {
  const alt = esc(o.alt || '');
  if (sprite) return `<img class="art ${o.cls || ''}" src="${ART}${sprite}.webp?v=${BUILD}" width="${size}" height="${size}" alt="${alt}" loading="${o.eager ? 'eager' : 'lazy'}" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'art fb',textContent:${JSON.stringify(o.fallback || '')}}))">`;
  return `<span class="art fb ${o.cls || ''}" style="font-size:${Math.round(size * 0.78)}px">${o.fallback || ''}</span>`;
}
const coin = (size = 18) => `<img class="coin" src="${ART}coin.webp?v=${BUILD}" width="${size}" height="${size}" alt="عملة">`;
const ui = (n, cls = '') => `<svg class="ui ${cls}"><use href="#ui-${n}"/></svg>`;
const stars = (n) => [0, 1, 2].map((i) => ui('star', i < n ? 'st' : 'st off')).join('');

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
/** Site-styled confirm. Resolves true/false; never uses window.confirm,
 *  which ignores the game's visual language entirely. */
function confirmBox(html, okLabel = 'تأكيد', ribbon = '') {
  return new Promise((resolve) => {
    let done = false;
    const finish = (v) => { if (done) return; done = true; closeModal(); resolve(v); };
    modal(`<div class="confirmbox">${html}
      <div class="row" style="margin-top:16px;gap:10px;justify-content:center">
        <button class="btn" id="cfno">إلغاء</button>
        <button class="btn ok" id="cfyes">${okLabel}</button>
      </div></div>`, ribbon);
    $('#cfyes').onclick = () => finish(true);
    $('#cfno').onclick = () => finish(false);
    const m = $('#modal');
    m.onclick = (e) => { if (e.target === m || e.target.closest('[data-close]')) finish(false); };
  });
}

function closeModal() { $('#modal').hidden = true; $('#modal').innerHTML = ''; }
function confetti() { const CC = ['#ffc83d', '#ff8a00', '#35e0cf', '#ff3d6e', '#7be36b']; for (let i = 0; i < 40; i++) { const c = document.createElement('div'); c.className = 'confetti'; c.style.background = CC[i % 5]; c.style.left = Math.random() * 100 + 'vw'; c.style.animationDuration = 2 + Math.random() * 2 + 's'; c.style.animationDelay = Math.random() * 0.6 + 's'; document.body.append(c); setTimeout(() => c.remove(), 5000); } }
const toAr = (s) => String(s).replace(/\d/g, (d) => '٠١٢٣٤٥٦٧٨٩'[d]);
function cdText(ms) { if (ms <= 0) return '٠٠:٠٠'; const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; const p = (n) => String(n).padStart(2, '0'); return toAr((h ? p(h) + ':' : '') + p(m) + ':' + p(x)); }
const dateAr = (t) => new Date(t).toLocaleString('ar-EG', { dateStyle: 'medium', timeStyle: 'short' });
const starStr = (n) => stars(n);
setInterval(() => {
  document.querySelectorAll('[data-end]').forEach((el) => {
    const start = +el.dataset.start || 0, end = +el.dataset.end, t = now();
    if (start > t) { el.textContent = cdText(start - t); el.classList.remove('hot'); el.classList.add('soon'); return; }
    const left = end - t; el.textContent = cdText(left); el.classList.remove('soon'); el.classList.toggle('hot', left > 0 && left < 15000);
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
  $('#h-coins').textContent = fmt(u.available); $('#h-level').textContent = fmt(u.level);
  const av = $('#h-avatar'); if (av) av.src = ART + (u.sprite || 'char_player') + '.webp?v=' + BUILD;
}

// ---------- the lot scene (drawn with CSS: suitcase, garage, container, warehouse, villa)
function itemsHtml(items) {
  return items.map((i) => (i.visible === false || i.hidden
    ? `<span class="box">${ui('question')}</span>`
    : `<span class="it r-${i.rarity}">${art(i.sprite, 56, { fallback: i.icon, alt: i.name || '' })}<i class="gl"></i></span>`)).join('');
}
function bidderHtml(b, { top, up, me, bubble }) {
  return `<div class="bd ${top ? 'top' : ''} ${up ? 'up' : ''} ${me ? 'me' : ''}">${bubble ? `<span class="bubble">${coin(16)} ${fmt(bubble)}</span>` : ''}
    <span class="paddle"><span>${toAr(String(b.paddle || 0).padStart(3, '0'))}</span></span><span class="face">${art(b.sprite || 'char_ghutra', 76, { fallback: b.avatar, alt: b.name || '' })}</span><span class="nm">${me ? 'أنت' : esc(b.name)}</span></div>`;
}
function scene(type, items, o = {}) {
  return `<div class="scene s-${type} ${o.big ? 'big' : ''}"><div class="room"></div>
    ${o.price != null ? `<div class="tag ${o.bump ? 'bump' : ''}">${coin(24)} ${fmt(o.price)}</div>` : ''}
    <div class="items">${itemsHtml(items)}</div>${o.extra || ''}</div>`;
}

// ---------- components
function lotCard(a) {
  const L = lotOf(a.lot_type), st = stageOf(a.location), live = a.status === 'open' && a.starts_at <= now();
  const locked = a.status === 'open' && !unlocked(a.location);
  const hidden = (a.preview || []).filter((p) => p.hidden).length;
  return `<a class="card lot" href="#/room/${a.id}">
    ${scene(a.lot_type, a.preview || [], { price: a.current_bid || a.start_price, extra: `
      <span class="corner s">${a.status === 'ended' ? `<span class="pillt">${a.winner_name ? ui('trophy') + ' ' + esc(a.winner_name) : 'لم تُبع'}</span>` : `<span class="pillt cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></span>`}</span>
      ${a.featured ? `<span class="feat">${ui('star')} مميز</span>` : ''}
      ${locked ? `<div class="lock">${ui('lock', 'big')}<br>افتح ${esc(st?.ar)} أولاً</div>` : ''}` })}
    <div class="body"><div class="row"><span class="nm">${art(L.sprite, 26, { fallback: L.icon, cls: 'inl' })} ${L.ar}</span>${st ? `<span class="chip">${art(st.sprite, 20, { fallback: st.icon, cls: 'inl' })} ${st.ar}</span>` : ''}</div>
      <div class="row"><span class="mut">القيمة المقدّرة</span><b>${coin(16)} ${fmt(a.est_min)} – ${fmt(a.est_max)}</b></div>
      <div class="row small"><span>${fmt((a.preview || []).length)} قطع${hidden ? ` (${fmt(hidden)} مخفية)` : ''}</span><span>${live ? '<b class="neg">● مباشر</b>' : a.status === 'ended' ? (a.total_value ? `قيمتها ${coin(14)} ${fmt(a.total_value)}` : '') : 'قادم'}</span></div>
    </div></a>`;
}
function itemCard(i, { locked, sell } = {}) {
  return `<div class="card icard r-${i.rarity} ${locked ? 'locked' : ''}" style="box-shadow:0 6px 0 var(--ink),inset 0 0 0 4px var(--r)">
    <div class="e">${art(i.sprite, 92, { fallback: i.icon, alt: i.name })}${i.sprite && !locked ? `<button class="rot" data-rot="${i.sprite}" data-rotname="${esc(i.name)}" title="عرض ثلاثي الأبعاد">360°</button>` : ''}</div><div class="n">${esc(i.name)}</div>
    <div style="margin:4px 0"><span class="chip rar">${rarAr(i.rarity)}</span> ${i.condition && !locked ? `<span class="chip">${S.meta.conditions[i.condition]?.ar || ''}</span>` : ''}</div>
    ${locked ? '' : `<div class="price disp" style="font-size:20px">${coin(17)} ${fmt(i.value)}</div>`}
    ${sell ? `<button class="btn ok sm full" data-sell="${i.id}" style="margin-top:6px">بيع ${coin(15)} ${fmt(i.value)}</button>` : ''}
    ${i.sold_price ? `<div class="small mut">بِيعت بـ ${fmt(i.sold_price)}</div>` : ''}</div>`;
}


// ---------- 3D rotate viewer
// three.js is imported lazily, only when a player actually opens an item, so
// the normal game never pays for it. Lighting here deliberately mirrors the
// Blender rig (warm key upper-left, cool rim, overhead softbox) so a spinning
// model looks like the same object as its rendered card.
let _three = null;
// Two CDNs: this is the one dependency the game loads from outside, and a
// single blocked host would silently kill the 3D viewer for everyone.
// three.js is served from our own origin. The CDN copies of GLTFLoader and
// DRACOLoader import from the bare specifier 'three', which a browser cannot
// resolve without an import map, so loading them from a CDN always threw.
// The vendored copies in /vendor/three/ have that specifier rewritten.
const THREE_BASE = '/vendor/three/';
async function three() {
  if (_three) return _three;
  const [T, G, D] = await Promise.all([
    import(THREE_BASE + 'three.module.js'),
    import(THREE_BASE + 'GLTFLoader.js'),
    import(THREE_BASE + 'DRACOLoader.js'),
  ]);
  const draco = new D.DRACOLoader();
  draco.setDecoderPath(THREE_BASE + 'draco/');
  const loader = new G.GLTFLoader();
  loader.setDRACOLoader(draco);
  _three = { T, loader };
  return _three;
}

async function rotateView(sprite, name, fallbackIcon) {
  if (!sprite) return;
  modal(`<div class="rot3d"><div class="rotwrap" id="rotwrap">
      <div class="rotload"><span class="spin"></span> جاري تحميل المجسّم…</div></div>
      <p class="small mut" style="text-align:center;margin-top:8px">اسحب للتدوير · عجلة الفأرة للتكبير</p></div>`, name);
  const wrap = $('#rotwrap');
  let stop = false;
  const prev = S.cleanup; S.cleanup = () => { stop = true; prev?.(); };

  let T, loader;
  try { ({ T, loader } = await three()); }
  catch { wrap.innerHTML = `<p class="empty">تعذّر تحميل العارض ثلاثي الأبعاد</p>`; return; }
  if (stop || !document.body.contains(wrap)) return;

  const w = wrap.clientWidth || 320, h = wrap.clientHeight || 320;
  const scene = new T.Scene();
  const cam = new T.PerspectiveCamera(32, w / h, 0.1, 100);
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(w, h);
  renderer.outputColorSpace = T.SRGBColorSpace;
  wrap.innerHTML = '';
  wrap.appendChild(renderer.domElement);

  scene.add(new T.HemisphereLight(0xdfe8ff, 0x6a4a28, 1.5));
  const key = new T.DirectionalLight(0xfff2e0, 2.6); key.position.set(-3, 4, 3); scene.add(key);
  const rim = new T.DirectionalLight(0xc8dcff, 1.5); rim.position.set(3, 2.5, -3); scene.add(rim);
  const top = new T.DirectionalLight(0xfffaf0, 1.1); top.position.set(0, 6, 0); scene.add(top);

  const pivot = new T.Group(); scene.add(pivot);
  let dist = 4;
  try {
    const gltf = await loader.loadAsync(`/models/${sprite}.glb?v=${BUILD}`);
    if (stop || !document.body.contains(wrap)) { renderer.dispose(); return; }
    const obj = gltf.scene;
    const box = new T.Box3().setFromObject(obj);
    const size = box.getSize(new T.Vector3()), c = box.getCenter(new T.Vector3());
    obj.position.sub(c);
    pivot.add(obj);
    dist = Math.max(size.x, size.y, size.z) / (2 * Math.tan(cam.fov * Math.PI / 360)) * 1.9;
  } catch {
    wrap.innerHTML = `<div class="rotfail">${art(sprite, 180, { fallback: fallbackIcon, alt: name })}
      <p class="small mut">المجسّم غير متاح لهذه القطعة</p></div>`;
    renderer.dispose(); return;
  }

  let ry = 0.6, rx = 0.25, auto = true, drag = null, zoom = 1;
  const pt = (e) => (e.touches ? e.touches[0] : e);
  const el = renderer.domElement;
  el.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY }; auto = false; el.setPointerCapture(e.pointerId); });
  el.addEventListener('pointermove', (e) => {
    if (!drag) return;
    ry += (e.clientX - drag.x) * 0.01;
    rx = Math.max(-1.2, Math.min(1.2, rx + (e.clientY - drag.y) * 0.01));
    drag = { x: e.clientX, y: e.clientY };
  });
  const end = () => { drag = null; };
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  el.addEventListener('wheel', (e) => { e.preventDefault(); zoom = Math.max(0.55, Math.min(2.2, zoom * (e.deltaY < 0 ? 0.9 : 1.1))); }, { passive: false });

  (function loop() {
    if (stop || !document.body.contains(el)) { renderer.dispose(); return; }
    requestAnimationFrame(loop);
    if (auto) ry += 0.006;
    pivot.rotation.set(rx, ry, 0);
    cam.position.set(0, 0, dist * zoom);
    cam.lookAt(0, 0, 0);
    renderer.render(scene, cam);
  })();
}

// ---------- views
const V = {};

V.login = () => {
  let mode = 'login';
  const draw = () => {
    app.innerHTML = `<div class="auth"><div class="hero">${ui('gavel')}</div><h1 class="title" style="text-align:center;font-size:52px">مزادات</h1>
    <p style="text-align:center;color:#fff;font-weight:800;text-shadow:0 2px 0 var(--ink)">زايد على حقائب وكراجات وحاويات مجهولة… اكتشف الكنوز بداخلها، بِعها واصنع ثروتك!</p>
    <div class="herorow">${art('suitcase', 54, { alt: '' })}${art('container', 54, { alt: '' })}${art('chest', 54, { alt: '' })}</div>
    <form id="f" class="panel" style="margin-top:16px"><div class="tabs"><button type="button" data-m="login" class="${mode === 'login' ? 'on' : ''}">تسجيل الدخول</button><button type="button" data-m="register" class="${mode === 'register' ? 'on' : ''}">حساب جديد</button></div>
    ${mode === 'register' ? `<label>اسم المستخدم</label><input class="inp" name="username" required minlength="3" maxlength="20" autocomplete="username">
      <label>البريد الإلكتروني</label><input class="inp" name="email" type="email" required autocomplete="email">`
      : `<label>اسم المستخدم أو البريد</label><input class="inp" name="login" required autocomplete="username">`}
    <label>كلمة المرور</label><input class="inp" name="password" type="password" required minlength="8" autocomplete="${mode === 'login' ? 'current-password' : 'new-password'}">
    <div class="err" id="err"></div><button class="btn pri full xl" id="sb">${mode === 'login' ? 'ادخل اللعبة' : `ابدأ واحصل على ٥٬٠٠٠ ${coin(18)}`}</button>
    <p class="mut small" style="margin-top:12px;text-align:center">العملات والعناصر افتراضية بالكامل ولا يمكن استبدالها بأموال حقيقية.</p></form></div>`;
    app.querySelectorAll('[data-m]').forEach((b) => (b.onclick = () => { mode = b.dataset.m; draw(); }));
    $('#f').onsubmit = async (e) => {
      e.preventDefault(); const fd = Object.fromEntries(new FormData(e.target)); $('#sb').disabled = true; $('#err').textContent = '';
      try {
        const r = await call('/api/auth/' + mode, { body: fd }); saveTokens(r); S.me = r.user; paintHeader(); location.hash = '#/map';
        if (mode === 'register') { toast('مرحباً بك! حصلت على هدية التسجيل', 'gold'); SFX.reward(); setTimeout(tutorial, 900); }
        else if (S.me.daily_available) setTimeout(dailyModal, 900);
      } catch (er) { $('#err').textContent = er.message; $('#sb').disabled = false; }
    };
  };
  draw();
};

function tutorial() {
  modal(`<div class="em">${art('suitcase', 72, { alt: '' })}${art('chest', 72, { alt: '' })}</div><h2 style="justify-content:center">كيف تلعب؟</h2>
    <div class="list" style="text-align:start">
      <div class="li">${ui('map', 'li')}<div class="grow"><b>اختر مدينة من الخريطة</b><div class="small mut">ابدأ من الرياض وافتح مدناً جديدة بالفوز في المزادات</div></div></div>
      <div class="li">${ui('question', 'li')}<div class="grow"><b>افحص المزاد</b><div class="small mut">بعض القطع ظاهرة والباقي مخفي — والقيمة المقدّرة تساعدك</div></div></div>
      <div class="li">${ui('gavel', 'li')}<div class="grow"><b>ارفع لوحتك وزايد</b><div class="small mut">نافس المزايدين قبل «مرة ثالثة… بيعت!»</div></div></div>
      <div class="li">${ui('storage', 'li')}<div class="grow"><b>افتح الغنيمة وبِعها</b><div class="small mut">إذا كانت القيمة أعلى مما دفعت فقد ربحت!</div></div></div>
    </div><button class="btn pri full xl" style="margin-top:14px" data-close id="tgo">هيا نبدأ!</button>`, 'أهلاً بالمزايد الجديد');
  $('#tgo').addEventListener('click', () => { if (S.me?.daily_available) setTimeout(dailyModal, 400); });
}


// ---------- world geography
// Coastlines and cities live in ONE lon/lat space and are projected together,
// so every city lands in its true position instead of a hand-tuned percentage.
const B = { lon0: -18, lon1: 61.5, lat0: 40.5, lat1: 11 };
const VW = 1000, VH = Math.round(VW * (B.lat0 - B.lat1) / (B.lon1 - B.lon0) / Math.cos((B.lat0 + B.lat1) / 2 * Math.PI / 180));
const prj = (lon, lat) => [(lon - B.lon0) / (B.lon1 - B.lon0) * VW, (B.lat0 - lat) / (B.lat0 - B.lat1) * VH];
const ring = (a, close = true) => 'M' + a.map(([x, y]) => prj(x, y).map((n) => n.toFixed(1)).join(',')).join('L') + (close ? 'Z' : '');
const AFRICA = [[-17,11],[-17.4,14.7],[-16.5,16.5],[-16,19.4],[-14.8,21.3],[-13.2,23.7],[-12.9,27.1],[-11.4,28.4],[-9.8,30.4],[-9.3,32.1],[-8.5,33.3],[-7.6,33.6],[-6.8,34],[-6,35.2],[-5,35.4],[-3,35.3],[-1.2,35.7],[0.6,35.8],[3.1,36.8],[5.8,36.9],[8.2,37],[10.2,37.1],[11.1,35.6],[10.7,34],[11.1,33.5],[13.2,32.9],[15.2,32.4],[17.5,31.2],[19.1,30.3],[20.1,32],[21.9,32.9],[24,32.1],[25.2,31.6],[27.2,31.3],[29.9,31.2],[31.2,31.4],[32.3,31.2],[32.6,29.9],[33.6,28],[34.6,27.5],[35.6,24.1],[36.9,22],[37.5,18.6],[39,15.5],[41,14.6],[43.1,12.7],[43.5,11]];
const ARABIA = [[32.6,29.9],[35,28.1],[36.6,25.6],[38,24.1],[39.2,21.5],[40.6,19.5],[41.8,17.5],[42.6,16],[43.3,12.7],[45,12.8],[48.2,14],[51,15.5],[52.2,17],[54,17],[55.2,17.6],[56.3,18.8],[57.8,20.5],[59.8,22.5],[58.6,23.6],[56.4,24.9],[56.2,26.1],[55.3,25.2],[54.4,24.5],[52.6,24.2],[51.6,24.6],[51.5,25.4],[50.8,25.6],[50.2,26.7],[49.6,27.1],[48.8,28.5],[48,29.4],[47.7,30],[47,30.6],[44,33.1],[42,33.6],[40,34.6],[38,36.4],[36,36],[35.5,33.9],[35.1,32.5],[34.5,31.5],[33.5,31.2],[32.3,31.2]];
const EURASIA = [[-10,46],[-10,38],[-6.5,37],[-5.6,36],[-2.1,36.7],[0.9,38.8],[3.3,42.4],[6,43.1],[9,44.4],[12.4,44.2],[13.5,45.7],[16,43.5],[19,42],[21,40],[23,40.5],[26,40],[28.5,40.6],[31,41],[33,36.6],[36,36.5],[38,36.4],[40,34.6],[42,33.6],[44,33.1],[47,30.6],[49,30.2],[52,28],[55,26.5],[56.4,26.6],[57.5,25.6],[59,25.2],[61.5,25.0],[61.5,46]];
const NILE = [[31.2,31.4],[31.1,30.4],[31.2,29.3],[32,27.2],[32.9,25.7],[32.7,24.1],[31.3,22],[30.5,20],[32.5,18],[33,15.6]];
const smoothRing = (a) => {
  const p = a.map(([x, y]) => prj(x, y));
  if (p.length < 3) return ring(a, false);
  let d = `M${p[0][0].toFixed(1)},${p[0][1].toFixed(1)}`;
  for (let i = 0; i < p.length - 1; i++) {
    const q0 = p[i - 1] || p[i], q1 = p[i], q2 = p[i + 1], q3 = p[i + 2] || q2;
    d += `C${(q1[0] + (q2[0] - q0[0]) / 6).toFixed(1)},${(q1[1] + (q2[1] - q0[1]) / 6).toFixed(1)} ${(q2[0] - (q3[0] - q1[0]) / 6).toFixed(1)},${(q2[1] - (q3[1] - q1[1]) / 6).toFixed(1)} ${q2[0].toFixed(1)},${q2[1].toFixed(1)}`;
  }
  return d;
};

// World map: cities are stages connected by a winding road.
V.map = async () => {
  app.innerHTML = `<div class="splash">${ui('map')}<p>جاري تحميل الخريطة…</p></div>`;
  const [map, d] = await Promise.all([loadMap(), call('/api/auctions')]);
  S.skew = d.now - Date.now();
  const cur = [...map].reverse().find((s) => s.unlocked) || map[0];
  const totalStars = map.reduce((t, s) => t + s.stars, 0);
  const geo = map.filter((s) => typeof s.lon === 'number');

  // The route is drawn as straight segments in stage order starting at
  // Riyadh. A smoothed spline through the same stops read as a random
  // squiggle, because the journey order is not a geographic sweep.
  // Stage order is a game progression, not a journey: drawn literally it
  // hops across the map. The ROAD is laid out as a nearest-neighbour tour
  // from Riyadh instead, so it reads as one continuous route. This changes
  // only the line on the map — unlock order is untouched.
  const span = (a, b) => {
    const k = Math.cos(((a.lat + b.lat) / 2) * Math.PI / 180);
    return Math.hypot((a.lon - b.lon) * k, a.lat - b.lat);
  };
  const tour = (() => {
    const left = geo.slice();
    if (!left.length) return [];
    let k = left.findIndex((c) => c.key === 'riyadh');
    let cur = left.splice(k < 0 ? 0 : k, 1)[0];
    const out = [cur];
    while (left.length) {
      let bi = 0, bd = Infinity;
      left.forEach((c, i) => { const d = span(cur, c); if (d < bd) { bd = d; bi = i; } });
      cur = left.splice(bi, 1)[0];
      out.push(cur);
    }
    return out;
  })();
  const road = tour.map((s) => [s.lon, s.lat]);
  // highlight only the legs whose BOTH ends are open
  const legs = [];
  for (let i = 0; i < tour.length - 1; i++) {
    if (tour[i].unlocked && tour[i + 1].unlocked) {
      legs.push([[tour[i].lon, tour[i].lat], [tour[i + 1].lon, tour[i + 1].lat]]);
    }
  }

  app.innerHTML = `<div class="row" style="margin-bottom:10px"><h1 class="title" style="margin:0">خريطة المزادات</h1><span class="pillt" style="font-size:18px">${ui('star')} ${fmt(totalStars)} / ${fmt(map.length * 3)}</span></div>
    <div class="map" id="mapbox">
      <svg class="world" id="world" aria-hidden="true">
        <defs>
          <linearGradient id="mapSand" x1="0" y1="0" x2=".15" y2="1">
            <stop offset="0" stop-color="#ffdf9e"/><stop offset="1" stop-color="#e8b86a"/></linearGradient>
          <linearGradient id="mapSea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#2f8fd0"/><stop offset="1" stop-color="#1b5f96"/></linearGradient>
        </defs>
        <rect class="sea" x="-400" y="-400" width="${VW + 800}" height="${VH + 800}"/>
        <path class="shore" d="${ring(AFRICA)}"/>
        <path class="shore" d="${ring(ARABIA)}"/>
        <path class="shore" d="${ring(EURASIA)}"/>
        <path class="land eu" d="${ring(EURASIA)}"/>
        <path class="land" d="${ring(AFRICA)}"/>
        <path class="land" d="${ring(ARABIA)}"/>
        <path class="water" d="${ring(NILE, false)}"/>
        <path class="road" d="${ring(road, false)}"/>
        ${legs.map((g) => `<path class="road-done" d="${ring(g, false)}"/>`).join('')}
      </svg>
      <div class="mapctl">
        <button id="zin" title="تكبير">+</button>
        <button id="zout" title="تصغير">−</button>
        <button id="zfit" title="الخريطة كاملة">⤢</button>
      </div>
      ${geo.map((s) => `<a class="node ${s.unlocked ? '' : 'locked'} ${s.key === cur.key ? 'cur' : ''}" data-lon="${s.lon}" data-lat="${s.lat}" href="${s.unlocked ? '#/stage/' + s.key : '#/map'}" data-locked="${s.unlocked ? '' : s.index}">
        <span class="pin">${art(s.sprite, 44, { fallback: s.icon, alt: s.ar })}<span class="num">${fmt(s.index)}</span>${s.unlocked && s.live ? `<span class="live">● ${fmt(s.live)}</span>` : ''}${s.unlocked ? '' : ui('lock', 'pinlock')}</span>
        <span class="lbl">${s.ar}</span><span class="starrow">${s.unlocked ? stars(s.stars) : ''}</span></a>`).join('')}
    </div>
    <div class="panel" style="margin-top:16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      ${art(cur.sprite, 64, { fallback: cur.icon, alt: cur.ar })}<div style="flex:1;min-width:180px"><b class="disp" style="font-size:24px">المرحلة ${fmt(cur.index)}: ${cur.ar}</b>
      <div class="progress" style="background:#ddd"><i style="width:${Math.min(100, (cur.wins / cur.goal) * 100)}%"></i><span>${fmt(Math.min(cur.wins, cur.goal))} / ${fmt(cur.goal)} فوز ${cur.index < map.length ? 'لفتح المدينة التالية' : ''}</span></div></div>
      <a class="btn pri xl" href="#/stage/${cur.key}">العب الآن ▶</a></div>
    ${S.me.daily_available ? `<button class="btn ok full" id="dly" style="margin-top:14px">استلم المكافأة اليومية</button>` : ''}
    <h2 class="title">مزادات مباشرة في مدنك</h2>
    <div class="grid">${d.live.filter((a) => unlocked(a.location)).slice(0, 6).map(lotCard).join('') || '<div class="empty">لا توجد مزادات مباشرة حالياً</div>'}</div>`;

  // ---- zoom & pan -------------------------------------------------------
  // The viewBox is built to the CONTAINER's aspect ratio, so 'meet' and
  // 'slice' agree and projected coords map to container % linearly. Without
  // that, the SVG letterboxes and the HTML pins drift off their cities.
  const box = $('#mapbox'), svg = $('#world'), nodes = [...app.querySelectorAll('.node')];
  let z = 1, cx = VW / 2, cy = VH / 2, fitW = VW, fitH = VH;

  function measure() {
    const r = box.getBoundingClientRect(), A = r.width / Math.max(r.height, 1);
    if (VW / VH > A) { fitW = VW; fitH = VW / A; } else { fitH = VH; fitW = VH * A; }
  }
  function draw() {
    const w = fitW / z, h = fitH / z;
    const maxX = VW + w * 0.25, maxY = VH + h * 0.25;
    cx = Math.max(-w * 0.25, Math.min(maxX, cx));
    cy = Math.max(-h * 0.25, Math.min(maxY, cy));
    const x0 = cx - w / 2, y0 = cy - h / 2;
    svg.setAttribute('viewBox', `${x0.toFixed(1)} ${y0.toFixed(1)} ${w.toFixed(1)} ${h.toFixed(1)}`);
    box.style.setProperty('--ns', Math.max(0.46, Math.min(1.25, 0.50 * Math.sqrt(z))).toFixed(2));
    // Place pins, then push a label down when it would land on a neighbour's.
    // Marrakesh/Casablanca and Amman/Damascus genuinely sit a pin-width apart.
    const placed = [];
    const r = box.getBoundingClientRect();
    for (const n of nodes) {
      const [px, py] = prj(+n.dataset.lon, +n.dataset.lat);
      const fx = (px - x0) / w, fy = (py - y0) / h;
      n.style.left = (fx * 100).toFixed(2) + '%';
      n.style.top = (fy * 100).toFixed(2) + '%';
      const sx = fx * r.width, sy = fy * r.height;
      const clash = placed.some((q) => Math.abs(q[0] - sx) < 54 && Math.abs(q[1] - sy) < 34);
      n.classList.toggle('stagger', clash);
      placed.push([sx, sy]);
    }
  }
  const fit = () => { measure(); z = 1; cx = VW / 2; cy = VH / 2; draw(); };
  const zoom = (f, ox, oy) => {
    const nz = Math.max(1, Math.min(6, z * f));
    if (nz === z) return;
    if (ox != null) {            // keep the point under the cursor fixed
      const w = fitW / z, h = fitH / z, x0 = cx - w / 2, y0 = cy - h / 2;
      const wx = x0 + ox * w, wy = y0 + oy * h;
      cx = wx - (wx - cx) * (z / nz); cy = wy - (wy - cy) * (z / nz);
    }
    z = nz; draw();
  };
  const anchor = () => {
    if (typeof cur.lon !== 'number') return [null, null];
    const w = fitW / z, h = fitH / z, x0 = cx - w / 2, y0 = cy - h / 2;
    const [px, py] = prj(cur.lon, cur.lat);
    return [(px - x0) / w, (py - y0) / h];
  };
  $('#zin').onclick = (e) => { e.preventDefault(); zoom(1.5, ...anchor()); };
  $('#zout').onclick = (e) => { e.preventDefault(); zoom(1 / 1.5, ...anchor()); };
  $('#zfit').onclick = (e) => { e.preventDefault(); fit(); };
  box.addEventListener('wheel', (e) => {
    e.preventDefault();
    const r = box.getBoundingClientRect();
    zoom(e.deltaY < 0 ? 1.18 : 1 / 1.18, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
  }, { passive: false });

  let drag = null, moved = 0;
  const pt = (e) => (e.touches ? e.touches[0] : e);
  const dist = (e) => Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
  let pinch = 0;
  const down = (e) => {
    if (e.touches && e.touches.length === 2) { pinch = dist(e); drag = null; return; }
    const q = pt(e); drag = { x: q.clientX, y: q.clientY }; moved = 0;
  };
  const move = (e) => {
    if (e.touches && e.touches.length === 2 && pinch) {
      e.preventDefault(); const dn = dist(e); zoom(dn / pinch); pinch = dn; return;
    }
    if (!drag) return;
    const q = pt(e), r = box.getBoundingClientRect();
    const dx = q.clientX - drag.x, dy = q.clientY - drag.y;
    moved += Math.abs(dx) + Math.abs(dy);
    cx -= dx / r.width * (fitW / z); cy -= dy / r.height * (fitH / z);
    drag = { x: q.clientX, y: q.clientY };
    if (moved > 6) { e.preventDefault(); box.classList.add('grabbing'); }
    draw();
  };
  const up = () => { drag = null; pinch = 0; box.classList.remove('grabbing'); };
  box.addEventListener('mousedown', down); addEventListener('mousemove', move); addEventListener('mouseup', up);
  box.addEventListener('touchstart', down, { passive: true });
  box.addEventListener('touchmove', move, { passive: false });
  addEventListener('touchend', up);
  // a drag that ends on a pin must not also navigate
  nodes.forEach((n) => n.addEventListener('click', (e) => { if (moved > 6) { e.preventDefault(); e.stopPropagation(); } }, true));

  fit();
  addEventListener('resize', fit);

  app.querySelectorAll('[data-locked]').forEach((n) => n.dataset.locked && (n.onclick = (e) => {
    e.preventDefault(); const s = map[+n.dataset.locked - 1], p = map[+n.dataset.locked - 2];
    toast(`افتح ${s.ar} بالفوز بـ ${fmt(p.goal)} مزادات في ${p.ar}`, 'bad');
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
    <div class="stage-hero" style="margin-top:12px;--c1:${st.c1};--c2:${st.c2}"><span class="big">${art(st.sprite, 190, { fallback: st.icon, alt: '' })}</span>
      <div class="row" style="justify-content:flex-start;gap:10px">${art(st.sprite, 62, { fallback: st.icon, alt: st.ar })}
      <div><div class="disp" style="font-size:18px;text-shadow:0 2px 0 var(--ink)">المرحلة ${fmt(st.index)}</div><h1>${st.ar}</h1></div>
      <span class="disp" style="margin-inline-start:auto;font-size:26px;filter:drop-shadow(0 2px 0 var(--ink))">${starStr(st.stars)}</span></div>
      <div class="disp lotrow" style="text-shadow:0 2px 0 var(--ink);margin-top:6px">المزادات هنا: ${st.lots.map((t) => art(lotOf(t).sprite, 26, { fallback: lotOf(t).icon, cls: 'inl' }) + ' ' + lotOf(t).ar).join(' · ')}</div>
      <div class="progress"><i style="width:${Math.min(100, (st.wins / st.goal) * 100)}%"></i><span>${fmt(st.wins)} / ${fmt(st.goal)} فوز ${st.done ? '— مكتملة' : ''}</span></div></div>
    ${!st.unlocked ? `<div class="empty" style="margin-top:14px">${ui('lock')} هذه المدينة مقفلة</div>` : ''}
    <h2 class="title"><span class="dot live"></span> مباشر الآن</h2><div class="grid">${d.live.map(lotCard).join('') || '<div class="empty">ستبدأ مزادات جديدة خلال لحظات…</div>'}</div>
    ${d.upcoming.length ? `<h2 class="title">قريباً</h2><div class="grid">${d.upcoming.map(lotCard).join('')}</div>` : ''}
    ${d.ended.length ? `<h2 class="title">انتهت مؤخراً</h2><div class="grid">${d.ended.map(lotCard).join('')}</div>` : ''}`;
  clearTimeout(S.lobbyT); S.lobbyT = setTimeout(() => { if (location.hash === '#/stage/' + key) render(); }, 15000);
};

function dailyModal() {
  const s = S.me.last_daily && new Date(Date.now() - 864e5).toISOString().slice(0, 10) === S.me.last_daily ? Math.min(S.me.daily_streak + 1, 7) : 1;
  modal(`<div class="em">${art('chest', 86, { alt: '' })}</div><p class="mut" style="font-weight:700">ادخل يومياً لزيادة مكافأتك حتى اليوم السابع!</p>
    <div class="days">${[1, 2, 3, 4, 5, 6, 7].map((d) => `<div class="${d <= s ? 'on' : ''}">يوم ${fmt(d)}<br>${coin(14)}${fmt(400 + d * 100)}</div>`).join('')}</div>
    <button class="btn ok full xl" id="claim">استلم ${coin(18)} ${fmt(400 + s * 100)}</button><div class="err" id="cerr"></div>`, 'المكافأة اليومية');
  $('#claim').onclick = async () => {
    try { const r = await call('/api/daily', { method: 'POST' }); S.me = r.user; paintHeader(); closeModal(); SFX.reward(); confetti(); toast(`+${fmt(r.amount)}`, 'gold'); if (/map/.test(location.hash)) render(); }
    catch (e) { $('#cerr').textContent = e.message; }
  };
}

V.room = async (id) => {
  let st = null, pending = null, rid = 0, tries = 0, endedShown = false, alive = true, up = null, lastCall = '';
  app.innerHTML = `<div class="splash">${ui('gavel')}<p>جاري الدخول إلى قاعة المزاد…</p></div>`;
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
          if (ev.name !== S.me.username) { if (ev.outbid === S.me.username) { SFX.outbid(); toast(`${ev.name} زايد عليك!`, 'bad'); loadMe(); } else SFX.rival(); }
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
    if (a.status === 'ended') txt = a.winner_name ? 'بيعت!' : 'لم تُبع';
    else if (a.status === 'open' && a.starts_at <= now() && left <= 10000 && left > 0) txt = left > 6700 ? 'مرة أولى!' : left > 3400 ? 'مرة ثانية!' : 'مرة ثالثة…';
    if (txt !== lastCall) { lastCall = txt; el.innerHTML = txt ? `<div class="call">${txt}</div>` : ''; if (txt) SFX.gavel(); }
  };
  const endScreen = async () => {
    const a = st.a, mine = a.winner_name === S.me.username, joined = st.bids.some((b) => b.name === S.me.username);
    if (!mine && !joined) return;
    const total = st.lot.reduce((s, i) => s + (i.value || 0), 0), paid = a.final_price || 0, profit = total - paid;
    const cards = st.lot.map((i, k) => `<div class="flip r-${i.rarity}" id="fl${k}"><div class="in"><div class="f">${ui('question')}</div><div class="b"><div class="e">${art(i.sprite, 64, { fallback: i.icon, alt: i.name })}</div><div class="n">${esc(i.name)}</div><span class="chip" style="font-size:11px">${i.cond_ar || ''}</span><div class="v">${coin(15)} ${fmt(i.value)}</div></div></div></div>`).join('');
    if (mine) {
      SFX.win(); confetti();
      modal(`<p style="font-weight:800">فزت بـ ${art(lotOf(a.lot_type).sprite, 26, { cls: 'inl' })} ${lotOf(a.lot_type).ar} مقابل <span class="price">${coin(17)} ${fmt(paid)}</span></p>
        <div class="reveal-grid">${cards}</div>
        <div id="sum" style="opacity:0;transition:opacity .4s"><div class="summary"><div><span class="small">القيمة</span><b class="price">${fmt(total)}</b></div><div><span class="small">دفعت</span><b>${fmt(paid)}</b></div><div><span class="small">${profit >= 0 ? 'الربح' : 'الخسارة'}</span><b class="${profit >= 0 ? 'pos' : 'neg'}">${profit >= 0 ? '+' : '−'}${fmt(Math.abs(profit))}</b></div></div>
        <div class="row" style="margin-top:14px"><button class="btn" data-close>احتفظ بها</button><button class="btn ok" id="sellall">بيع الكل ${coin(16)} ${fmt(total)}</button></div></div>
        <button class="btn pri full xl" id="openit" style="margin-top:6px">افتح الغنيمة!</button>`, 'مبروك!');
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
        const r = await call('/api/inventory/sell', { body: { ids } }); S.me = r.user; paintHeader(); closeModal(); SFX.coin(); toast(`بعت ${fmt(r.sold)} قطع بـ ${fmt(r.amount)}`, 'gold');
      };
      const before = (S.map || []).filter((s) => s.unlocked).length;
      await loadMe(); await loadMap();
      const opened = S.map.filter((s) => s.unlocked);
      if (opened.length > before) setTimeout(() => { const n = opened[opened.length - 1]; toast(`فتحت مدينة جديدة: ${n.ar}!`, 'gold'); SFX.reward(); }, 2500);
    } else {
      SFX.lose();
      modal(`<p style="font-weight:800">فاز <b>${esc(a.winner_name || 'لا أحد')}</b> بسعر ${coin(17)} ${fmt(paid)}</p><p class="mut">هذا ما كان بداخلها:</p>
        <div class="reveal-grid">${cards.replace(/class="flip /g, 'class="flip open ')}</div>
        <p class="disp" style="font-size:20px">القيمة الحقيقية ${coin(18)} ${fmt(total)} ${total < paid ? '— خسر الفائز!' : '— صفقة رابحة للفائز'}</p>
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
    if (!people.some((b) => b.name === S.me.username)) people.push({ name: S.me.username, avatar: S.me.avatar, sprite: S.me.sprite, paddle: S.me.paddle });
    const fresh = up && Date.now() - up.at < 1600;
    const bidders = `<div class="bidders">${people.map((b) => bidderHtml(b, { top: b.name === a.top_name, up: fresh && up.name === b.name, me: b.name === S.me.username, bubble: fresh && up.name === b.name ? up.amount : 0 })).join('')}</div>`;
    const lot = a.status === 'open' ? st.lot : st.lot.map((i) => ({ ...i, visible: true }));
    app.innerHTML = `<div class="row"><a href="#/stage/${a.location}" class="btn sm">→ ${stg ? stg.ar : 'رجوع'}</a><span class="pillt">${fmt(st.viewers)} مشاهد</span></div>
    <div class="room-wrap" style="margin-top:12px">
      <div>${scene(a.lot_type, lot, { big: true, price: a.final_price || a.current_bid || a.start_price, bump: prev && prev.a.current_bid !== a.current_bid, extra: bidders + '<div id="call"></div>' })}</div>
      <div class="panel">
        <div class="row"><h1 style="margin:0">${art(L.sprite, 34, { fallback: L.icon, cls: 'inl' })} ${L.ar}</h1>${a.featured ? `<span class="chip" style="background:var(--gold)">${ui('star')} مميز</span>` : ''}</div>
        <div class="hint" style="margin:8px 0">القيمة المقدّرة: <b class="price">${coin(16)} ${fmt(a.est_min)} – ${fmt(a.est_max)}</b></div>
        <div class="row"><span>${fmt(st.lot.length)} قطع — ${fmt(st.lot.filter((i) => !i.visible).length)} مخفية</span><span class="mut">${fmt(a.bidders)} زايدوا</span></div>
        <div style="text-align:center;margin:12px 0 4px">
          ${a.status === 'ended' ? `<div class="bigcd disp">انتهى</div><p class="disp" style="font-size:22px">${a.winner_name ? `${ui('trophy')} ${esc(a.winner_name)} — ${coin(18)} ${fmt(a.final_price)}` : 'لم يُبَع'}</p>${a.total_value ? `<p>القيمة الحقيقية: <b class="price">${coin(16)} ${fmt(a.total_value)}</b></p>` : ''}`
          : a.status === 'cancelled' ? '<div class="bigcd disp">أُلغي</div>'
          : `<div class="bigcd disp"><span class="cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></span></div>
             <div style="margin-top:6px;font-weight:800">${a.top_name ? (mine ? '<span class="pos">أنت صاحب أعلى مزايدة!</span>' : `أعلى مزايدة: ${art(a.top_sprite, 26, { fallback: a.top_avatar, cls: 'inl' })} <b>${esc(a.top_name)}</b>`) : 'لا مزايدات بعد — كن الأول!'}</div>`}
        </div>
        ${a.status === 'open' ? `
          <div class="row"><span class="mut">رصيدك المتاح</span><b>${coin(16)} ${fmt(S.me.available)}</b></div>
          <div class="bidbtns">${[min, min + a.increment * 2, min + a.increment * 5].map((v, k) => `<button class="btn ${k ? 'blue' : ''}" data-bid="${v}" ${dis || v > avail ? 'disabled' : ''}>${k ? '+' + fmt(v - (a.current_bid || 0)) : fmt(v)}</button>`).join('')}</div>
          <button class="btn pri full xl" data-bid="${min}" ${dis || min > avail ? 'disabled' : ''}>${pending ? '<span class="spin"></span> جارٍ…' : locked ? ui('lock') + ' المدينة مقفلة' : mine ? 'أنت في الصدارة' : live ? `زايد ${fmt(min)}` : 'لم يبدأ المزاد بعد'}</button>
          ${min > avail && !mine && live && !locked ? '<p class="err">رصيدك غير كافٍ. بِع بعض القطع من مخزنك أو استلم مكافأتك اليومية.</p>' : ''}` : `<a class="btn pri full" href="#/stage/${a.location}">مزادات أخرى</a>`}
        <h2 style="font-size:20px;margin:16px 0 8px">المزايدات</h2>
        <div class="feed">${st.bids.length ? st.bids.map((b) => `<div><span class="avatar sm">${art(b.sprite || 'char_ghutra', 30, { fallback: b.avatar, alt: '' })}</span>${b.name === S.me.username ? '<span class="pos">أنت</span>' : esc(b.name)}<b>${coin(15)} ${fmt(b.amount)}</b></div>`).join('') : '<p class="mut small">لا توجد مزايدات بعد</p>'}</div>
      </div>
    </div>`;
    lastCall = ''; S.roomTick();
    app.querySelectorAll('[data-bid]').forEach((b) => (b.onclick = () => bid(+b.dataset.bid)));
    if (fresh) setTimeout(() => { if (up && Date.now() - up.at >= 1600) draw(); }, 1700);
  };
  S.cleanup = () => { alive = false; S.roomTick = null; try { S.ws?.close(); } catch {} S.ws = null; };
  connect();
};


// ---------- مدينتي: a village you build on, not a list of cards
// Plots are laid out on staggered rows and scaled by depth, so the city reads
// as a place rather than a grid. A plot's index in the array picks its spot.
// ---- isometric city map -------------------------------------------------
// A 10x13 tile grid: one-tile roads on every third row and column, leaving
// twelve 2x2 blocks for plots, on a landmass raised above the water to the
// west. Tiles paint back to front by (r+c) so the extruded sides overlap the
// right way round, and buildings join that same ordering.
// The city sits in open desert, not on an island: tiles are generated well
// past the viewBox on every side so the sand runs off the edges of the frame
// and reads as part of a much larger land. Only the plot blocks are raised,
// which gives each block a kerb; everything else is flat ground.
const ISO = { tw: 58, th: 29, kerb: 8, r0: -9, r1: 23, c0: -12, c1: 29 };
const GRID = { r: 12, c: 15 };           // last road row / column
const BCOLS = 5;                          // blocks across
const OASIS = { r: 18, c: 2, rad: 2.8 };  // a little water out in the sand
const BLOCKS = [];
for (let i = 0; i < 4; i++) for (let j = 0; j < BCOLS; j++) BLOCKS.push({ r: 1 + i * 3, c: 1 + j * 3 });

const isoAt = (r, c) => ({ x: (c - r) * ISO.tw / 2, y: (c + r) * ISO.th / 2 });

// Where each building's display slots sit, as fractions of its sprite box.
// Written by the render pipeline, so the anchors always match the art.
let _slots = null;
async function slotMap() {
  if (!_slots) {
    try {
      _slots = await fetch(`${ART}slots.json?v=${BUILD}`).then((r) => r.json());
    } catch (e) { _slots = {}; }
  }
  return _slots;
}
const hash2 = (r, c) => Math.abs(((r * 73856093) ^ (c * 19349663)) % 1000);

function tileKind(r, c) {
  // The city grid is tested first: nothing may take tiles from inside it.
  if (r >= 0 && r <= GRID.r && c >= 0 && c <= GRID.c) {
    return (r % 3 === 0 || c % 3 === 0) ? 'road' : 'plot';
  }
  const od = Math.hypot((r - OASIS.r) * 0.9, c - OASIS.c);
  if (od < OASIS.rad) return 'oasis';
  if (od < OASIS.rad + 1.1) return 'wet';
  const n = hash2(r, c);
  if (n % 100 < 15) return 'dune';
  if (n % 100 < 24) return 'scrub';
  return 'sand';
}

const blockOf = (r, c) => Math.floor((r - 1) / 3) * BCOLS + Math.floor((c - 1) / 3);

function diamond(x, y, w, h) {
  return `${x},${y - h} ${x + w},${y} ${x},${y + h} ${x - w},${y}`;
}

// top colour, kerb colour, height off the ground
function tileStyle(kind, r, c) {
  const alt = (r + c) % 2 === 0;
  switch (kind) {
    case 'road':  return ['#8d8472', '#6d6557', 0];
    case 'plot':  return [alt ? '#cfae74' : '#c8a76d', '#9a7d4c', ISO.kerb];
    case 'lawn':  return [alt ? '#d9bd86' : '#d2b57d', '#a2854f', ISO.kerb];
    case 'dune':  return [alt ? '#f0d79c' : '#ecd194', '#c9ad75', 0];
    case 'scrub': return [alt ? '#d8bc82' : '#d2b579', '#b0935e', 0];
    case 'oasis': return ['#2f9fd0', '#2f9fd0', 0];
    case 'wet':   return [alt ? '#cdc07f' : '#c6b877', '#a3965f', 0];
    default:      return [alt ? '#e6c98c' : '#e0c284', '#bfa066', 0];
  }
}

function tileSvg(r, c, kind) {
  const { x, y } = isoAt(r, c);
  const hw = ISO.tw / 2, hh = ISO.th / 2;
  const [top, side, L] = tileStyle(kind, r, c);
  if (kind === 'oasis') {
    const sh = hash2(r, c) % 3;
    return `<polygon points="${diamond(x, y, hw, hh)}" fill="${sh === 0 ? '#2f9fd0' : sh === 1 ? '#35aadd' : '#2b93c2'}"/>`;
  }
  if (!L) return `<polygon points="${diamond(x, y, hw, hh)}" fill="${top}"/>`;
  return `<polygon points="${x - hw},${y - L} ${x},${y + hh - L} ${x},${y + hh} ${x - hw},${y}" fill="${side}"/>
    <polygon points="${x + hw},${y - L} ${x},${y + hh - L} ${x},${y + hh} ${x + hw},${y}" fill="${side}" opacity=".82"/>
    <polygon points="${diamond(x, y - L, hw, hh)}" fill="${top}"/>`;
}

// A date palm: curved trunk with ringed segments and six fronds.
function palmSvg(r, c, lush) {
  const { x, y } = isoAt(r, c);
  const n = hash2(r, c);
  const ox = ((n % 13) - 6) * 1.7, oy = ((n % 7) - 3) * 1.2;
  const sc = (lush ? 0.95 : 0.78) + (n % 5) * 0.07;
  const lean = ((n % 9) - 4) * 1.4;
  const fronds = [];
  for (let i = 0; i < 6; i++) {
    const a = -Math.PI + (i * Math.PI) / 5;
    const dx = Math.cos(a) * 17, dy = Math.sin(a) * 8 - 4;
    fronds.push(`<path d="M0,-34 Q${(dx * 0.6).toFixed(1)},${(-36 + dy * 0.5).toFixed(1)} ${dx.toFixed(1)},${(-32 + dy).toFixed(1)}"
      stroke="${i % 2 ? '#2f7a34' : '#3a8f3c'}" stroke-width="5.5" stroke-linecap="round" fill="none"/>`);
  }
  return `<g transform="translate(${(x + ox).toFixed(1)} ${(y + oy).toFixed(1)}) scale(${sc.toFixed(2)})">
    <ellipse cx="0" cy="2" rx="11" ry="4.5" fill="#000" opacity=".15"/>
    <path d="M0,0 Q${(lean * 0.5).toFixed(1)},-18 ${lean.toFixed(1)},-33" stroke="#7a5a2e" stroke-width="5.5"
      stroke-linecap="round" fill="none"/>
    <g transform="translate(${lean.toFixed(1)} 1)">${fronds.join('')}
      <circle cx="0" cy="-33" r="3.4" fill="#8a6a34"/>
      <circle cx="4" cy="-30" r="2.1" fill="#c9821f"/><circle cx="-4" cy="-30" r="2.1" fill="#c9821f"/></g></g>`;
}

// low desert shrub, for the scrub tiles
function shrubSvg(r, c) {
  const { x, y } = isoAt(r, c);
  const n = hash2(r, c);
  const ox = ((n % 11) - 5) * 1.9, oy = ((n % 5) - 2) * 1.3, sc = 0.7 + (n % 4) * 0.12;
  return `<g transform="translate(${(x + ox).toFixed(1)} ${(y + oy).toFixed(1)}) scale(${sc.toFixed(2)})">
    <ellipse cx="0" cy="1" rx="8" ry="3" fill="#000" opacity=".12"/>
    <circle cx="-4" cy="-5" r="5" fill="#8a9a4e"/><circle cx="4" cy="-5" r="4.6" fill="#7d8c45"/>
    <circle cx="0" cy="-9" r="5.2" fill="#96a655"/></g>`;
}

// a rock, so the empty sand is not uniform
function rockSvg(r, c) {
  const { x, y } = isoAt(r, c);
  const n = hash2(r, c);
  const ox = ((n % 9) - 4) * 2.1, sc = 0.6 + (n % 4) * 0.14;
  return `<g transform="translate(${(x + ox).toFixed(1)} ${y.toFixed(1)}) scale(${sc.toFixed(2)})">
    <ellipse cx="0" cy="1" rx="9" ry="3.4" fill="#000" opacity=".12"/>
    <path d="M-8,0 L-5,-7 L2,-9 L8,-3 L6,0 Z" fill="#b09a78"/>
    <path d="M-5,-7 L2,-9 L3,-4 L-3,-3 Z" fill="#c6b08c"/></g>`;
}

function roadMarkSvg(r, c) {
  const { x, y } = isoAt(r, c);
  const hw = ISO.tw / 2, hh = ISO.th / 2;
  const along = (r % 3 === 0);
  const p = along
    ? `${x - hw * 0.5},${y + hh * 0.5} ${x + hw * 0.5},${y - hh * 0.5}`
    : `${x - hw * 0.5},${y - hh * 0.5} ${x + hw * 0.5},${y + hh * 0.5}`;
  return `<polyline points="${p}" stroke="#efe6cd" stroke-width="2.2" stroke-dasharray="6 7" fill="none" opacity=".5"/>`;
}

V.city = async () => {
  app.innerHTML = `<div class="splash">${ui('city')}<p>جاري تحميل مدينتك…</p></div>`;
  const [c, inv, SL] = await Promise.all([call('/api/city'), call('/api/inventory'), slotMap()]);
  const VEN = S.meta.venues || {};
  const free = () => inv.filter((i) => !i.sold_at && !i.plot_id);

  // ---- paint the map, back to front ----
  const items = [];                       // { d: depth, svg }
  for (let r = ISO.r0; r <= ISO.r1; r++) {
    for (let cc = ISO.c0; cc <= ISO.c1; cc++) {
      const kind = tileKind(r, cc);
      const plot = kind === 'plot';
      const bi = plot ? blockOf(r, cc) : -1;
      const owned = plot && c.plots[bi];
      const draw = plot ? (owned ? 'lawn' : 'plot') : kind;
      items.push({ d: r + cc, svg: tileSvg(r, cc, draw) });
      if (kind === 'road') items.push({ d: r + cc + 0.1, svg: roadMarkSvg(r, cc) });
      const n = hash2(r, cc);
      // palms cluster round the water and thin out into open sand
      if (kind === 'wet' && n % 100 < 62) items.push({ d: r + cc + 0.2, svg: palmSvg(r, cc, true) });
      else if (kind === 'dune' && n % 100 < 7) items.push({ d: r + cc + 0.2, svg: palmSvg(r, cc, false) });
      else if (kind === 'scrub' && n % 100 < 55) items.push({ d: r + cc + 0.2, svg: shrubSvg(r, cc) });
      else if (kind === 'sand' && n % 100 < 7) items.push({ d: r + cc + 0.2, svg: rockSvg(r, cc) });
      else if (kind === 'sand' && n % 100 < 11) items.push({ d: r + cc + 0.2, svg: palmSvg(r, cc, false) });
    }
  }

  // ---- buildings and empty-plot markers, one per block ----
  // Names and badges go in a separate layer drawn after every tile: in the
  // back-to-front pass a label would be painted over by the block in front.
  const labels = [];
  BLOCKS.forEach((b, i) => {
    const { x, y } = isoAt(b.r + 0.5, b.c + 0.5);
    const top = y - ISO.kerb;
    const d = (b.r + 1) + (b.c + 1) + 0.5;        // in front of its own tiles
    const p = c.plots[i];
    const chip = (cx, cy, w, text, fill, cls) => `<g class="ilbl" data-lx="${cx.toFixed(0)}" data-ly="${cy.toFixed(0)}" transform="translate(${cx.toFixed(0)} ${cy.toFixed(0)})">
      <rect x="${-w / 2}" y="-11" width="${w}" height="21" rx="10" fill="${fill}" stroke="#2b1c0d" stroke-width="2.2"/>
      <text y="4" class="${cls}">${text}</text></g>`;

    if (!p) {
      items.push({ d, svg: `<g class="iplot empty" data-shop="${i}">
        <polygon points="${diamond(x, top, ISO.tw * 0.84, ISO.th * 0.84)}" fill="none"
          stroke="#fff3cf" stroke-width="2.6" stroke-dasharray="7 6" opacity=".9"/>
        <g class="ilbl" data-lx="${x.toFixed(0)}" data-ly="${(top - 10).toFixed(0)}" transform="translate(${x.toFixed(0)} ${(top - 10).toFixed(0)})">
          <circle r="12" fill="#f5c53d" stroke="#2b1c0d" stroke-width="2.2"/>
          <text y="6" class="iplus">+</text></g></g>` });
      return;
    }
    const v = VEN[p.venue] || { ar: p.venue };
    const land = v.kind === 'landmark';
    const w = ISO.tw * 2.15;
    const full = !land && p.items.length >= p.cap;
    // the building's sprite box, which the slot fractions are relative to
    const bx = x - w / 2, by = top - w * 0.70;
    const anchors = land ? [] : (SL[`bld_${p.venue}`] || []);
    // Furthest slot first, so a nearer item overlaps the one behind it the
    // way the building's own geometry does.
    const placed = p.items.map((it, k) => ({ it, a: anchors[k] }))
      .filter((o) => o.a)
      .sort((m, n) => (m.a.y + m.a.x) - (n.a.y + n.a.x))
      .map(({ it, a }) => {
        const sw = a.w * w * 1.72;        // the sprite fills its bay without spilling out
        return `<image href="${ART}${it.sprite}.webp?v=${BUILD}"
          x="${(bx + a.x * w - sw / 2).toFixed(1)}" y="${(by + a.y * w - sw * 0.56).toFixed(1)}"
          width="${sw.toFixed(1)}" height="${sw.toFixed(1)}"/>`;
      }).join('');
    items.push({ d, svg: `<g class="iplot built" data-plot="${p.id}">
      <ellipse cx="${x}" cy="${top + 4}" rx="${(ISO.tw * 0.8).toFixed(0)}" ry="${(ISO.th * 0.7).toFixed(0)}" fill="#000" opacity=".18"/>
      <image href="${ART}${land ? v.sprite : `bld_${p.venue}`}.webp?v=${BUILD}" x="${bx.toFixed(1)}" y="${by.toFixed(1)}"
        width="${w.toFixed(0)}" height="${w.toFixed(0)}"/>${placed}</g>` });
    labels.push(chip(x, top + 28, Math.max(58, v.ar.length * 8.4 + 18), esc(v.ar), '#fdf6e2', 'ilabel dark')
      + chip(x + ISO.tw * 0.84, top + 4, land ? 42 : 36,
             land ? `+${Math.round((v.boost || 0) * 100)}%` : `${fmt(p.items.length)}/${fmt(p.cap)}`,
             land ? '#f0a92f' : (full ? '#e2663f' : '#49c9b4'), 'icap'));
  });

  items.sort((m, n) => m.d - n.d);

  // ---- frame the city, so the desert runs off every edge ----
  const g0 = isoAt(0, 0), g1 = isoAt(GRID.r, GRID.c);
  const gl = isoAt(GRID.r, 0), gr = isoAt(0, GRID.c);
  const pad = 58;
  const FULL = {
    x: gl.x - ISO.tw / 2 - pad, y: g0.y - ISO.th - pad - 44,
    w: (gr.x - gl.x) + ISO.tw + pad * 2,
    h: (g1.y - g0.y) + ISO.th * 2 + pad * 2 + 44,
  };
  // Open close in, centred on whatever the player has built (or on the first
  // free plots if they have nothing yet), rather than on the whole desert.
  const focusOn = c.plots.length ? c.plots.map((_, i) => BLOCKS[i]).filter(Boolean) : BLOCKS.slice(0, 6);
  const fc = focusOn.reduce((a, b) => ({ r: a.r + b.r / focusOn.length, c: a.c + b.c / focusOn.length }), { r: 0, c: 0 });
  const fp = isoAt(fc.r + 1, fc.c + 1);
  const CLOSE_W = FULL.w * 0.62;
  const VB = {
    x: fp.x - CLOSE_W / 2, y: fp.y - (CLOSE_W * FULL.h / FULL.w) / 2,
    w: CLOSE_W, h: CLOSE_W * FULL.h / FULL.w,
  };

  app.innerHTML = `<h1 class="title">مدينتي</h1>
    <div class="stats">
      <div class="stat">قيمة المدينة<b class="price">${coin(16)} ${fmt(c.cityValue)}</b></div>
      <div class="stat">الزيادة من العرض<b class="pos">+${fmt(c.bonus)}</b></div>
      ${c.boost ? `<div class="stat">المعالم<b class="pos">+${Math.round(c.boost * 100)}%</b></div>` : ''}
      <div class="stat">الأماكن<b>${fmt(c.used)} / ${fmt(c.capacity)}</b></div>
    </div>
    <div class="isowrap">
      <svg id="isomap" viewBox="${VB.x.toFixed(0)} ${VB.y.toFixed(0)} ${VB.w.toFixed(0)} ${VB.h.toFixed(0)}"
           preserveAspectRatio="xMidYMid slice">
        <defs><linearGradient id="dunes" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f1d9a4"/><stop offset="100%" stop-color="#dcbd7c"/>
        </linearGradient></defs>
        <rect x="${FULL.x.toFixed(0)}" y="${FULL.y.toFixed(0)}" width="${FULL.w.toFixed(0)}" height="${FULL.h.toFixed(0)}" fill="url(#dunes)"/>
        ${items.map((o) => o.svg).join('')}
        <g class="ilabels">${labels.join('')}</g>
      </svg>
      <div class="izoom">
        <button id="izin" aria-label="تكبير">+</button>
        <button id="izout" aria-label="تصغير">−</button>
        <button id="izfit" aria-label="الكل">${ui('map')}</button>
      </div>
    </div>
    <p class="hint" style="margin-top:12px">اضغط على مبنى لعرض قطعك فيه، أو على أرض فارغة لشراء مكان جديد. القطعة في مكان يناسب فئتها ترتفع قيمتها عند البيع.</p>`;

  // ---- zoom and pan on the viewBox ----
  const svg = $('#isomap');
  let view = { ...VB };

  const apply = () => {
    svg.setAttribute('viewBox', `${view.x.toFixed(1)} ${view.y.toFixed(1)} ${view.w.toFixed(1)} ${view.h.toFixed(1)}`);
    relabel();
  };
  const LBL_REF = VB.w;                  // label scale is 1 at the opening view
  const relabel = () => {
    const k = (view.w / LBL_REF).toFixed(3);
    svg.querySelectorAll('.ilbl').forEach((g) => {
      g.setAttribute('transform', `translate(${g.dataset.lx} ${g.dataset.ly}) scale(${k})`);
    });
  };
  const zoom = (f, ax, ay) => {
    const w = Math.min(FULL.w, Math.max(FULL.w * 0.14, view.w * f));
    const k = w / view.w;
    view = { x: ax - (ax - view.x) * k, y: ay - (ay - view.y) * k, w, h: view.h * k };
    apply();
  };
  const centre = () => [view.x + view.w / 2, view.y + view.h / 2];
  apply();
  $('#izin').onclick = () => zoom(0.72, ...centre());
  $('#izout').onclick = () => zoom(1 / 0.72, ...centre());
  $('#izfit').onclick = () => { view = { ...(view.w > FULL.w * 0.9 ? VB : FULL) }; apply(); };
  svg.addEventListener('wheel', (e) => { e.preventDefault(); zoom(e.deltaY > 0 ? 1.12 : 0.89, ...centre()); }, { passive: false });

  let drag = null, moved = 0;
  const pt = (e) => (e.touches ? e.touches[0] : e);
  svg.addEventListener('pointerdown', (e) => { drag = { x: pt(e).clientX, y: pt(e).clientY }; moved = 0; });
  addEventListener('pointerup', () => { drag = null; });
  svg.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const dx = pt(e).clientX - drag.x, dy = pt(e).clientY - drag.y;
    moved += Math.abs(dx) + Math.abs(dy);
    const k = view.w / svg.clientWidth;
    view.x -= dx * k; view.y -= dy * k;
    drag = { x: pt(e).clientX, y: pt(e).clientY };
    apply();
  });

  // ---- open a building: its slots ----
  const openPlot = (id) => {
    const p = c.plots.find((x) => x.id === id);
    const v = VEN[p.venue] || { ar: p.venue, sprite: 'villa' };
    if (v.kind === 'landmark') {
      // nothing goes inside a landmark; show what it is doing for the city
      const pct = Math.round((v.boost || 0) * 100);
      modal(`<div class="plotbox">
        <div class="phead">${art(v.sprite, 54, { alt: v.ar })}
          <div class="grow"><b class="disp" style="font-size:21px">${v.ar}</b>
            <div class="small mut">معلم من معالم المدينة</div></div></div>
        <p class="small" style="margin:10px 2px 14px">${v.desc || ''}</p>
        <div class="row" style="gap:10px;flex-wrap:wrap">
          <span class="chip">يرفع كل قطعة معروضة <b class="pos">+${pct}%</b></span>
          <span class="chip">يضيف <b>${fmt(v.worth || 0)}</b> لقيمة المدينة</span>
        </div></div>`, v.ar);
      return;
    }
    const slots = [];
    for (let k = 0; k < p.cap; k++) {
      const it = p.items[k];
      slots.push(it
        ? `<button class="cslot full r-${it.rarity}" data-rm="${it.inv_id}" title="إزالة من العرض">
             ${art(it.sprite, 54, { fallback: it.icon, alt: it.name })}
             <span class="v">${coin(13)} ${fmt(it.value)}</span>
             <span class="up">+${fmt(Number(it.value) - Number(it.base_value))}</span></button>`
        : `<button class="cslot" data-add="${p.id}">${ui('question')}<span class="small">فارغ</span></button>`);
    }
    modal(`<div class="plotbox">
      <div class="phead">${art(v.sprite, 54, { alt: v.ar })}
        <div class="grow"><b class="disp" style="font-size:21px">${v.ar}</b>
          <div class="small mut">${fmt(p.items.length)} / ${fmt(p.cap)} مشغولة · القيمة ×${(+p.mult).toFixed(2)}</div></div></div>
      <div class="cslots">${slots.join('')}</div></div>`, v.ar);
    wire();
  };

  // ---- open the shop for an empty plot ----
  const openShop = () => {
    // Two different purchases: places that hold items, and landmarks that
    // hold nothing but raise what everything else is worth.
    const card = (v) => `
      <div class="card icard">
        <div class="e">${art(v.sprite, 78, { alt: v.ar })}</div>
        <div class="n">${v.ar}</div>
        <div class="small mut" style="min-height:30px;padding:0 4px">${v.desc || ''}</div>
        ${v.kind === 'landmark'
          ? `<div class="small"><b class="pos">+${Math.round((v.boost || 0) * 100)}%</b> لكل قطعة · <b>${fmt(v.worth || 0)}</b> للمدينة</div>
             <div class="small mut">لا توضع فيه قطع${v.owned ? ` · تملك ${fmt(v.owned)}` : ''}</div>`
          : `<div class="small"><b>${fmt(v.cap)}</b> أماكن · <b>×${v.mult.toFixed(2)}</b></div>
             <div class="small mut">${v.cat ? 'لـ' + catAr(v.cat) : 'أي فئة'}${v.owned ? ` · تملك ${fmt(v.owned)}` : ''}</div>`}
        <button class="btn ok sm full" data-buy="${v.key}" style="margin-top:6px">${coin(15)} ${fmt(v.next_price)}</button>
      </div>`;
    const places = c.shop.filter((v) => v.kind !== 'landmark');
    const marks = c.shop.filter((v) => v.kind === 'landmark');
    modal(`<div class="shopbox">
      <h3 class="shoph">أماكن عرض</h3>
      <div class="grid sm">${places.map(card).join('')}</div>
      <h3 class="shoph">معالم المدينة</h3>
      <p class="small mut" style="margin:-4px 0 8px">لا توضع فيها قطع — ترفع قيمة مدينتك وكل ما هو معروض فيها.</p>
      <div class="grid sm">${marks.map(card).join('')}</div>
    </div>`, 'اشترِ مكاناً');
    wire();
  };

  function wire() {
    document.querySelectorAll('[data-buy]').forEach((b) => (b.onclick = async () => {
      const v = c.shop.find((x) => x.key === b.dataset.buy);
      const ok = await confirmBox(`<div class="cfart">${art(v.sprite, 96, { alt: v.ar })}</div>
        <p style="text-align:center;font-weight:800;font-size:17px">شراء <b>${v.ar}</b>؟</p>
        <div class="row" style="justify-content:center;gap:14px;margin-top:6px">
          ${v.kind === 'landmark'
            ? `<span class="chip">+${Math.round((v.boost || 0) * 100)}% لكل قطعة</span><span class="chip">+${fmt(v.worth || 0)} للمدينة</span>`
            : `<span class="chip">${fmt(v.cap)} أماكن</span><span class="chip">القيمة ×${v.mult.toFixed(2)}</span>`}</div>
        <p class="disp" style="text-align:center;font-size:26px;margin-top:10px">${coin(22)} ${fmt(v.next_price)}</p>`,
        'اشترِ', 'تأكيد الشراء');
      if (!ok) return;
      try {
        const r = await call('/api/city/buy', { method: 'POST', body: { venue: b.dataset.buy } });
        if (r.user) { S.me = r.user; paintHeader(); }
        toast(`تم شراء ${v.ar}`, 'gold'); closeModal(); render();
      } catch (e) { toast(e.message, 'bad'); }
    }));

    document.querySelectorAll('[data-rm]').forEach((b) => (b.onclick = async () => {
      try { await call('/api/city/remove', { method: 'POST', body: { inv_id: b.dataset.rm } }); closeModal(); render(); }
      catch (e) { toast(e.message, 'bad'); }
    }));

    document.querySelectorAll('[data-add]').forEach((b) => (b.onclick = () => {
      const p = c.plots.find((x) => x.id === b.dataset.add);
      const want = (VEN[p.venue] || {}).cat;
      const pick = free().filter((i) => !want || i.category === want);
      modal(pick.length
        ? `<div class="grid sm">${pick.slice(0, 40).map((i) => `<button class="card icard r-${i.rarity}" data-pick="${i.id}">
              <div class="e">${art(i.sprite, 72, { fallback: i.icon, alt: i.name })}</div>
              <div class="n">${esc(i.name)}</div>
              <div class="small">${coin(13)} ${fmt(i.base_value || i.value)} → <b class="pos">${fmt(Math.round((i.base_value || i.value) * p.mult))}</b></div>
            </button>`).join('')}</div>`
        : `<p class="empty">لا توجد قطع ${want ? 'من فئة ' + catAr(want) : ''} متاحة. فُز بمزاد أولاً.</p>`,
        `أضف إلى ${(VEN[p.venue] || {}).ar || ''}`);
      document.querySelectorAll('[data-pick]').forEach((x) => (x.onclick = async () => {
        try { await call('/api/city/place', { method: 'POST', body: { inv_id: x.dataset.pick, plot_id: p.id } });
          closeModal(); render();
        } catch (e) { toast(e.message, 'bad'); }
      }));
    }));
  }

  // a pan ends in a click on whatever tile was under the finger, so ignore
  // the click when the pointer actually travelled
  const tap = (fn) => () => { if (moved < 8) fn(); };
  app.querySelectorAll('[data-plot]').forEach((b) => (b.onclick = tap(() => openPlot(b.dataset.plot))));
  app.querySelectorAll('[data-shop]').forEach((b) => (b.onclick = tap(openShop)));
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
    app.innerHTML = `<h1 class="title">مخزني</h1>
    <div class="stats"><div class="stat">قطع في المخزن<b>${fmt(unsold.length)}</b></div><div class="stat">قيمتها<b class="price">${coin(16)} ${fmt(total)}</b></div><div class="stat">اكتشفت<b>${fmt(found.size)} / ${fmt(items.length)}</b></div></div>
    <div class="tabs" style="margin-top:14px"><button data-t="sell" class="${tab === 'sell' ? 'on' : ''}">للبيع</button>${cats.map((c) => `<button data-t="${c}" class="${tab === c ? 'on' : ''}">${art(S.meta.categories[c].sprite, 22, { fallback: S.meta.categories[c].icon, cls: 'inl' })} ${catAr(c)} ${fmt(items.filter((i) => i.category === c && found.has(i.id)).length)}/${fmt(items.filter((i) => i.category === c).length)}</button>`).join('')}<button data-t="sold" class="${tab === 'sold' ? 'on' : ''}">المبيعات</button></div>
    ${tab === 'sell' ? (unsold.length ? `<button class="btn ok full xl" id="sellall" style="margin-bottom:14px">بيع الكل ${coin(18)} ${fmt(total)}</button><div class="grid sm">${unsold.map((i) => itemCard(i, { sell: true })).join('')}</div>`
        : '<div class="empty">مخزنك فارغ. <a href="#/map" class="price">فُز بمزاد</a> لتملأه بالكنوز!</div>')
      : tab === 'sold' ? (sold.length ? `<div class="grid sm">${sold.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">لم تبع شيئاً بعد</div>')
      : `<div class="grid sm">${items.filter((i) => i.category === tab).map((i) => itemCard(i, { locked: !found.has(i.id) })).join('')}</div>`}`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    const sellIds = async (ids) => {
      const r = await call('/api/inventory/sell', { body: { ids } }); S.me = r.user; paintHeader(); SFX.coin(); toast(`+${fmt(r.amount)}`, 'gold'); render();
    };
    const sa = $('#sellall'); if (sa) sa.onclick = () => sellIds(unsold.map((i) => i.id)).catch((e) => toast(e.message, 'bad'));
    app.querySelectorAll('[data-sell]').forEach((b) => (b.onclick = () => { b.disabled = true; sellIds([b.dataset.sell]).catch((e) => toast(e.message, 'bad')); }));
  };
  draw();
};

V.shop = async () => {
  const p = await call('/api/shop/packages');
  app.innerHTML = `<h1 class="title">المتجر</h1>
    <div class="panel"><b class="disp" style="font-size:22px">عملات مجانية</b>
      <div class="list" style="margin-top:10px">
        <div class="li">${art('chest', 42, { alt: '' })}<div class="grow"><b>المكافأة اليومية</b><div class="small mut">حتى ١٬١٠٠ عملة يومياً مع سلسلة الدخول</div></div>${S.me.daily_available ? '<button class="btn sm ok" id="dly">استلم</button>' : '<span class="small mut">تم</span>'}</div>
        <div class="li">${art('goldbar', 42, { alt: '' })}<div class="grow"><b>بِع غنائمك</b><div class="small mut">كل قطعة في مخزنك تساوي عملات</div></div><a class="btn sm" href="#/storage">المخزن</a></div>
      </div></div>
    <h2 class="title">حزم العملات</h2>
    <div class="grid sm">${p.map((x, i) => `<div class="card icard"><div class="e">${art(['coin', 'goldbar', 'ruby', 'crown', 'chest'][i] || 'coin', 86, { alt: '' })}</div><div class="n">${esc(x.name)}</div><div class="price disp" style="font-size:22px">${coin(18)} ${fmt(x.coins)}</div><button class="btn sm full" disabled style="margin-top:6px">قريباً</button></div>`).join('')}</div>
    <p class="empty" style="margin-top:14px">شراء العملات سيتوفر قريباً في تطبيق أندرويد عبر Google Play. العملات افتراضية ولا يمكن سحبها أو استبدالها بأموال.</p>`;
  const b = $('#dly'); if (b) b.onclick = dailyModal;
};

V.leaderboard = async () => {
  let by = 'wins';
  const draw = async () => {
    const rows = await call('/api/leaderboard?by=' + by);
    app.innerHTML = `<h1 class="title">المتصدرون</h1><div class="tabs"><button data-b="wins" class="${by === 'wins' ? 'on' : ''}">الأكثر فوزاً</button><button data-b="level" class="${by === 'level' ? 'on' : ''}">أعلى مستوى</button><button data-b="value" class="${by === 'value' ? 'on' : ''}">أغنى مخزن</button></div>
    <div class="list">${rows.length ? rows.map((r, i) => `<a class="li" href="#/u/${encodeURIComponent(r.username)}"><span class="rank ${i < 3 ? 'medal m' + i : ''}">${fmt(i + 1)}</span><span class="avatar">${art(r.sprite || 'char_player', 44, { fallback: r.avatar, alt: '' })}</span><div class="grow"><b>${esc(r.username)}</b><div class="mut small">المستوى ${fmt(r.level)}</div></div><b class="price disp" style="font-size:20px">${by === 'wins' ? fmt(r.score) + ' فوز' : by === 'level' ? fmt(r.score) + ' XP' : coin(16) + ' ' + fmt(r.score)}</b></a>`).join('') : '<div class="empty">لا يوجد متصدرون بعد — كن الأول!</div>'}</div>`;
    app.querySelectorAll('[data-b]').forEach((b) => (b.onclick = () => { by = b.dataset.b; draw(); }));
  };
  await draw();
};

const AVATARS = [['char_player', 'المزايد'], ['char_ghutra', 'أبو فهد'], ['char_hijab', 'نورة'], ['char_cap', 'سعود'], ['char_suit', 'المحترف']];
const TX = { signup_bonus: 'هدية التسجيل', daily_reward: 'مكافأة يومية', bid_reserve: 'حجز لمزايدة', bid_release: 'إعادة عملات محجوزة', auction_win: 'دفع قيمة مزاد', admin_grant: 'منحة من الإدارة', purchase: 'شراء عملات', item_sale: 'بيع قطعة' };

V.profile = async () => {
  const u = await loadMe();
  const [hist, tx, friends] = await Promise.all([call('/api/history'), call('/api/wallet/transactions'), call('/api/friends')]);
  let tab = 'hist';
  const pct = Math.min(100, ((u.xp - u.level_xp) / (u.next_level_xp - u.level_xp)) * 100);
  const draw = () => {
    app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><button class="avatar big" id="av" style="cursor:pointer">${art(u.sprite || 'char_player', 80, { fallback: u.avatar, alt: 'شخصيتك' })}</button>
      <div style="flex:1;min-width:200px"><h1 style="margin:0">${esc(u.username)} <span class="chip">لوحتك ${toAr(String(u.paddle || 0).padStart(3, '0'))}</span></h1><div class="mut small">المستوى ${fmt(u.level)} · ${fmt(u.xp)} XP · عضو منذ ${new Date(u.created_at).toLocaleDateString('ar-EG')}</div>
      <div class="xpbar" style="margin-top:8px"><i style="width:${pct}%"></i></div><div class="mut small" style="margin-top:4px">${fmt(u.next_level_xp - u.xp)} XP للمستوى التالي</div></div>
      <div style="display:flex;flex-direction:column;gap:8px">${u.role === 'admin' ? '<a class="btn sm blue" href="#/admin">الإدارة</a>' : ''}<button class="btn sm bad" id="lo">خروج</button></div></div>
    <div class="stats" style="margin-top:14px"><div class="stat">إجمالي الرصيد<b class="price">${coin(16)} ${fmt(u.balance)}</b></div><div class="stat">المحجوز<b>${fmt(u.reserved)}</b></div>
    <div class="stat">مرات الفوز<b>${fmt(u.wins)}</b></div><div class="stat">مزادات شاركت بها<b>${fmt(u.joined)}</b></div><div class="stat">قيمة المخزن<b>${fmt(u.collection_value)}</b></div></div>
    <div class="tabs" style="margin-top:16px"><button data-t="hist" class="${tab === 'hist' ? 'on' : ''}">سجل المزادات</button><button data-t="tx" class="${tab === 'tx' ? 'on' : ''}">المعاملات</button><button data-t="fr" class="${tab === 'fr' ? 'on' : ''}">الأصدقاء</button></div>
    <div class="list">${tab === 'hist' ? (hist.length ? hist.map((h) => { const L = lotOf(h.lot_type), sg = stageOf(h.location); return `<a class="li" href="#/room/${h.id}">${art(h.sprite || L.sprite, 38, { fallback: h.icon || L.icon, alt: '' })}<div class="grow"><b>${esc(h.item_name || L.ar)}</b> ${sg ? `<span class="chip">${art(sg.sprite, 18, { fallback: sg.icon, cls: 'inl' })} ${sg.ar}</span>` : ''}<div class="mut small">${fmt(h.my_bids)} مزايدة · أعلى مزايدة لك ${coin(13)} ${fmt(h.my_bid)}${h.won && h.total_value ? ` · القيمة ${coin(13)} ${fmt(h.total_value)}` : ''}</div></div>${h.status === 'open' ? '<span class="price">جارٍ</span>' : h.won ? `<b class="${!h.total_value || h.total_value >= h.final_price ? 'pos' : 'neg'}">${h.total_value ? (h.total_value >= h.final_price ? '+' : '−') + fmt(Math.abs(h.total_value - h.final_price)) : 'فزت'}</b>` : '<span class="mut">خسرت</span>'}</a>`; }).join('') : '<div class="empty">لم تشارك في أي مزاد بعد</div>')
      : tab === 'tx' ? tx.map((t) => `<div class="li"><div class="grow"><b>${TX[t.type] || t.type}</b><div class="mut small">${dateAr(t.created_at)}</div></div><b class="${t.amount >= 0 ? 'pos' : 'neg'}">${t.amount >= 0 ? '+' : '−'}${fmt(Math.abs(t.amount))}</b><span class="mut small">الرصيد ${fmt(t.new_balance)}</span></div>`).join('')
      : `<form id="ff" class="li"><input class="inp" name="u" placeholder="اسم مستخدم صديقك"><button class="btn sm pri">إضافة</button></form>${friends.map((f) => `<div class="li"><span class="avatar">${art(f.sprite || 'char_player', 44, { fallback: f.avatar, alt: '' })}</span><a class="grow" href="#/u/${encodeURIComponent(f.username)}"><b>${esc(f.username)}</b><div class="mut small">المستوى ${fmt(f.level)}</div></a><button class="btn sm bad" data-rm="${esc(f.username)}">إزالة</button></div>`).join('') || '<div class="empty">لا يوجد أصدقاء بعد</div>'}`}</div>`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    $('#lo').onclick = () => logout();
    $('#av').onclick = () => { modal(`<div class="emo-pick">${AVATARS.map(([k, nm]) => `<button data-e="${k}" title="${nm}">${art(k, 72, { alt: nm })}<span>${nm}</span></button>`).join('')}</div>`, 'اختر شخصيتك'); document.querySelectorAll('[data-e]').forEach((b) => (b.onclick = async () => { S.me = await call('/api/me', { method: 'PATCH', body: { sprite: b.dataset.e } }); paintHeader(); closeModal(); render(); })); };
    const ff = $('#ff'); if (ff) ff.onsubmit = async (e) => { e.preventDefault(); try { await call('/api/friends', { body: { username: e.target.u.value.trim() } }); toast('تمت إضافة الصديق', 'good'); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); } catch (er) { toast(er.message, 'bad'); } };
    app.querySelectorAll('[data-rm]').forEach((b) => (b.onclick = async () => { await call('/api/friends/' + encodeURIComponent(b.dataset.rm), { method: 'DELETE' }); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); }));
  };
  draw();
};

V.u = async (name) => {
  const p = await call('/api/users/' + encodeURIComponent(decodeURIComponent(name)));
  app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><span class="avatar big">${art(p.sprite || 'char_player', 76, { fallback: p.avatar, alt: '' })}</span><div style="flex:1"><h1 style="margin:0">${esc(p.username)}</h1><div class="mut small">المستوى ${fmt(p.level)} · ${fmt(p.wins)} فوز · قيمة المخزن ${coin(14)} ${fmt(p.collection_value)}</div></div>
    ${p.username !== S.me.username ? '<button class="btn sm pri" id="af">إضافة صديق</button>' : ''}<button class="btn sm" id="sh">مشاركة</button></div>
    <h2 class="title">المخزن</h2>${p.items.length ? `<div class="grid sm">${p.items.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">المخزن فارغ</div>'}`;
  const af = $('#af'); if (af) af.onclick = async () => { try { await call('/api/friends', { body: { username: p.username } }); toast('تمت إضافة الصديق', 'good'); } catch (e) { toast(e.message, 'bad'); } };
  $('#sh').onclick = async () => { const url = location.href, text = `شاهد مخزن ${p.username} في لعبة مزادات`; if (navigator.share) navigator.share({ title: 'مزادات', text, url }).catch(() => {}); else { await navigator.clipboard.writeText(url); toast('تم نسخ الرابط', 'good'); } };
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
        <div><label>المدينة</label><select class="inp" name="stage">${S.meta.stages.map((s) => `<option value="${s.key}">${s.ar}</option>`).join('')}</select></div>
        <div><label>نوع المزاد</label><select class="inp" name="lot_type">${Object.entries(S.meta.lots).map(([k, l]) => `<option value="${k}">${l.ar}</option>`).join('')}</select></div>
        <div><label>المدة (دقائق)</label><input class="inp" name="duration_min" type="number" value="5" min="1"></div><div><label>يبدأ بعد (دقائق)</label><input class="inp" name="start_in_min" type="number" value="0" min="0"></div></div>
        <label><input type="checkbox" name="featured"> مزاد مميز</label><button class="btn pri" style="margin-top:10px">إنشاء</button></form>
        <div class="panel" style="margin-top:14px;overflow:auto"><table><tr><th>المزاد</th><th>المدينة</th><th>الحالة</th><th>السعر</th><th>الفائز</th><th>البداية</th><th></th></tr>${list.map((a) => `<tr><td>${art(lotOf(a.lot_type).sprite, 22, { cls: 'inl' })} ${lotOf(a.lot_type).ar}</td><td>${stageOf(a.location)?.ar || '—'}</td><td>${a.status}</td><td>${fmt(a.final_price || a.current_bid || a.start_price)}</td><td>${esc(a.winner_name || a.top_name || '—')}</td><td>${dateAr(a.starts_at)}</td><td>${a.status === 'open' ? `<button class="btn sm bad" data-cancel="${a.id}">إلغاء</button>` : ''}</td></tr>`).join('')}</table></div>`;
    } else if (tab === 'users') {
      const q = S.adminQ || '';
      const users = await call('/api/admin/users?q=' + encodeURIComponent(q));
      body = `<form id="us" class="li"><input class="inp" name="q" value="${esc(q)}" placeholder="ابحث باسم المستخدم أو البريد"><button class="btn sm">بحث</button></form>
        <div class="panel" style="margin-top:10px;overflow:auto"><table><tr><th>اللاعب</th><th>البريد</th><th>الرصيد</th><th>المحجوز</th><th>الحالة</th><th></th></tr>${users.map((u) => `<tr><td>${esc(u.username)}</td><td>${esc(u.email)}</td><td>${fmt(u.balance)}</td><td>${fmt(u.reserved)}</td><td>${u.status}</td><td><button class="btn sm" data-grant="${esc(u.username)}">منح عملات</button> ${u.role !== 'admin' ? `<button class="btn sm bad" data-ban="${esc(u.username)}" data-st="${u.status}">${u.status === 'active' ? 'حظر' : 'رفع الحظر'}</button>` : ''}</td></tr>`).join('')}</table></div>`;
    } else if (tab === 'items') {
      const items = await call('/api/admin/items');
      body = `<form id="ni" class="panel"><h2 style="margin-top:0">إضافة عنصر</h2><div class="stats"><div><label>الاسم</label><input class="inp" name="name" required></div><div><label>الرمز</label><input class="inp" name="icon" value="🎁"></div><div><label>الرسم (sprite)</label><input class="inp" name="sprite" placeholder="coin"></div>
        <div><label>الفئة</label><select class="inp" name="category">${Object.keys(S.meta.categories).map((c) => `<option value="${c}">${catAr(c)}</option>`).join('')}</select></div><div><label>الندرة</label><select class="inp" name="rarity">${Object.keys(S.meta.rarities).map((r) => `<option value="${r}">${rarAr(r)}</option>`).join('')}</select></div><div><label>القيمة</label><input class="inp" name="value" type="number" required min="1"></div></div>
        <label>الوصف</label><input class="inp" name="description"><button class="btn pri" style="margin-top:10px">إضافة</button></form>
        <div class="panel" style="margin-top:14px;overflow:auto"><table><tr><th>#</th><th>العنصر</th><th>الفئة</th><th>الندرة</th><th>القيمة</th><th></th></tr>${items.map((i) => `<tr><td>${i.id}</td><td>${art(i.sprite, 24, { fallback: i.icon, cls: 'inl' })} ${esc(i.name)}</td><td>${catAr(i.category)}</td><td>${rarAr(i.rarity)}</td><td>${fmt(i.value)}</td><td><button class="btn sm" data-tog="${i.id}" data-a="${i.active}">${i.active ? 'إيقاف' : 'تفعيل'}</button></td></tr>`).join('')}</table></div>`;
    }
    app.innerHTML = `<h1 class="title">لوحة الإدارة</h1><div class="tabs">${[['stats', 'الإحصائيات'], ['auctions', 'المزادات'], ['users', 'اللاعبون'], ['items', 'العناصر']].map(([k, l]) => `<button data-t="${k}" class="${tab === k ? 'on' : ''}">${l}</button>`).join('')}</div>${body}`;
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
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-rot]');
  if (!b) return;
  e.preventDefault(); e.stopPropagation();
  rotateView(b.dataset.rot, b.dataset.rotname || '', '');
}, true);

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
  } catch (e) { app.innerHTML = `<div class="empty">${esc(e.message)}<br><br><button class="btn" onclick="render()">إعادة المحاولة</button></div>`; }
}
window.addEventListener('hashchange', render);
render();
