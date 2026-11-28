// Mazadat — Arabic real-time auction game (web client)
'use strict';
const API = window.MAZADAT_API || (/mazads\.online$/.test(location.hostname) ? 'https://api.mazads.online'
  : /onrender\.com$/.test(location.hostname) ? 'https://mazadat-api.onrender.com' : (localStorage.getItem('api') || 'http://localhost:8787'));
const WSB = API.replace(/^http/, 'ws');
const $ = (s, r = document) => r.querySelector(s);
const app = $('#app');
const S = { access: localStorage.getItem('access'), refresh: localStorage.getItem('refresh'), me: null, meta: null, skew: 0, ws: null };
const fmt = (n) => Number(n || 0).toLocaleString('ar-EG');
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const rarAr = (r) => S.meta?.rarities[r]?.ar || r;
const catAr = (c) => S.meta?.categories[c]?.ar || c;
const now = () => Date.now() + S.skew;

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
const SFX = { bid: () => tone([660, 880]), outbid: () => tone([440, 330], 0.15, 'square', 0.05), win: () => tone([523, 659, 784, 1047], 0.14, 'triangle'),
  lose: () => tone([392, 330, 262], 0.18, 'sine'), reward: () => tone([784, 988, 1175], 0.1, 'triangle'), tick: () => tone([1200], 0.04, 'square', 0.02) };

// ---------- ui helpers
function toast(msg, cls = '') { const t = document.createElement('div'); t.className = 'toast ' + cls; t.textContent = msg; $('#toasts').append(t); setTimeout(() => t.remove(), 3200); }
function modal(html) { const m = $('#modal'); m.innerHTML = `<div class="mbox">${html}</div>`; m.hidden = false; m.onclick = (e) => { if (e.target === m || e.target.closest('[data-close]')) closeModal(); }; }
function closeModal() { $('#modal').hidden = true; $('#modal').innerHTML = ''; }
function confetti() { for (let i = 0; i < 40; i++) { const c = document.createElement('div'); c.className = 'confetti'; c.textContent = ['🪙', '✨', '🎉', '💎', '⭐'][i % 5]; c.style.left = Math.random() * 100 + 'vw'; c.style.animationDuration = 2 + Math.random() * 2 + 's'; c.style.animationDelay = Math.random() * 0.6 + 's'; document.body.append(c); setTimeout(() => c.remove(), 5000); } }
function cdText(ms) { if (ms <= 0) return '٠٠:٠٠'; const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; const p = (n) => String(n).padStart(2, '0'); return (h ? p(h) + ':' : '') + p(m) + ':' + p(x); }
const toAr = (s) => s.replace(/\d/g, (d) => '٠١٢٣٤٥٦٧٨٩'[d]);
setInterval(() => {
  document.querySelectorAll('[data-end]').forEach((el) => {
    const start = +el.dataset.start || 0, end = +el.dataset.end, t = now();
    if (start > t) { el.textContent = 'يبدأ بعد ' + toAr(cdText(start - t)); el.classList.remove('hot'); return; }
    const left = end - t; el.textContent = toAr(cdText(left)); el.classList.toggle('hot', left > 0 && left < 15000);
  });
}, 250);
const dateAr = (t) => new Date(t).toLocaleString('ar-EG', { dateStyle: 'medium', timeStyle: 'short' });

// ---------- api
async function call(path, opts = {}, retry = true) {
  const headers = { 'content-type': 'application/json' };
  if (S.access) headers.authorization = 'Bearer ' + S.access;
  let r;
  for (let i = 0; ; i++) { // the server may be waking up from sleep: retry network failures for ~1 minute
    try { r = await fetch(API + path, { method: opts.method || (opts.body ? 'POST' : 'GET'), headers, body: opts.body ? JSON.stringify(opts.body) : undefined }); if (r.status !== 502 && r.status !== 503) break; } catch (e) { if (i >= 12) throw new Error('تعذر الاتصال بالخادم، حاول مجدداً'); }
    if (i >= 12) break;
    const sp = $('.splash p'); if (sp) sp.textContent = 'جاري تشغيل الخادم… قد يستغرق ذلك دقيقة';
    await new Promise((res) => setTimeout(res, 5000));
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
function logout(silent) { if (!silent && S.refresh) call('/api/auth/logout', { body: { refresh: S.refresh } }).catch(() => {}); S.access = S.refresh = S.me = null; localStorage.removeItem('access'); localStorage.removeItem('refresh'); location.hash = '#/login'; }
async function loadMe() { S.me = await call('/api/me'); paintHeader(); return S.me; }
function paintHeader() {
  const u = S.me; if (!u) return;
  $('#h-coins').textContent = fmt(u.available); $('#h-level').textContent = fmt(u.level); $('#h-avatar').textContent = u.avatar;
}

// ---------- components
function auctionCard(a) {
  const live = a.starts_at <= now() && a.status === 'open';
  return `<a class="card r-${a.rarity}" href="#/room/${a.id}">
    <div class="art"><span class="em">${a.icon}</span><span class="rar">${rarAr(a.rarity)}</span>${a.featured ? '<span class="feat">مميز</span>' : ''}</div>
    <div class="body"><div class="name">${esc(a.item_name)}</div>
      <div class="row"><span class="mut">${a.current_bid ? 'أعلى مزايدة' : 'سعر البداية'}</span><span class="price">🪙 ${fmt(a.current_bid || a.start_price)}</span></div>
      <div class="row"><span class="mut">${a.status === 'ended' ? (a.winner_name ? '🏆 ' + esc(a.winner_name) : 'لا فائز') : (live ? '<span class="live-dot"></span> مباشر' : '⏳ قادم')}</span>
      ${a.status === 'ended' ? '<span class="mut small">انتهى</span>' : `<span class="cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></span>`}</div>
      <div class="row small mut"><span>👥 ${fmt(a.bidders)} مشارك</span><span>${catAr(a.category)}</span></div>
    </div></a>`;
}
function itemCard(i, locked) {
  return `<div class="card r-${i.rarity} ${locked ? 'locked' : ''}"><div class="art"><span class="em">${locked ? '❔' : i.icon}</span><span class="rar">${rarAr(i.rarity)}</span></div>
    <div class="body"><div class="name">${esc(i.name)}</div><div class="row"><span class="mut">القيمة</span><span class="price">🪙 ${fmt(i.value)}</span></div>
    ${i.price ? `<div class="row small mut"><span>اشتريته بـ</span><span>🪙 ${fmt(i.price)}</span></div>` : ''}</div></div>`;
}

// ---------- views
const V = {};

V.login = () => {
  let mode = 'login';
  const draw = () => {
    app.innerHTML = `<div class="auth"><div class="hero">🔨</div><h1 class="gold">مزادات</h1><p class="mut">زايد على مقتنيات فاخرة، نافس لاعبين حقيقيين، وابنِ مجموعتك الخاصة.</p>
    <form id="f"><div class="tabs"><button type="button" data-m="login" class="${mode === 'login' ? 'on' : ''}">تسجيل الدخول</button><button type="button" data-m="register" class="${mode === 'register' ? 'on' : ''}">حساب جديد</button></div>
    ${mode === 'register' ? `<label>اسم المستخدم</label><input class="inp" name="username" required minlength="3" maxlength="20" autocomplete="username">
      <label>البريد الإلكتروني</label><input class="inp" name="email" type="email" required autocomplete="email">`
      : `<label>اسم المستخدم أو البريد</label><input class="inp" name="login" required autocomplete="username">`}
    <label>كلمة المرور</label><input class="inp" name="password" type="password" required minlength="8" autocomplete="${mode === 'login' ? 'current-password' : 'new-password'}">
    <div class="err" id="err"></div><button class="btn pri full" id="sb">${mode === 'login' ? 'دخول' : 'إنشاء الحساب واستلام ٥٬٠٠٠ عملة 🎁'}</button>
    <p class="mut small" style="margin-top:14px;text-align:center">العملات والعناصر افتراضية بالكامل ولا يمكن استبدالها بأموال حقيقية.</p></form></div>`;
    app.querySelectorAll('[data-m]').forEach((b) => (b.onclick = () => { mode = b.dataset.m; draw(); }));
    $('#f').onsubmit = async (e) => {
      e.preventDefault(); const fd = Object.fromEntries(new FormData(e.target)); $('#sb').disabled = true; $('#err').textContent = '';
      try { const r = await call('/api/auth/' + mode, { body: fd }); saveTokens(r); S.me = r.user; paintHeader(); location.hash = '#/lobby'; if (S.me.daily_available) setTimeout(dailyModal, 900); if (mode === 'register') { toast('مرحباً بك! حصلت على هدية التسجيل 🎁', 'gold'); SFX.reward(); } }
      catch (er) { $('#err').textContent = er.message; $('#sb').disabled = false; }
    };
  };
  draw();
};

V.lobby = async () => {
  app.innerHTML = '<div class="splash">🏛️</div>';
  const d = await call('/api/auctions'); S.skew = d.now - Date.now();
  const feat = d.live.filter((a) => a.featured);
  app.innerHTML = `<h1>مرحباً <span class="gold">${esc(S.me.username)}</span> 👋</h1>
    <div class="stats"><div class="stat"><span class="mut small">رصيدك المتاح</span><b class="price">🪙 ${fmt(S.me.available)}</b></div>
    <div class="stat"><span class="mut small">محجوز في المزايدات</span><b>🔒 ${fmt(S.me.reserved)}</b></div>
    <div class="stat"><span class="mut small">عناصر مجموعتك</span><b>💼 ${fmt(S.me.items)}</b></div>
    <div class="stat"><span class="mut small">المكافأة اليومية</span><b>${S.me.daily_available ? '<button class="btn sm pri" id="dly">استلم 🎁</button>' : '✅ تم الاستلام'}</b></div></div>
    ${feat.length ? `<h2>⭐ مزادات مميزة</h2><div class="grid">${feat.map(auctionCard).join('')}</div>` : ''}
    <h2><span class="live-dot"></span> مزادات مباشرة الآن</h2>${d.live.length ? `<div class="grid">${d.live.filter((a) => !a.featured).map(auctionCard).join('')}</div>` : '<div class="empty">لا توجد مزادات مباشرة حالياً، ستبدأ مزادات جديدة قريباً.</div>'}
    <h2>⏳ مزادات قادمة</h2>${d.upcoming.length ? `<div class="grid">${d.upcoming.map(auctionCard).join('')}</div>` : '<div class="empty">لا توجد مزادات قادمة</div>'}
    ${d.ended.length ? `<h2>🏁 انتهت مؤخراً</h2><div class="grid">${d.ended.map(auctionCard).join('')}</div>` : ''}`;
  const b = $('#dly'); if (b) b.onclick = dailyModal;
  clearTimeout(S.lobbyT); S.lobbyT = setTimeout(() => { if (location.hash.startsWith('#/lobby') || location.hash === '') render(); }, 15000);
};

function dailyModal() {
  const s = S.me.last_daily && new Date(Date.now() - 864e5).toISOString().slice(0, 10) === S.me.last_daily ? Math.min(S.me.daily_streak + 1, 7) : 1;
  modal(`<div class="em">🎁</div><h1 class="gold">المكافأة اليومية</h1><p class="mut">ادخل يومياً لزيادة مكافأتك حتى اليوم السابع!</p>
    <div class="days">${[1, 2, 3, 4, 5, 6, 7].map((d) => `<div class="${d <= s ? 'on' : ''}">يوم ${fmt(d)}<br>🪙${fmt(400 + d * 100)}</div>`).join('')}</div>
    <button class="btn pri full" id="claim">استلم 🪙 ${fmt(400 + s * 100)}</button><div class="err" id="cerr"></div>`);
  $('#claim').onclick = async () => {
    try { const r = await call('/api/daily', { method: 'POST' }); S.me = r.user; paintHeader(); closeModal(); SFX.reward(); confetti(); toast(`حصلت على ${fmt(r.amount)} عملة! 🪙`, 'gold'); if (location.hash.startsWith('#/lobby')) render(); }
    catch (e) { $('#cerr').textContent = e.message; }
  };
}

V.room = async (id) => {
  let st = null, pending = null, rid = 0, tries = 0, endedShown = false, alive = true;
  app.innerHTML = '<div class="splash">🔨<p>جاري الدخول إلى قاعة المزاد…</p></div>';
  const connect = () => {
    const ws = new WebSocket(`${WSB}/ws/${id}?token=${encodeURIComponent(S.access)}`);
    S.ws = ws;
    ws.onopen = () => { tries = 0; };
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.t === 'state') {
        S.skew = m.now - Date.now(); const prev = st; st = m; draw(prev);
        const ev = m.event;
        if (ev?.kind === 'bid' && ev.name !== S.me.username) { if (ev.outbid === S.me.username) { SFX.outbid(); toast('⚠️ تمت المزايدة عليك! زايد مجدداً', 'bad'); loadMe(); } else SFX.tick(); }
        if (ev?.extended) toast('⏱️ تم تمديد الوقت ١٥ ثانية', 'gold');
        if (ev?.kind === 'ended' && !endedShown) { endedShown = true; endScreen(); }
        if (ev?.kind === 'cancelled') { toast('تم إلغاء هذا المزاد وإعادة العملات المحجوزة'); loadMe(); }
      } else if (m.t === 'viewers') { const v = $('#viewers'); if (v) v.textContent = fmt(m.n); }
      else if (m.t === 'bid_ok' && m.rid === pending) { pending = null; SFX.bid(); toast('✅ تم تأكيد مزايدتك', 'good'); loadMe(); draw(); }
      else if (m.t === 'bid_err' && m.rid === pending) { pending = null; toast(m.msg, 'bad'); draw(); }
    };
    ws.onclose = async (e) => {
      if (!alive) return;
      pending = null;
      if (tries === 0 && S.refresh) await refresh();
      if (++tries > 6) { app.innerHTML = '<div class="empty">انقطع الاتصال بالمزاد. <a href="" class="gold">أعد التحميل</a></div>'; return; }
      setTimeout(connect, Math.min(1000 * 2 ** tries, 10000));
    };
  };
  const bid = (amount) => {
    if (pending || !S.ws || S.ws.readyState !== 1) return;
    pending = ++rid; S.ws.send(JSON.stringify({ t: 'bid', amount, rid: pending })); draw();
    setTimeout(() => { if (pending === rid) { pending = null; toast('لم يصل تأكيد الخادم، حاول مجدداً', 'bad'); draw(); } }, 8000);
  };
  const endScreen = () => {
    const a = st.a;
    if (a.winner_name === S.me.username) { SFX.win(); confetti(); modal(`<div class="em">🏆</div><h1 class="gold">مبروك! فزت بالمزاد</h1><div class="art big r-${a.rarity}" style="height:150px;font-size:80px"><span class="em">${a.icon}</span></div><p style="margin:12px 0"><b>${esc(a.item_name)}</b><br>بسعر <span class="price">🪙 ${fmt(a.final_price)}</span></p><p class="mut small">أُضيف العنصر إلى مجموعتك وحصلت على نقاط خبرة</p><div class="row" style="margin-top:14px"><a class="btn" href="#/inventory" data-close>مجموعتي</a><a class="btn pri" href="#/lobby" data-close>مزاد آخر</a></div>`); loadMe(); }
    else if (st.bids.some((b) => b.name === S.me.username)) { SFX.lose(); modal(`<div class="em">😔</div><h1>انتهى المزاد</h1><p class="mut">فاز ${a.winner_name ? '<b>' + esc(a.winner_name) + '</b>' : 'لا أحد'} بسعر 🪙 ${fmt(a.final_price)}</p><p class="mut small">تمت إعادة عملاتك المحجوزة إلى رصيدك.</p><a class="btn pri full" style="margin-top:14px" href="#/lobby" data-close>ابحث عن مزاد آخر</a>`); loadMe(); }
  };
  const draw = (prev) => {
    if (!st || !location.hash.startsWith('#/room/')) return;
    const a = st.a, t = now(), live = a.status === 'open' && a.starts_at <= t && a.ends_at > t;
    const min = a.current_bid ? a.current_bid + a.increment : a.start_price;
    const mine = a.top_name === S.me.username, avail = S.me.available + (mine ? a.current_bid : 0);
    const opts = [min, min + a.increment, min + a.increment * 4];
    const dis = !live || !!pending || mine;
    app.innerHTML = `<a href="#/lobby" class="btn sm">→ العودة للمزادات</a>
    <div class="room" style="margin-top:14px">
      <div><div class="art big r-${a.rarity}"><span class="em">${a.icon}</span><span class="rar">${rarAr(a.rarity)}</span></div>
        <div class="panel" style="margin-top:14px"><h1 style="margin:0">${esc(a.item_name)}</h1><p class="mut" style="margin:6px 0 12px">${esc(a.description)}</p>
        <div class="stats"><div class="stat"><span class="mut small">الفئة</span><b>${catAr(a.category)}</b></div><div class="stat"><span class="mut small">القيمة التقديرية</span><b class="price">🪙 ${fmt(a.value)}</b></div>
        <div class="stat"><span class="mut small">المشاهدون</span><b>👁️ <span id="viewers">${fmt(st.viewers)}</span></b></div><div class="stat"><span class="mut small">المشاركون</span><b>👥 ${fmt(a.bidders)}</b></div></div></div></div>
      <div><div class="panel" style="text-align:center">
        <div class="mut">${a.status === 'ended' ? 'السعر النهائي' : a.current_bid ? 'أعلى مزايدة' : 'سعر البداية'}</div>
        <div class="bigprice gold ${prev && prev.a.current_bid !== a.current_bid ? 'flash' : ''}">🪙 ${fmt(a.final_price || a.current_bid || a.start_price)}</div>
        <div style="margin:6px 0 10px">${a.top_name ? `${mine ? '🥇 <b class="gold">أنت صاحب أعلى مزايدة</b>' : 'بواسطة <b>' + esc(a.top_name) + '</b>'}` : '<span class="mut">لا توجد مزايدات بعد — كن الأول!</span>'}</div>
        ${a.status === 'ended' ? `<div class="bigcd">🏁 انتهى</div><p>${a.winner_name ? '🏆 الفائز: <b class="gold">' + esc(a.winner_name) + '</b>' : 'انتهى دون فائز'}</p>`
          : a.status === 'cancelled' ? '<div class="bigcd">تم الإلغاء</div>' : `<div class="mut small">الوقت المتبقي</div><div class="bigcd cd" data-start="${a.starts_at}" data-end="${a.ends_at}"></div>`}
        ${a.status === 'open' ? `<div class="row" style="margin-top:12px"><span class="mut">الحد الأدنى للمزايدة</span><b class="price">🪙 ${fmt(min)}</b></div>
        <div class="row"><span class="mut">رصيدك المتاح</span><b>🪙 ${fmt(S.me.available)}</b></div>
        <div class="bidbtns">${opts.map((v) => `<button class="btn" data-bid="${v}" ${dis || v > avail ? 'disabled' : ''}>🪙 ${fmt(v)}</button>`).join('')}</div>
        <button class="btn pri full bidbig" data-bid="${min}" ${dis || min > avail ? 'disabled' : ''}>${pending ? '<span class="spin"></span> بانتظار تأكيد الخادم…' : mine ? 'أنت في الصدارة 🥇' : live ? `🔨 زايد الآن ${fmt(min)}` : 'لم يبدأ المزاد بعد'}</button>
        ${min > avail && !mine && live ? '<p class="err">رصيدك المتاح غير كافٍ لهذه المزايدة. <a href="#/shop" class="gold">احصل على عملات</a></p>' : ''}` : '<a class="btn pri full" href="#/lobby" style="margin-top:12px">مزادات أخرى</a>'}
      </div>
      <div class="panel" style="margin-top:14px"><h2 style="margin-top:0">📜 سجل المزايدات</h2><div class="feed">${st.bids.length ? st.bids.map((b) => `<div><span>${b.name === S.me.username ? '<b class="gold">أنت</b>' : esc(b.name)}</span><span class="price">🪙 ${fmt(b.amount)}</span></div>`).join('') : '<p class="mut small">لا توجد مزايدات بعد</p>'}</div></div></div>
    </div>`;
    app.querySelectorAll('[data-bid]').forEach((b) => (b.onclick = () => bid(+b.dataset.bid)));
  };
  S.cleanup = () => { alive = false; try { S.ws?.close(); } catch {} S.ws = null; };
  connect();
};

V.inventory = async () => {
  const [inv, items] = await Promise.all([call('/api/inventory'), call('/api/items')]);
  const owned = new Set(inv.map((i) => i.item_id));
  let tab = 'mine';
  const draw = () => {
    const cats = Object.keys(S.meta.categories);
    app.innerHTML = `<h1>💼 مجموعتي</h1><div class="stats"><div class="stat"><span class="mut small">العناصر</span><b>${fmt(inv.length)}</b></div><div class="stat"><span class="mut small">قيمة المجموعة</span><b class="price">🪙 ${fmt(inv.reduce((s, i) => s + i.value, 0))}</b></div><div class="stat"><span class="mut small">نسبة الاكتمال</span><b>${fmt(Math.round((owned.size / items.length) * 100))}٪</b></div></div>
    <div class="tabs" style="margin-top:16px"><button data-t="mine" class="${tab === 'mine' ? 'on' : ''}">عناصري</button>${cats.map((c) => `<button data-t="${c}" class="${tab === c ? 'on' : ''}">${S.meta.categories[c].icon} ${catAr(c)} ${fmt(items.filter((i) => i.category === c && owned.has(i.id)).length)}/${fmt(items.filter((i) => i.category === c).length)}</button>`).join('')}</div>
    ${tab === 'mine' ? (inv.length ? `<div class="grid">${inv.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">لم تفز بأي عنصر بعد. <a href="#/lobby" class="gold">ادخل مزاداً الآن</a></div>')
      : `<div class="grid">${items.filter((i) => i.category === tab).map((i) => itemCard(i, !owned.has(i.id))).join('')}</div>`}`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
  };
  draw();
};

V.shop = async () => {
  const p = await call('/api/shop/packages');
  app.innerHTML = `<h1>🪙 متجر العملات</h1><p class="mut">عملات المزاد افتراضية تُستخدم داخل اللعبة فقط ولا يمكن سحبها أو استبدالها بأموال حقيقية.</p>
    <div class="empty" style="margin:14px 0">🚀 شراء العملات سيكون متاحاً قريباً عبر تطبيق أندرويد على Google Play. حالياً يمكنك الحصول على العملات مجاناً من المكافأة اليومية!</div>
    <div class="grid">${p.map((x, i) => `<div class="card r-${['common', 'uncommon', 'rare', 'legendary', 'mythical'][i]}"><div class="art"><span class="em">${['🪙', '💰', '💎', '👑', '🏆'][i] || '🪙'}</span></div><div class="body"><div class="name">${esc(x.name)}</div><div class="row"><span class="price">🪙 ${fmt(x.coins)}</span><button class="btn sm" disabled>قريباً</button></div></div></div>`).join('')}</div>
    <h2>🎁 طرق مجانية للحصول على العملات</h2><div class="list"><div class="li">🎁<div class="grow">المكافأة اليومية — حتى ١٬١٠٠ عملة يومياً مع سلسلة الدخول</div>${S.me.daily_available ? '<button class="btn sm pri" id="dly">استلم</button>' : '<span class="mut small">تم الاستلام اليوم</span>'}</div><div class="li">🔓<div class="grow">تُعاد العملات المحجوزة فوراً عندما يزايد عليك لاعب آخر</div></div></div>`;
  const b = $('#dly'); if (b) b.onclick = dailyModal;
};

V.leaderboard = async () => {
  let by = 'wins';
  const draw = async () => {
    const rows = await call('/api/leaderboard?by=' + by);
    app.innerHTML = `<h1>🏆 لوحة المتصدرين</h1><div class="tabs"><button data-b="wins" class="${by === 'wins' ? 'on' : ''}">الأكثر فوزاً</button><button data-b="level" class="${by === 'level' ? 'on' : ''}">أعلى مستوى</button><button data-b="value" class="${by === 'value' ? 'on' : ''}">أغلى مجموعة</button></div>
    <div class="list">${rows.length ? rows.map((r, i) => `<a class="li" href="#/u/${encodeURIComponent(r.username)}"><span class="rank g${i + 1}">${i < 3 ? ['🥇', '🥈', '🥉'][i] : fmt(i + 1)}</span><span class="avatar">${esc(r.avatar)}</span><div class="grow"><b>${esc(r.username)}</b><div class="mut small">المستوى ${fmt(r.level)}</div></div><b class="price">${by === 'wins' ? fmt(r.score) + ' فوز' : by === 'level' ? fmt(r.score) + ' XP' : '🪙 ' + fmt(r.score)}</b></a>`).join('') : '<div class="empty">لا يوجد متصدرون بعد — كن الأول!</div>'}</div>`;
    app.querySelectorAll('[data-b]').forEach((b) => (b.onclick = () => { by = b.dataset.b; draw(); }));
  };
  await draw();
};

const AVATARS = ['🦅', '🦁', '🐆', '🐺', '🦊', '🐉', '👑', '💎', '🏎️', '⚔️', '🧔', '👩', '🧕', '👳', '🤵', '🦸'];
const TX = { signup_bonus: 'هدية التسجيل', daily_reward: 'مكافأة يومية', bid_reserve: 'حجز لمزايدة', bid_release: 'إعادة عملات محجوزة', auction_win: 'دفع قيمة مزاد', admin_grant: 'منحة من الإدارة', purchase: 'شراء عملات' };

V.profile = async () => {
  const u = await loadMe();
  const [hist, tx, friends] = await Promise.all([call('/api/history'), call('/api/wallet/transactions'), call('/api/friends')]);
  let tab = 'hist';
  const pct = Math.min(100, ((u.xp - u.level_xp) / (u.next_level_xp - u.level_xp)) * 100);
  const draw = () => {
    app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><button class="avatar" id="av" style="width:72px;height:72px;font-size:38px;cursor:pointer">${esc(u.avatar)}</button>
      <div style="flex:1;min-width:200px"><h1 style="margin:0">${esc(u.username)} ${u.role === 'admin' ? '<a class="btn sm" href="#/admin">⚙️ لوحة الإدارة</a>' : ''}</h1><div class="mut small">المستوى ${fmt(u.level)} · ${fmt(u.xp)} XP · عضو منذ ${new Date(u.created_at).toLocaleDateString('ar-EG')}</div>
      <div class="xpbar" style="margin-top:8px"><i style="width:${pct}%"></i></div><div class="mut small" style="margin-top:4px">${fmt(u.next_level_xp - u.xp)} XP للمستوى التالي</div></div>
      <button class="btn sm bad" id="lo">تسجيل الخروج</button></div>
    <div class="stats" style="margin-top:14px"><div class="stat"><span class="mut small">إجمالي الرصيد</span><b class="price">🪙 ${fmt(u.balance)}</b></div><div class="stat"><span class="mut small">المتاح</span><b>🪙 ${fmt(u.available)}</b></div><div class="stat"><span class="mut small">المحجوز</span><b>🔒 ${fmt(u.reserved)}</b></div>
    <div class="stat"><span class="mut small">مرات الفوز</span><b>🏆 ${fmt(u.wins)}</b></div><div class="stat"><span class="mut small">مزادات شاركت بها</span><b>🔨 ${fmt(u.joined)}</b></div><div class="stat"><span class="mut small">قيمة المجموعة</span><b>💎 ${fmt(u.collection_value)}</b></div></div>
    <div class="tabs" style="margin-top:16px"><button data-t="hist" class="${tab === 'hist' ? 'on' : ''}">سجل المزادات</button><button data-t="tx" class="${tab === 'tx' ? 'on' : ''}">سجل المعاملات</button><button data-t="fr" class="${tab === 'fr' ? 'on' : ''}">الأصدقاء</button></div>
    <div class="list">${tab === 'hist' ? (hist.length ? hist.map((h) => `<a class="li" href="#/room/${h.id}"><span style="font-size:28px">${h.icon}</span><div class="grow"><b>${esc(h.item_name)}</b><div class="mut small">${fmt(h.my_bids)} مزايدة · أعلى مزايدة لك 🪙 ${fmt(h.my_bid)}</div></div>${h.status === 'open' ? '<span class="gold">جارٍ</span>' : h.won ? '<b style="color:var(--ok)">🏆 فزت</b>' : '<span class="mut">خسرت</span>'}</a>`).join('') : '<div class="empty">لم تشارك في أي مزاد بعد</div>')
      : tab === 'tx' ? tx.map((t) => `<div class="li"><div class="grow"><b>${TX[t.type] || t.type}</b><div class="mut small">${dateAr(t.created_at)}</div></div><b style="color:${t.amount >= 0 ? 'var(--ok)' : 'var(--bad)'}">${t.amount >= 0 ? '+' : '−'}${fmt(Math.abs(t.amount))}</b><span class="mut small">الرصيد ${fmt(t.new_balance)}</span></div>`).join('')
      : `<form id="ff" class="li"><input class="inp" name="u" placeholder="اسم مستخدم صديقك"><button class="btn sm pri">إضافة</button></form>${friends.map((f) => `<div class="li"><span class="avatar">${esc(f.avatar)}</span><a class="grow" href="#/u/${encodeURIComponent(f.username)}"><b>${esc(f.username)}</b><div class="mut small">المستوى ${fmt(f.level)}</div></a><button class="btn sm bad" data-rm="${esc(f.username)}">إزالة</button></div>`).join('') || '<div class="empty">لا يوجد أصدقاء بعد</div>'}`}</div>`;
    app.querySelectorAll('[data-t]').forEach((b) => (b.onclick = () => { tab = b.dataset.t; draw(); }));
    $('#lo').onclick = () => logout();
    $('#av').onclick = () => { modal(`<h1>اختر صورتك</h1><div class="emo-pick">${AVATARS.map((e) => `<button data-e="${e}">${e}</button>`).join('')}</div>`); document.querySelectorAll('[data-e]').forEach((b) => (b.onclick = async () => { S.me = await call('/api/me', { method: 'PATCH', body: { avatar: b.dataset.e } }); paintHeader(); closeModal(); render(); })); };
    const ff = $('#ff'); if (ff) ff.onsubmit = async (e) => { e.preventDefault(); try { await call('/api/friends', { body: { username: e.target.u.value.trim() } }); toast('تمت إضافة الصديق', 'good'); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); } catch (er) { toast(er.message, 'bad'); } };
    app.querySelectorAll('[data-rm]').forEach((b) => (b.onclick = async () => { await call('/api/friends/' + encodeURIComponent(b.dataset.rm), { method: 'DELETE' }); friends.splice(0, friends.length, ...(await call('/api/friends'))); draw(); }));
  };
  draw();
};

V.u = async (name) => {
  const p = await call('/api/users/' + encodeURIComponent(decodeURIComponent(name)));
  app.innerHTML = `<div class="panel" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><span class="avatar" style="width:72px;height:72px;font-size:38px">${esc(p.avatar)}</span><div style="flex:1"><h1 style="margin:0">${esc(p.username)}</h1><div class="mut small">المستوى ${fmt(p.level)} · ${fmt(p.wins)} فوز · قيمة المجموعة 🪙 ${fmt(p.collection_value)}</div></div>
    ${p.username !== S.me.username ? '<button class="btn sm pri" id="af">➕ إضافة صديق</button>' : ''}<button class="btn sm" id="sh">🔗 مشاركة</button></div>
    <h2>💼 المجموعة</h2>${p.items.length ? `<div class="grid">${p.items.map((i) => itemCard(i)).join('')}</div>` : '<div class="empty">لا توجد عناصر بعد</div>'}`;
  const af = $('#af'); if (af) af.onclick = async () => { try { await call('/api/friends', { body: { username: p.username } }); toast('تمت إضافة الصديق', 'good'); } catch (e) { toast(e.message, 'bad'); } };
  $('#sh').onclick = async () => { const url = location.href, text = `شاهد مجموعة ${p.username} في لعبة مزادات 🔨`; if (navigator.share) navigator.share({ title: 'مزادات', text, url }).catch(() => {}); else { await navigator.clipboard.writeText(url); toast('تم نسخ الرابط', 'good'); } };
};

V.admin = async () => {
  if (S.me.role !== 'admin') { location.hash = '#/lobby'; return; }
  let tab = 'stats';
  const draw = async () => {
    let body = '';
    if (tab === 'stats') {
      const s = await call('/api/admin/stats');
      const L = { users: 'المستخدمون', dau: 'نشطون يومياً', mau: 'نشطون شهرياً', auctions: 'إجمالي المزادات', live: 'مزادات مباشرة', circulation: 'العملات المتداولة', reserved: 'عملات محجوزة', purchases: 'عمليات الشراء', items: 'العناصر النشطة', revenue: 'الإيرادات' };
      body = `<div class="stats">${Object.entries(L).map(([k, l]) => `<div class="stat"><span class="mut small">${l}</span><b>${fmt(s[k])}</b></div>`).join('')}</div>`;
    } else if (tab === 'auctions') {
      const [items, list] = await Promise.all([call('/api/admin/items'), call('/api/admin/auctions')]);
      body = `<form id="ca" class="panel"><h2 style="margin-top:0">إنشاء مزاد</h2><label>العنصر</label><select class="inp" name="item_id">${items.filter((i) => i.active).map((i) => `<option value="${i.id}">${i.icon} ${esc(i.name)} — ${rarAr(i.rarity)} — 🪙${fmt(i.value)}</option>`).join('')}</select>
        <div class="stats"><div><label>سعر البداية (اختياري)</label><input class="inp" name="start_price" type="number" min="1"></div><div><label>الحد الأدنى للزيادة (اختياري)</label><input class="inp" name="increment" type="number" min="1"></div>
        <div><label>المدة (دقائق)</label><input class="inp" name="duration_min" type="number" value="5" min="1"></div><div><label>يبدأ بعد (دقائق)</label><input class="inp" name="start_in_min" type="number" value="0" min="0"></div></div>
        <label><input type="checkbox" name="featured"> مزاد مميز</label><button class="btn pri" style="margin-top:10px">إنشاء</button></form>
        <div class="panel" style="margin-top:14px;overflow:auto"><table><tr><th>العنصر</th><th>الحالة</th><th>السعر</th><th>الفائز</th><th>البداية</th><th></th></tr>${list.map((a) => `<tr><td>${a.icon} ${esc(a.item_name)}</td><td>${a.status}</td><td>${fmt(a.final_price || a.current_bid || a.start_price)}</td><td>${esc(a.winner_name || a.top_name || '—')}</td><td>${dateAr(a.starts_at)}</td><td>${a.status === 'open' ? `<button class="btn sm bad" data-cancel="${a.id}">إلغاء</button>` : ''}</td></tr>`).join('')}</table></div>`;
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
    app.innerHTML = `<h1>⚙️ لوحة الإدارة</h1><div class="tabs">${[['stats', 'الإحصائيات'], ['auctions', 'المزادات'], ['users', 'اللاعبون'], ['items', 'العناصر']].map(([k, l]) => `<button data-t="${k}" class="${tab === k ? 'on' : ''}">${l}</button>`).join('')}</div>${body}`;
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
  const [, view = 'lobby', arg] = location.hash.split('/');
  const authed = !!S.access;
  $('#top').hidden = $('#nav').hidden = !authed || view === 'login';
  if (!authed && view !== 'login') { location.hash = '#/login'; return; }
  if (authed && view === 'login') { location.hash = '#/lobby'; return; }
  document.querySelectorAll('#nav a').forEach((a) => a.classList.toggle('on', a.dataset.v === view));
  try {
    if (!S.meta) S.meta = await call('/api/meta');
    if (authed && !S.me) { await loadMe(); if (S.me.daily_available) setTimeout(dailyModal, 600); }
    await (V[view] || V.lobby)(arg);
    window.scrollTo?.({ top: 0 });
  } catch (e) { app.innerHTML = `<div class="empty">⚠️ ${esc(e.message)}<br><br><button class="btn" onclick="render()">إعادة المحاولة</button></div>`; }
}
window.addEventListener('hashchange', render);
render();
