/* SmartLibrary veb-ilovasi (xodimlar). Prototip ekranlari, ma'lumotlar /api dan. */
'use strict';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const val = id => (($('#' + id) || {}).value || '').trim();
const fm = n => String(n ?? 0).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const dt = s => { if (!s) return '—'; const d = new Date(s); return isNaN(d) ? esc(s) : d.toLocaleDateString('uz-UZ', {day: '2-digit', month: '2-digit', year: 'numeric'}); };
const dtt = s => s ? new Date(s).toLocaleString('uz-UZ', {day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit'}) : '—';
const opt = (list, cur) => list.map(([v, t]) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(t)}</option>`).join('');

/* ---------- API ---------- */
let TOKEN = localStorage.getItem('sl_token') || '';
async function api(path, {method = 'GET', body, blob, form} = {}) {
  const h = {};
  if (TOKEN) h.Authorization = 'Token ' + TOKEN;
  let b;
  if (form) b = form; else if (body !== undefined) { h['Content-Type'] = 'application/json'; b = JSON.stringify(body); }
  let r;
  try { r = await fetch('/api/' + path, {method, headers: h, body: b}); }
  catch (e) { throw new Error("Server bilan aloqa yo'q. Internetni tekshiring"); }
  if (r.status === 401 && !path.startsWith('auth/login')) { setToken(''); S.user = null; draw(); throw new Error('Qaytadan kiring'); }
  if (r.status === 204) return null;
  if (blob && r.ok) return r.blob();
  const ct = r.headers.get('content-type') || '';
  const data = ct.includes('json') ? await r.json() : await r.text();
  if (!r.ok) { const e = new Error((data && data.detail) || `Xato (${r.status})`); e.code = data && data.code; throw e; }
  return data;
}
const list = d => Array.isArray(d) ? d : (d && d.results) || [];
function setToken(t) { TOKEN = t; t ? localStorage.setItem('sl_token', t) : localStorage.removeItem('sl_token'); }
async function download(path, fallbackName) {
  try {
    const b = await api(path, {blob: true});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = fallbackName; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  } catch (e) { note(0, e.message); }
}
async function imgUrl(path) { const b = await api(path, {blob: true}); return URL.createObjectURL(b); }

/* ---------- Holat va chizish ---------- */
const S = {user: null, role: null, tab: null, p: {}, msg: null, tmp: null};
const ROLE_LABEL = {super: 'Super-admin', admin: 'Admin', librarian: 'Kutubxonachi'};
const NAV = {
  super: [['org', 'Muassasalar'], ['plan', 'Tariflar'], ['pay', "To'lovlar"], ['stat', 'Statistika'], ['plog', 'Jurnal'], ['sa', 'Super-adminlar'], ['tic', 'Murojaatlar']],
  admin: [['dash', 'Bosh sahifa'], ['rep', 'Hisobotlar'], ['staff', 'Xodimlar'], ['fin', 'Jarimalar'], ['wo', 'Hisobdan chiqarish'], ['scan', '📱 ISBN Navbati'], ['set', 'Sozlamalar'], ['log', 'Jurnal'], ['tic', 'Murojaatlar']],
  librarian: [['lend', 'Berish'], ['ret', 'Qaytarish'], ['cat', 'Katalog'], ['mem', "O'quvchilar"], ['res', 'Band qilish'], ['fin', 'Jarimalar'], ['rev', 'Sharhlar'], ['wo', 'Hisobdan chiqarish'], ['scan', '📱 ISBN Navbati']],
};
let drawId = 0;
function msgHtml() { return S.msg ? `<div class="m ${S.msg.ok ? 'ok' : 'er'}" role="status">${S.msg.html ? S.msg.t : esc(S.msg.t)}</div>` : ''; }
function note(ok, t, html) { S.msg = {ok, t, html}; const el = $('#msg'); if (el) { el.innerHTML = msgHtml(); el.scrollIntoView({block: 'nearest'}); } }
async function refresh(ok, t, html) { await draw(); if (t) note(ok, t, html); }
function go(tab, p = {}) { S.tab = tab; S.p = p; S.msg = null; location.hash = tab; draw(); window.scrollTo(0, 0); }
function setRole(r) { S.role = r; localStorage.setItem('sl_role', r); go(NAV[r][0][0]); }

async function draw() {
  const id = ++drawId;
  const app = $('#app');
  if (!S.user) { app.innerHTML = loginHtml(); return; }
  if (S.user.must_change_password) { app.innerHTML = changePwHtml(); return; }
  const u = S.user;
  const roles = u.roles || [];
  if (!roles.includes(S.role)) S.role = roles[0];
  if (!NAV[S.role] || !NAV[S.role].some(([k]) => k === S.tab)) S.tab = NAV[S.role][0][0];
  const head = `<header class="hd np"><b>SmartLibrary <small>${esc(u.org ? u.org.name : 'Platforma')}</small></b><div class="rl">${roles.length > 1 ? roles.map(r => `<button class="b ${S.role === r ? 'on' : ''}" onclick="setRole('${r}')">${ROLE_LABEL[r]}</button>`).join('') : `<span>${ROLE_LABEL[roles[0]]}</span>`}<span>${esc(u.full_name)}</span><button class="b" onclick="logout()">Chiqish</button></div></header>
<nav class="nv np">${NAV[S.role].map(([k, v]) => `<button class="b ${S.tab === k ? 'on' : ''}" onclick="go('${k}')">${v}</button>`).join('')}</nav>`;
  app.innerHTML = head + `<main><div id="msg">${msgHtml()}</div><div id="body"><p class="mu">Yuklanmoqda…</p></div></main>`;
  let html;
  try { html = await SCREENS[S.tab](); }
  catch (e) { html = `<div class="m er">${esc(e.message)}</div>`; }
  if (id !== drawId) return;
  $('#body').innerHTML = html;
  const f = $('#body [autofocus]'); if (f) f.focus();
}

/* ---------- Tasdiqlash oynasi (muhim amallar) ---------- */
let CF = null;
function ask(title, text, action, twoStep) { CF = {title, text, action, two: !!twoStep, step: 1, ck: false}; drawModal(); }
function drawModal() {
  const m = $('#modal');
  if (!CF) { m.innerHTML = ''; return; }
  const s2 = CF.two && CF.step === 2;
  m.innerHTML = `<div class="ov" role="dialog" aria-modal="true"><div class="md"><b style="font-size:17px">${esc(CF.title)}</b><p>${s2 ? 'Bu amalni yana bir bor tasdiqlang. ' : ''}${esc(CF.text)}</p>${s2 ? `<label class="g"><input type="checkbox" onchange="CF.ck=this.checked;drawModal()" ${CF.ck ? 'checked' : ''}> Oqibatlarini tushundim</label>` : ''}<div class="g" style="justify-content:flex-end;margin-top:14px"><button class="b" onclick="CF=null;drawModal()">Bekor qilish</button><button class="b bp" onclick="cfOk()" ${s2 && !CF.ck ? 'disabled' : ''}>${CF.two && CF.step === 1 ? 'Davom etish' : 'Tasdiqlash'}</button></div></div></div>`;
}
async function cfOk() { if (CF.two && CF.step === 1) { CF.step = 2; drawModal(); return; } const a = CF.action; CF = null; drawModal(); try { await a(); } catch (e) { note(0, e.message); } }
function tempPw(login, pwd, label) {
  S.tmp = {login, pwd, label};
  $('#modal').innerHTML = `<div class="ov" role="dialog" aria-modal="true"><div class="md"><b style="font-size:17px">${esc(label)}</b><p>Login: <b>${esc(login)}</b><br>Vaqtinchalik parol: <b class="pw">${esc(pwd)}</b></p><p class="mu">Parol faqat shu yerda va bir marta ko'rsatiladi. Egasiga yetkazing, u birinchi kirishda uni almashtiradi.</p><div class="g" style="justify-content:flex-end"><button class="b bp" onclick="S.tmp=null;$('#modal').innerHTML=''">Yozib oldim, yopish</button></div></div></div>`;
}

/* ---------- Kirish ---------- */
function loginHtml() {
  return `<div class="login"><div class="c"><h2>SmartLibrary</h2><p class="mu">Xodimlar uchun kirish</p><div id="msg">${msgHtml()}</div><form onsubmit="doLogin(event)" class="fg" style="grid-template-columns:1fr"><label class="mu">Login<input id="lu" class="in" autocomplete="username" required autofocus></label><label class="mu">Parol<input id="lp" class="in" type="password" autocomplete="current-password" required></label><button class="b bp">Kirish</button></form><p class="mu">O'quvchilar Telegram bot orqali foydalanadi.</p></div></div>`;
}
async function doLogin(e) {
  e.preventDefault();
  try {
    const r = await api('auth/login', {method: 'POST', body: {username: val('lu'), password: $('#lp').value}});
    setToken(r.token); S.user = r.user; S.msg = null;
    S.role = localStorage.getItem('sl_role'); S.tab = (location.hash || '').slice(1);
    draw();
  } catch (err) { note(0, err.message); }
}
function changePwHtml() {
  return `<div class="login"><div class="c"><h2>Parolni almashtiring</h2><p class="mu">Siz vaqtinchalik parol bilan kirdingiz. Davom etish uchun yangi parol o'rnating (kamida 8 belgi, faqat raqam bo'lmasin).</p><div id="msg">${msgHtml()}</div><form onsubmit="doChangePw(event)" class="fg" style="grid-template-columns:1fr"><label class="mu">Joriy (vaqtinchalik) parol<input id="po" class="in" type="password" required autofocus></label><label class="mu">Yangi parol<input id="pn" class="in" type="password" minlength="8" required></label><label class="mu">Yangi parol (takror)<input id="pn2" class="in" type="password" required></label><button class="b bp">Saqlash</button></form><button class="b" onclick="logout()">Chiqish</button></div></div>`;
}
async function doChangePw(e) {
  e.preventDefault();
  if ($('#pn').value !== $('#pn2').value) return note(0, 'Yangi parollar mos emas');
  try {
    const r = await api('auth/change-password', {method: 'POST', body: {old_password: $('#po').value, new_password: $('#pn').value}});
    setToken(r.token); S.user = r.user; S.msg = {ok: 1, t: 'Parol almashtirildi'}; draw();
  } catch (err) { note(0, err.message); }
}
async function logout() { try { await api('auth/logout', {method: 'POST'}); } catch (_) {} setToken(''); S.user = null; S.msg = null; draw(); }

/* ---------- Skaner (telefon kamerasi; USB skaner klaviatura kabi ishlaydi) ---------- */
let SC = null;
function loadZXing() {
  if (window.ZXing) return Promise.resolve();
  return new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/@zxing/library@0.21.3/umd/index.min.js'; s.onload = ok; s.onerror = () => no(new Error('Skaner kutubxonasi yuklanmadi')); document.head.appendChild(s); });
}
async function scan(inputId, after) {
  $('#modal').innerHTML = `<div class="ov"><div class="md"><b>Skanerlash</b><div class="vw" style="margin:10px 0"><video id="sv" playsinline muted></video><div class="fr"></div></div><div id="sm" class="mu">Kamera yoqilmoqda…</div><div class="g" style="justify-content:flex-end;margin-top:10px"><button class="b" onclick="stopScan()">Yopish</button></div></div></div>`;
  try {
    await loadZXing();
    const h = new Map(), F = ZXing.BarcodeFormat;
    h.set(ZXing.DecodeHintType.POSSIBLE_FORMATS, [F.EAN_13, F.EAN_8, F.UPC_A, F.CODE_128, F.CODE_39, F.QR_CODE]);
    h.set(ZXing.DecodeHintType.TRY_HARDER, true);
    SC = new ZXing.BrowserMultiFormatReader(h);
    await SC.decodeFromConstraints({video: {facingMode: {ideal: 'environment'}, width: {ideal: 1920}, height: {ideal: 1080}}}, $('#sv'), x => {
      if (!x) return;
      const el = $('#' + inputId); if (el) el.value = x.getText();
      if (navigator.vibrate) navigator.vibrate(60);
      stopScan(); if (after) after();
    });
    $('#sm').textContent = 'Shtrix-kod yoki QR kodni ramka ichiga keltiring.';
  } catch (e) { const m = $('#sm'); if (m) m.innerHTML = `<span style="color:var(--rd)">${esc(e.message || e.name)}. Kameraga ruxsat bering yoki kodni qo'lda kiriting.</span>`; }
}
function stopScan() { if (SC) { SC.reset(); SC = null; } $('#modal').innerHTML = ''; }
const scanBtn = (id, after) => `<button type="button" class="b" onclick="scan('${id}'${after ? ',' + after : ''})" title="Kamera bilan skanerlash">📷</button>`;

/* ---------- ISBN bo'yicha internetdan ma'lumot (demo/skaner.html dan) ---------- */
function isbnOk(c) {
  if (/^\d{13}$/.test(c)) { let s = 0; for (let i = 0; i < 12; i++) s += c[i] * (i % 2 ? 3 : 1); return (10 - s % 10) % 10 == c[12]; }
  if (/^\d{9}[\dX]$/.test(c)) { let s = 0; for (let i = 0; i < 9; i++) s += c[i] * (10 - i); return (c[9] == 'X' ? 10 : +c[9]) == (11 - s % 11) % 11; }
  return false;
}
async function getJSON(u) { const c = new AbortController(), t = setTimeout(() => c.abort(), 8000); try { const r = await fetch(u, {signal: c.signal}); if (!r.ok) throw new Error(r.status); return await r.json(); } finally { clearTimeout(t); } }
const LANG = {uz: "O'zbek", ru: 'Rus', en: 'Ingliz', tr: 'Turk'};
async function isbnLookup() {
  const i = val('b_isbn').replace(/[\s-]/g, '').toUpperCase();
  if (!isbnOk(i)) return note(0, "ISBN noto'g'ri: 10 yoki 13 xona va tekshiruv raqami mos bo'lishi kerak");
  note(1, 'Internetdan qidirilmoqda…');
  let b = null;
  try { const j = await getJSON('https://www.googleapis.com/books/v1/volumes?q=isbn:' + i); const v = j.items && j.items[0] && j.items[0].volumeInfo; if (v) b = {title: [v.title, v.subtitle].filter(Boolean).join(': '), authors: (v.authors || []).join(', '), publisher: v.publisher || '', year: (v.publishedDate || '').slice(0, 4), pages: v.pageCount || '', language: LANG[v.language] || v.language || '', description: v.description || '', cover_url: ((v.imageLinks && (v.imageLinks.thumbnail || v.imageLinks.smallThumbnail)) || '').replace(/^http:/, 'https:')}; } catch (_) {}
  if (!b || !b.authors) { try { const j = await getJSON('https://openlibrary.org/api/books?format=json&jscmd=data&bibkeys=ISBN:' + i); const v = j['ISBN:' + i]; if (v) { const y = String(v.publish_date || '').match(/\d{4}/); const o = {title: v.title, authors: (v.authors || []).map(x => x.name).join(', '), publisher: (v.publishers || []).map(x => x.name).join(', '), year: y ? y[0] : '', pages: v.number_of_pages || '', cover_url: (v.cover && (v.cover.medium || v.cover.small) || '').replace(/^http:/, 'https:')}; b = b ? Object.fromEntries(Object.keys({...o, ...b}).map(k => [k, b[k] || o[k] || ''])) : o; } } catch (_) {} }
  if (!b) return note(0, "Bu ISBN bazalarda topilmadi. Ma'lumotlarni qo'lda kiriting");
  for (const k of ['title', 'authors', 'publisher', 'year', 'pages', 'language', 'description', 'cover_url']) { const el = $('#b_' + k); if (el && b[k]) el.value = b[k]; }
  note(1, "Topildi. Ma'lumotlarni tekshirib chiqing");
}

/* ---------- Umumiy bloklar ---------- */
const stat = (v, l, red) => `<div class="c"><b${red ? ' style="color:var(--rd)"' : ''}>${esc(v)}</b><span>${esc(l)}</span></div>`;
const bar = (l, v, m) => `<div class="g" style="flex-wrap:nowrap;margin:6px 0"><span style="width:160px;font-size:13px">${esc(l)}</span><div class="bar"><i style="width:${m ? v / m * 100 : 0}%"></i></div><b style="width:50px;text-align:right">${esc(v)}</b></div>`;
const daysTag = d => d == null ? '' : d < 0 ? `<span class="tg x">${-d} kun kechikkan</span>` : d === 0 ? '<span class="tg w">bugun</span>' : `<span class="tg">${d} kun qoldi</span>`;
const empty = (n, t) => `<tr><td colspan="${n}" class="mu">${t || "Hech narsa yo'q"}</td></tr>`;
const isLib = () => S.user.roles.includes('librarian') && S.role === 'librarian';
const isAdm = () => S.user.roles.includes('admin') && S.role === 'admin';

const SCREENS = {};

/* ================= KUTUBXONACHI ================= */
SCREENS.lend = async () => {
  const d = await api('dashboard');
  S.p.member = S.p.member || null;
  const m = S.p.member;
  return `<h2>Kitob berish</h2><div class="st">${stat(d.issued_today, 'Bugun berildi')}${stat(d.returned_today, 'Bugun qaytdi')}${stat(d.open, "Hozir qo'lda")}${stat(d.overdue, 'Muddati o\'tgan', 1)}</div>
<div class="c"><form class="g" onsubmit="event.preventDefault();checkCard()"><label class="mu">1. Kutubxona kartasi<span class="g"><input id="l_card" class="in" placeholder="Karta raqami" value="${esc(m ? m.member.card_number : '')}" ${m ? '' : 'autofocus'}>${scanBtn('l_card', 'checkCard')}<button class="b">Tekshirish</button></span></label></form>
${m ? `<div class="c bx" style="margin:12px 0;--cl:${m.can_borrow ? 'var(--g)' : 'var(--rd)'}"><b>${esc(m.member.full_name)}</b> <span class="mu">#${esc(m.member.card_number)} · ${esc(m.member.group || '')}</span><div>${m.can_borrow ? `Kitob berish mumkin. Qo'lida: ${m.open_loans.length}/${m.max_loans}` : `<b style="color:var(--rd)">${esc(m.message)}</b>`}</div>${m.open_loans.map(l => `<div class="g" style="justify-content:space-between;padding:4px 0"><span>${esc(l.book_title)} <span class="mu">${esc(l.barcode)}</span></span>${daysTag(l.days_left)}</div>`).join('')}</div>
<form class="g" onsubmit="event.preventDefault();doLend()"><label class="mu">2. Nusxa shtrix-kodi<span class="g"><input id="l_bc" class="in" placeholder="Shtrix-kod" autofocus ${m.can_borrow ? '' : 'disabled'}>${m.can_borrow ? scanBtn('l_bc', 'doLend') : ''}<button class="b bp" ${m.can_borrow ? '' : 'disabled'}>Berish</button></span></label><button type="button" class="b" onclick="S.p.member=null;draw()">Boshqa o'quvchi</button></form>` : '<p class="mu">USB skaner bo\'lsa, maydonni bosib kartani skanerlang: kod o\'zi yoziladi.</p>'}</div>`;
};
async function checkCard() {
  const card = val('l_card'); if (!card) return note(0, 'Karta raqamini kiriting');
  try { S.p.member = await api('loans/check?card=' + encodeURIComponent(card)); S.msg = null; draw(); }
  catch (e) { S.p.member = null; note(0, e.message); }
}
async function doLend() {
  const bc = val('l_bc'); if (!bc) return note(0, 'Shtrix-kodni kiriting');
  try {
    const r = await api('loans/lend', {method: 'POST', body: {card: S.p.member.member.card_number, barcode: bc}});
    S.p.member = await api('loans/check?card=' + encodeURIComponent(S.p.member.member.card_number));
    refresh(1, r.message);
  } catch (e) {
    note(0, e.message + (e.code === 'copy_loaned' || e.code === 'copy_held' ? ". «Band qilish» bo'limidan navbatga yozish mumkin" : ''));
  }
}

SCREENS.ret = async () => {
  const st = S.p.state || 'open', q = S.p.q || '';
  const lres = await api(`loans?state=${st}&q=${encodeURIComponent(q)}&page=${S.p.page || 1}`), loans = list(lres);
  return `<h2>Qaytarish</h2><div class="c"><form class="g" onsubmit="event.preventDefault();doReturn(val('r_bc'))"><input id="r_bc" class="in" placeholder="Nusxa shtrix-kodi" autofocus>${scanBtn('r_bc', "()=>doReturn(val('r_bc'))")}<button class="b bp">Qabul qilish</button></form></div>
<div class="c"><form class="g" onsubmit="event.preventDefault();S.p.q=val('r_q');S.p.page=1;draw()"><select class="in" onchange="S.p.state=this.value;S.p.page=1;draw()">${opt([['open', "Qo'ldagilar"], ['overdue', "Muddati o'tganlar"]], st)}</select><input id="r_q" class="in" placeholder="O'quvchi, kitob, karta" value="${esc(q)}"><button class="b">Qidirish</button></form></div>
<div class="c sc"><table><tr><th>Kitob<th>O'quvchi<th>Muddat<th></tr>${loans.map(l => `<tr><td><b>${esc(l.book_title)}</b><br><span class="mu">${esc(l.barcode)}</span><td>${esc(l.member_name)}<br><span class="mu">#${esc(l.card_number)}</span><td>${dt(l.due_date)} ${daysTag(l.days_left)}<td><button class="b bp" data-bc="${esc(l.barcode)}" onclick="doReturn(this.dataset.bc)">Qabul qilish</button>`).join('') || empty(4)}</table><div class="mu">${lres.count ?? loans.length} ta</div>${pager(lres)}</div>`;
};
async function doReturn(bc) {
  if (!bc) return note(0, 'Shtrix-kodni kiriting');
  try { const r = await api('loans/return', {method: 'POST', body: {barcode: bc}}); refresh(1, r.message); }
  catch (e) { note(0, e.message); }
}

SCREENS.cat = async () => {
  if (S.p.book) return bookCard(S.p.book);
  const q = S.p.q || '';
  const [res, genres] = await Promise.all([api('books?q=' + encodeURIComponent(q) + (S.p.genre ? '&genre=' + encodeURIComponent(S.p.genre) : '') + '&page=' + (S.p.page || 1)), api('books/genres')]);
  const books = list(res);
  const canEdit = isLib();
  return `<h2>Katalog</h2><div class="c"><form class="g" onsubmit="event.preventDefault();S.p.q=val('c_q');S.p.page=1;draw()"><input id="c_q" class="in" style="flex:1" placeholder="Nomi, muallif, ISBN yoki janr" value="${esc(q)}" autofocus><select class="in" onchange="S.p.genre=this.value;S.p.page=1;draw()"><option value="">Barcha janrlar</option>${opt(genres.map(g => [g, g]), S.p.genre)}</select><button class="b">Qidirish</button>${canEdit ? `<button type="button" class="b bp" onclick="S.p.add=!S.p.add;draw()">${S.p.add ? 'Yopish' : 'Yangi kitob'}</button>` : ''}</form>${S.p.add ? bookForm() : ''}</div>
<div class="c sc"><div class="mu">${res.count ?? books.length} ta kitob</div><table><tr><th>Nomi<th>Muallif<th>Janr<th>Mavjud<th>Reyting</tr>${books.map(b => `<tr><td><button class="lk" onclick="S.p.book=${b.id};draw()">${esc(b.title)}</button>${b.isbn ? `<br><span class="mu">${esc(b.isbn)}</span>` : ''}<td>${esc(b.authors)}<td>${esc(b.genre)}<td>${b.available}/${b.total}<td>${b.rating ? `${b.rating.avg.toFixed(1)} ★ <span class="mu">(${b.rating.n})</span>` : '<span class="mu">—</span>'}`).join('') || empty(5)}</table>${pager(res)}</div>
${canEdit ? `<div class="c"><b>Excel'dan import</b><p class="mu">Birinchi qator sarlavha: Nomi, Muallif, ISBN, Janr, Nashriyot, Yili, Nusxa. Har bir nusxaga shtrix-kod avtomatik beriladi.</p><div class="g"><input id="c_file" type="file" accept=".xlsx" class="in"><button class="b" onclick="importXlsx()">Yuklash</button></div></div>` : ''}`;
};
const pager = r => (r && (r.next || r.previous)) ? `<div class="g" style="margin-top:10px">${r.previous ? `<button class="b" onclick="S.p.page=(S.p.page||1)-1;draw()">← Oldingi</button>` : ''}${r.next ? `<button class="b" onclick="S.p.page=(S.p.page||1)+1;draw()">Keyingi →</button>` : ''}</div>` : '';
function bookForm(b = {}) {
  const f = (k, l, t = 'text') => `<label class="mu">${l}<input id="b_${k}" class="in" type="${t}" value="${esc(b[k] ?? '')}"></label>`;
  return `<div style="position:relative"><div style="position:absolute;top:0;right:0;cursor:pointer;z-index:10" onclick="showMobileQR()" title="Mobil ilovadan kirish uchun QR kod"><svg width="50" height="50" viewBox="0 0 50 50"><rect width="50" height="50" rx="6" fill="#007bff"/><path d="M12 12h8v8h-8zm10 0h2v2h-2zm6 0h8v8h-8zm-16 10h2v2h-2zm6 0h2v2h-2zm6 0h2v2h-2zm6 0h2v2h-2zm-16 6h8v8h-8zm10 0h2v2h-2zm6 0h8v8h-8z" fill="white"/></svg></div><div class="fg" style="margin-top:12px"><label class="mu">ISBN<span class="g" style="flex-wrap:nowrap"><input id="b_isbn" class="in" style="flex:1" value="${esc(b.isbn || '')}" inputmode="numeric">${scanBtn('b_isbn', 'isbnLookup')}<button type="button" class="b" onclick="isbnLookup()">Topish</button></span></label>${f('title', 'Nomi *')}${f('authors', 'Muallif(lar)')}${f('genre', 'Janr')}${f('publisher', 'Nashriyot')}${f('year', 'Yili', 'number')}${f('pages', 'Sahifalar', 'number')}${f('language', 'Tili')}${f('cover_url', 'Muqova (URL)')}${b.id ? '' : `<label class="mu">Nusxalar soni<input id="b_copies" class="in" type="number" min="0" value="1"></label>`}<label class="mu" style="grid-column:1/-1">Tavsif<textarea id="b_description" class="in" rows="2">${esc(b.description || '')}</textarea></label><button class="b bp" onclick="saveBook(${b.id || 0})">${b.id ? 'Saqlash' : "Katalogga qo'shish"}</button></div></div>`;
}
async function saveBook(id) {
  const body = {}; for (const k of ['isbn', 'title', 'authors', 'genre', 'publisher', 'language', 'cover_url', 'description']) body[k] = val('b_' + k);
  for (const k of ['year', 'pages']) body[k] = val('b_' + k) ? +val('b_' + k) : null;
  if (!body.title) return note(0, 'Kitob nomini kiriting');
  try {
    if (id) { await api('books/' + id, {method: 'PATCH', body}); S.p.edit = 0; return refresh(1, "Ma'lumotlar saqlandi"); }
    body.copies = +val('b_copies') || 0;
    const r = await api('books', {method: 'POST', body});
    S.p = {book: r.id}; refresh(1, `«${r.title}» qo'shildi.` + (r.copies.length ? ` Shtrix-kodlar: ${r.copies.join(', ')}` : ''));
  } catch (e) { note(0, e.message); }
}
async function importXlsx() {
  const f = $('#c_file').files[0]; if (!f) return note(0, 'Faylni tanlang');
  const fd = new FormData(); fd.append('file', f);
  try { const r = await api('books/import', {method: 'POST', form: fd}); refresh(1, `${r.books_created} ta kitob, ${r.copies_added} ta nusxa qo'shildi.` + (r.errors.length ? ' Ogohlantirish: ' + r.errors.join('; ') : '')); }
  catch (e) { note(0, e.message); }
}
async function bookCard(id) {
  const b = await api('books/' + id);
  const lib = isLib();
  const r = b.rating;
  return `<button class="b" onclick="S.p={};draw()">← Katalogga qaytish</button><h2 style="margin-top:12px">${esc(b.title)}</h2>
<div class="c bx"><b>Ma'lumot</b><div class="g" style="gap:22px;margin-top:8px">${[['Muallif', b.authors], ['ISBN', b.isbn], ['Janr', b.genre], ['Nashriyot', b.publisher], ['Yili', b.year], ['Mavjud', `${b.available}/${b.total}`], ['Navbatda', b.queue]].map(([l, v]) => `<span><span class="mu">${l}</span><br><b>${esc(v ?? '—') || '—'}</b></span>`).join('')}</div>${r ? `<div style="margin-top:10px"><b>${r.avg.toFixed(1)} ★</b> <span class="mu">(${r.n} ta sharh)</span>${b.criteria.map((c, i) => `<div class="g" style="flex-wrap:nowrap;font-size:13px"><span style="width:110px" class="mu">${esc(c)}</span><div class="bar"><i style="width:${r.criteria[i] * 20}%"></i></div><b>${r.criteria[i].toFixed(1)}</b></div>`).join('')}</div>` : ''}${lib ? `<div class="g" style="margin-top:10px"><button class="b" onclick="S.p.edit=!S.p.edit;draw()">${S.p.edit ? 'Yopish' : 'Tahrirlash'}</button></div>${S.p.edit ? bookForm(b) : ''}` : ''}</div>
<div class="c"><b>Nusxalar</b>${lib ? `<div class="g" style="margin:10px 0"><input id="cp_n" class="in" type="number" min="1" value="1" style="width:80px" aria-label="Soni"><button class="b" onclick="addCopies(${b.id})">Nusxa qo'shish (avto shtrix-kod)</button><input id="cp_bc" class="in" placeholder="yoki mavjud yorliq kodi"><button class="b" onclick="addCopies(${b.id},1)">Qo'shish</button></div>` : ''}<div class="sc"><table><tr><th>Shtrix-kod<th>Holat<th></tr>${b.copies.map(c => `<tr><td><b>${esc(c.barcode)}</b><td><span class="tg ${c.status === 'written_off' ? 'x' : c.status === 'available' ? '' : 'w'}">${esc(c.status_label)}</span><td>${c.status !== 'written_off' ? `<button class="b" onclick="printLabel(${c.id})">Yorliq</button>` : ''}`).join('') || empty(3, "Nusxa yo'q")}</table></div></div>`;
}
async function addCopies(id, manual) {
  const body = manual ? {barcodes: [val('cp_bc')].filter(Boolean)} : {count: +val('cp_n') || 1};
  if (manual && !body.barcodes.length) return note(0, 'Yorliq kodini kiriting');
  try { const r = await api(`books/${id}/copies`, {method: 'POST', body}); refresh(1, `Qo'shildi: ${r.map(c => c.barcode).join(', ')}`); }
  catch (e) { note(0, e.message); }
}
async function printLabel(copyId) {
  try {
    const c = await api('copies/' + copyId), u = await imgUrl(`copies/${copyId}/label`);
    printHtml(`<div style="display:inline-block;border:1px dashed #999;padding:8px;text-align:center;font:12px sans-serif"><img src="${u}" style="width:120px;height:120px"><br><b>${esc(c.barcode)}</b><br>${esc(c.book_title).slice(0, 40)}</div>`);
  } catch (e) { note(0, e.message); }
}
function printHtml(inner) {
  const w = window.open('', '_blank', 'width=500,height=600');
  if (!w) return note(0, 'Brauzer yangi oynani blokladi');
  w.document.write(`<!doctype html><meta charset="utf-8"><title>Chop etish</title><body style="margin:20px">${inner}<script>setTimeout(()=>print(),400)<\/script></body>`);
  w.document.close();
}

SCREENS.mem = async () => {
  if (S.p.member) return memberCard(S.p.member);
  const q = S.p.q || '';
  const res = await api('members?q=' + encodeURIComponent(q) + '&page=' + (S.p.page || 1));
  const lib = isLib();
  return `<h2>O'quvchilar</h2>${lib ? `<div class="c"><b>Ro'yxatga olish</b><div class="fg" style="margin-top:8px"><label class="mu">Ism familiya *<input id="m_n" class="in"></label><label class="mu">Sinf / guruh<input id="m_g" class="in"></label><label class="mu">Telefon<input id="m_p" class="in"></label><label class="mu">Karta raqami<input id="m_c" class="in" placeholder="bo'sh: avtomatik"></label><button class="b bp" onclick="addMember()">Ro'yxatga olish</button></div></div>` : ''}
<div class="c"><form class="g" onsubmit="event.preventDefault();S.p.q=val('m_q');S.p.page=1;draw()"><input id="m_q" class="in" style="flex:1" placeholder="Ism, karta, telefon, sinf" value="${esc(q)}"><button class="b">Qidirish</button></form></div>
<div class="c sc"><table><tr><th>Karta<th>Ism<th>Sinf<th>Qo'lida<th>Bot</tr>${list(res).map(m => `<tr><td>#${esc(m.card_number)}<td><button class="lk" onclick="S.p.member=${m.id};draw()">${esc(m.full_name)}</button>${m.is_active ? '' : ' <span class="tg x">faol emas</span>'}<td>${esc(m.group)}<td>${m.open_loans} ta<td>${m.telegram_linked ? '<span class="tg">ulangan</span>' : '<span class="mu">yo\'q</span>'}`).join('') || empty(5)}</table>${pager(res)}</div>`;
};
async function addMember() {
  const body = {full_name: val('m_n'), group: val('m_g'), phone: val('m_p'), card_number: val('m_c')};
  if (!body.full_name) return note(0, 'Ism familiyani kiriting');
  try { const m = await api('members', {method: 'POST', body}); S.p = {member: m.id}; refresh(1, `${m.full_name} ro'yxatga olindi. Karta: #${m.card_number}`); }
  catch (e) { note(0, e.message); }
}
async function memberCard(id) {
  const m = await api('members/' + id);
  const lib = isLib();
  const bot = S.user.org && S.user.org.bot_username;
  return `<button class="b" onclick="S.p={};draw()">← Ro'yxatga qaytish</button><h2 style="margin-top:12px">${esc(m.full_name)} ${m.is_active ? '' : '<span class="tg x">faol emas</span>'}</h2>
<div class="c bx" style="--cl:${m.can_borrow.ok ? 'var(--g)' : 'var(--rd)'}"><b>Karta #${esc(m.card_number)}</b><div class="g" style="gap:22px;margin-top:8px"><span><span class="mu">Sinf/guruh</span><br><b>${esc(m.group || '—')}</b></span><span><span class="mu">Telefon</span><br><b>${esc(m.phone || '—')}</b></span><span><span class="mu">Jarima ballari</span><br><b>${m.points}</b></span><span><span class="mu">Telegram</span><br><b>${m.telegram_linked ? 'ulangan' : 'ulanmagan'}</b></span></div><p>${m.can_borrow.ok ? 'Kitob berish mumkin' : `<b style="color:var(--rd)">${esc(m.can_borrow.message)}</b>`}</p>
${lib ? `<div class="g"><button class="b bp" onclick="printCard(${m.id})">Kartani chop etish</button><button class="b" onclick="newLinkCode(${m.id})">Yangi bot kodi</button><button class="b" onclick="S.p.edit=!S.p.edit;draw()">Tahrirlash</button><button class="b ${m.is_active ? 'dg' : ''}" onclick="toggleMember(${m.id},${!m.is_active})">${m.is_active ? 'Faolsizlantirish' : 'Faollashtirish'}</button></div>${m.link_code && !m.telegram_linked ? `<p class="mu">Botni ulash kodi: <b class="pw">${esc(m.link_code)}</b> — o'quvchi botga shu kodni yuboradi${bot ? ` (@${esc(bot)})` : ''}. Kod bir martalik.</p>` : ''}${S.p.edit ? `<div class="fg"><label class="mu">Ism<input id="me_n" class="in" value="${esc(m.full_name)}"></label><label class="mu">Sinf<input id="me_g" class="in" value="${esc(m.group)}"></label><label class="mu">Telefon<input id="me_p" class="in" value="${esc(m.phone)}"></label><button class="b bp" onclick="saveMember(${m.id})">Saqlash</button></div>` : ''}` : ''}</div>
<div class="c sc"><b>Kitoblar tarixi</b><table><tr><th>Kitob<th>Berilgan<th>Muddat<th>Qaytarilgan</tr>${m.loans.map(l => `<tr><td>${esc(l.book_title)} <span class="mu">${esc(l.barcode)}</span><td>${dt(l.issued_at)}<td>${dt(l.due_date)} ${daysTag(l.days_left)}<td>${l.lost ? '<span class="tg x">yo\'qolgan</span>' : dt(l.returned_at)}`).join('') || empty(4)}</table></div>
${m.penalties.length ? `<div class="c sc"><b>Jarimalar</b>${penaltyTable(m.penalties)}</div>` : ''}${m.reservations.length ? `<div class="c"><b>Band qilganlari</b>${m.reservations.map(r => `<div>${esc(r.book_title)} — ${esc(r.status_label)}</div>`).join('')}</div>` : ''}`;
}
async function printCard(id) {
  try {
    const m = await api('members/' + id), u = await imgUrl(`members/${id}/card`);
    printHtml(`<div style="width:85mm;height:54mm;border:1px solid #17493F;border-radius:8px;padding:10px;display:flex;gap:10px;font:13px sans-serif;box-sizing:border-box"><img src="${u}" style="width:30mm;height:30mm"><div><b style="color:#17493F">${esc(S.user.org.name)}</b><br>Kutubxona kartasi<br><br><b style="font-size:16px">${esc(m.full_name)}</b><br>${esc(m.group || '')}<br><b>#${esc(m.card_number)}</b></div></div>`);
  } catch (e) { note(0, e.message); }
}
async function newLinkCode(id) { try { const r = await api(`members/${id}/link-code`, {method: 'POST'}); refresh(1, `Yangi bot kodi: ${r.link_code}`); } catch (e) { note(0, e.message); } }
async function saveMember(id) { try { await api('members/' + id, {method: 'PATCH', body: {full_name: val('me_n'), group: val('me_g'), phone: val('me_p')}}); S.p.edit = 0; refresh(1, 'Saqlandi'); } catch (e) { note(0, e.message); } }
function toggleMember(id, on) { ask(on ? 'Faollashtirasizmi?' : 'Faolsizlantirasizmi?', on ? "O'quvchi yana kitob ola oladi." : "O'quvchi kitob ola olmaydi, ma'lumotlari saqlanadi.", async () => { await api('members/' + id, {method: 'PATCH', body: {is_active: on}}); refresh(1, 'Saqlandi'); }); }

SCREENS.res = async () => {
  const rres = await api('reservations?page=' + (S.p.page || 1)), rs = list(rres);
  const books = S.p.bq ? list(await api('books?q=' + encodeURIComponent(S.p.bq))) : [];
  return `<h2>Band qilish</h2><div class="c"><b>Navbatga yozish</b><form class="g" style="margin-top:8px" onsubmit="event.preventDefault();S.p.bq=val('rs_q');S.p.card=val('rs_card');draw()"><input id="rs_card" class="in" placeholder="Karta raqami" value="${esc(S.p.card || '')}">${scanBtn('rs_card')}<input id="rs_q" class="in" placeholder="Kitob nomi" value="${esc(S.p.bq || '')}"><button class="b">Kitobni topish</button></form>${books.length ? `<div class="g" style="margin-top:8px"><select id="rs_b" class="in">${opt(books.map(b => [b.id, `${b.title} — ${b.available}/${b.total} mavjud`]))}</select><button class="b bp" onclick="addRes()">Band qilish</button></div>` : S.p.bq ? '<p class="mu">Kitob topilmadi</p>' : ''}</div>
<div class="c sc"><table><tr><th>Kitob<th>O'quvchi<th>Holat<th>Yozilgan<th></tr>${rs.map(r => `<tr><td><b>${esc(r.book_title)}</b><td>${esc(r.member_name)} <span class="mu">#${esc(r.card_number)}</span><td>${r.status === 'ready' ? `<span class="tg">Tayyor: ${esc(r.held_barcode)}, ${dt(r.hold_until)} gacha</span>` : '<span class="tg w">Navbatda</span>'}<td>${dt(r.created_at)}<td><button class="b" onclick="cancelRes(${r.id})">Bekor qilish</button>`).join('') || empty(5, "Navbat bo'sh")}</table>${pager(rres)}</div>`;
};
async function addRes() { const card = val('rs_card'); if (!card) return note(0, 'Karta raqamini kiriting'); try { const r = await api('reservations', {method: 'POST', body: {card, book: +val('rs_b')}}); S.p = {}; refresh(1, r.status === 'ready' ? `«${r.book_title}» ${r.held_barcode} nusxasi ${r.member_name} uchun ajratildi` : `«${r.book_title}» band qilindi. Kitob qaytganda xabar boradi`); } catch (e) { note(0, e.message); } }
function cancelRes(id) { ask('Band qilishni bekor qilasizmi?', 'Nusxa navbatdagi o\'quvchiga o\'tadi.', async () => { await api(`reservations/${id}/cancel`, {method: 'POST'}); refresh(1, 'Bekor qilindi'); }); }

function penaltyTable(ps, actions) {
  const L = {forgiven: '<span class="tg">Kechirilgan</span>', paid: "<span class=\"tg\">To'langan</span>", unpaid: "<span class=\"tg x\">To'lanmagan</span>", points: '<span class="tg w">Ball</span>'};
  return `<table><tr><th>O'quvchi<th>Kitob<th>Kechikish<th>Ball<th>Summa<th>Holat${actions ? '<th>' : ''}</tr>${ps.map(p => `<tr><td>${esc(p.member_name)} <span class="mu">#${esc(p.card_number)}</span><td>${esc(p.book_title)}<td>${p.days_late} kun<td>${p.points}<td>${p.amount ? fm(p.amount) + " so'm" : '—'}<td>${L[p.state]}${actions ? `<td>${actions(p)}` : ''}`).join('') || empty(7, "Jarima yo'q")}</table>`;
}
SCREENS.fin = async () => {
  const st = S.p.state || 'open';
  const pres = await api('penalties?state=' + st + '&page=' + (S.p.page || 1)), ps = list(pres);
  const lib = isLib(), adm = isAdm();
  const act = p => (p.state === 'unpaid' && lib ? `<button class="b bp" onclick="payPen(${p.id},${p.amount})">To'landi</button> ` : '') + (adm && (p.state === 'unpaid' || p.state === 'points') ? `<button class="b" onclick="forgivePen(${p.id})">Kechirish</button>` : '');
  return `<h2>Jarimalar</h2><div class="c"><select class="in" onchange="S.p.state=this.value;S.p.page=1;draw()">${opt([['open', 'Ochiq (ball va to\'lanmagan)'], ['unpaid', "To'lanmagan pul"], ['all', 'Hammasi']], st)}</select> <span class="mu">${adm ? 'Admin jarima va ballni kechiradi.' : "Kutubxonachi pul to'lovini qayd etadi."}</span></div><div class="c sc"><div class="mu">${pres.count ?? ps.length} ta</div>${penaltyTable(ps, act)}${pager(pres)}</div>`;
};
function payPen(id, amt) { ask("To'lovni qayd etasizmi?", `${fm(amt)} so'm naqd qabul qilindi deb belgilanadi.`, async () => { await api(`penalties/${id}/pay`, {method: 'POST'}); refresh(1, "To'lov qayd etildi"); }); }
function forgivePen(id) {
  $('#modal').innerHTML = `<div class="ov"><div class="md"><b>Jarimani kechirish</b><label class="mu" style="margin-top:10px">Sabab<input id="fg_r" class="in" placeholder="Masalan: kasal edi"></label><div class="g" style="justify-content:flex-end;margin-top:12px"><button class="b" onclick="$('#modal').innerHTML=''">Bekor qilish</button><button class="b bp" onclick="doForgive(${id})">Kechirish</button></div></div></div>`;
}
async function doForgive(id) { const reason = val('fg_r'); $('#modal').innerHTML = ''; try { await api(`penalties/${id}/forgive`, {method: 'POST', body: {reason}}); refresh(1, 'Jarima kechirildi'); } catch (e) { note(0, e.message); } }

SCREENS.rev = async () => {
  if (!S.user.org.features.reviews) return `<h2>Sharhlar</h2><div class="c">Sharh va baholash Standart va Premium tariflarda bor.</div>`;
  const st = S.p.status ?? 'pending';
  const vres = await api('reviews?page=' + (S.p.page || 1) + (st ? '&status=' + st : '')), rs = list(vres);
  return `<h2>Sharhlar</h2><div class="c"><select class="in" onchange="S.p.status=this.value;S.p.page=1;draw()">${opt([['pending', 'Tasdiq kutayotganlar'], ['approved', "Ko'rinadiganlar"], ['hidden', 'Yashirilganlar'], ['', 'Hammasi']], st)}</select> <span class="mu">Sharh faqat ruxsat berilgandan keyin Mini App'da ko'rinadi.</span></div>
<div class="c sc"><table><tr><th>Kitob<th>Baho<th>Sharh<th></tr>${rs.map(r => `<tr><td><b>${esc(r.book_title)}</b><br><span class="mu">${esc(r.author)} · ${dt(r.created_at)}</span><td>${r.average.toFixed(1)} ★<br><span class="mu">${r.scores.join(' · ')}</span><td>${esc(r.text) || '<span class="mu">(izohsiz)</span>'}<td><div class="g">${r.status !== 'approved' ? `<button class="b bp" onclick="modRev(${r.id},'approved')">Ko'rsatish</button>` : ''}${r.status !== 'hidden' ? `<button class="b" onclick="modRev(${r.id},'hidden')">Yashirish</button>` : ''}</div>`).join('') || empty(4)}</table>${pager(vres)}</div>`;
};
async function modRev(id, status) { try { await api(`reviews/${id}/moderate`, {method: 'POST', body: {status}}); refresh(1, status === 'approved' ? "Sharh ko'rinadi" : 'Sharh yashirildi'); } catch (e) { note(0, e.message); } }

SCREENS.wo = async () => {
  const st = S.p.status ?? 'pending';
  const wres = await api('writeoffs?page=' + (S.p.page || 1) + (st ? '&status=' + st : '')), ws = list(wres);
  const lib = isLib(), adm = isAdm();
  return `<h2>Hisobdan chiqarish</h2>${lib ? `<div class="c"><b>So'rov yuborish</b> <span class="mu">(admin tasdiqlaydi)</span><div class="fg" style="margin-top:8px"><label class="mu">Shtrix-kod<span class="g" style="flex-wrap:nowrap"><input id="w_bc" class="in" style="flex:1">${scanBtn('w_bc')}</span></label><label class="mu">Sabab<select id="w_r" class="in">${opt([['lost', "Yo'qolgan"], ['damaged', 'Shikastlangan'], ['worn', 'Eskirgan'], ['other', 'Boshqa']])}</select></label><label class="mu">Izoh<input id="w_n" class="in"></label><button class="b bp" onclick="reqWo()">Yuborish</button></div></div>` : ''}
<div class="c"><select class="in" onchange="S.p.status=this.value;S.p.page=1;draw()">${opt([['pending', 'Kutilmoqda'], ['approved', 'Tasdiqlangan'], ['rejected', 'Rad etilgan'], ['', 'Hammasi']], st)}</select></div>
<div class="c sc"><table><tr><th>Nusxa<th>Sabab<th>Kim so'radi<th>Holat<th></tr>${ws.map(w => `<tr><td><b>${esc(w.barcode)}</b><br>${esc(w.book_title)}${w.copy_loaned ? '<br><span class="tg w">hozir berilgan</span>' : ''}<td>${esc(w.reason_label)}${w.note ? `<br><span class="mu">${esc(w.note)}</span>` : ''}<td>${esc(w.requested_by_name)}<br><span class="mu">${dt(w.created_at)}</span><td>${esc(w.status_label)}<td>${adm && w.status === 'pending' ? `<div class="g"><button class="b bp" onclick="decideWo(${w.id},1,${w.copy_loaned})">Tasdiqlash</button><button class="b" onclick="decideWo(${w.id},0)">Rad etish</button></div>` : ''}`).join('') || empty(5)}</table>${pager(wres)}</div>`;
};
async function reqWo() { const barcode = val('w_bc'); if (!barcode) return note(0, 'Shtrix-kodni kiriting'); try { await api('writeoffs', {method: 'POST', body: {barcode, reason: val('w_r'), note: val('w_n')}}); refresh(1, "So'rov adminga yuborildi"); } catch (e) { note(0, e.message); } }
function decideWo(id, ok, loaned) { ask(ok ? 'Hisobdan chiqarasizmi?' : 'Rad etasizmi?', ok ? 'Nusxa katalogdan chiqariladi va berib bo\'lmaydi.' + (loaned ? " Nusxa hozir o'quvchida: berish «yo'qolgan» deb yopiladi." : '') : "So'rov rad etiladi.", async () => { await api(`writeoffs/${id}/${ok ? 'approve' : 'reject'}`, {method: 'POST'}); refresh(1, ok ? 'Hisobdan chiqarildi' : 'Rad etildi'); }); }

/* ================= ADMIN ================= */
SCREENS.dash = async () => {
  const d = await api('dashboard');
  const o = S.user.org;
  const left = Math.round((new Date(o.expires_at) - new Date()) / 864e5);
  return `<h2>Bosh sahifa</h2><div class="st">${stat(d.issued_today, 'Bugun berildi')}${stat(d.returned_today, 'Bugun qaytdi')}${stat(d.open, "Hozir qo'lda")}${stat(d.overdue, 'Qarzdor (muddati o\'tgan)', 1)}${stat(d.due_today, 'Bugun qaytishi kerak')}${stat(d.members, "O'quvchilar")}${stat(d.copies, 'Nusxalar')}${stat(fm(d.unpaid_money), "To'lanmagan jarima (so'm)")}</div>
<div class="c bx"><b>Kutayotgan ishlar</b><div class="g" style="margin-top:8px;gap:16px"><span>Hisobdan chiqarish so'rovlari: <b>${d.pending_writeoffs}</b> ${d.pending_writeoffs ? `<button class="lk" onclick="go('wo')">ko'rish</button>` : ''}</span><span>Tasdiq kutayotgan sharhlar: <b>${d.pending_reviews}</b></span><span>Band qilishlar: <b>${d.reservations}</b></span></div></div>
<div class="c bx" style="--cl:#D9922B"><b>Obuna</b><p>Tarif: <b>${esc(o.plan_label)}</b> · amal qilish muddati: <b>${dt(o.expires_at)}</b> ${left <= 30 ? `<span class="tg x">${left} kun qoldi</span>` : ''}</p></div>`;
};
const REP = [['debtors', 'Qarzdorlar'], ['popular', 'Ommabop kitoblar'], ['rating', "O'quvchilar reytingi"], ['monthly', 'Oylik statistika'], ['penalties', 'Jarimalar']];
SCREENS.rep = async () => {
  const k = S.p.rep || 'debtors';
  const qs = new URLSearchParams(); if (S.p.from) qs.set('from', S.p.from); if (S.p.to) qs.set('to', S.p.to);
  const r = await api(`reports/${k}?${qs}`);
  const ex = S.user.org.features.export;
  const per = !['debtors', 'monthly'].includes(k);
  return `<h2>Hisobotlar</h2><div class="c"><div class="g">${REP.map(([v, t]) => `<button class="b ${k === v ? 'on' : ''}" onclick="S.p.rep='${v}';draw()">${t}</button>`).join('')}</div>${per ? `<div class="g" style="margin-top:10px"><label class="mu">Dan<input id="rp_f" type="date" class="in" value="${esc(S.p.from || '')}"></label><label class="mu">Gacha<input id="rp_t" type="date" class="in" value="${esc(S.p.to || '')}"></label><button class="b" style="align-self:end" onclick="S.p.from=val('rp_f');S.p.to=val('rp_t');draw()">Ko'rsatish</button></div>` : ''}</div>
<div class="c"><div class="g" style="justify-content:space-between"><b>${esc(r.title)}</b><div class="g"><button class="b" ${ex ? '' : 'disabled title="Standart va Premium tariflarda"'} onclick="download('reports/${k}?format=xlsx&${qs}','${k}.xlsx')">Excel</button><button class="b" ${ex ? '' : 'disabled title="Standart va Premium tariflarda"'} onclick="download('reports/${k}?format=pdf&${qs}','${k}.pdf')">PDF</button></div></div>${ex ? '' : '<p class="mu">PDF va Excel\'ga yuklash Standart va Premium tariflarda.</p>'}${k === 'monthly' ? monthlyChart(r) : ''}<div class="sc"><table><tr>${r.columns.map(c => `<th>${esc(c)}`).join('')}</tr>${r.rows.map(row => `<tr>${row.map(v => `<td>${esc(v)}`).join('')}`).join('') || empty(r.columns.length, "Ma'lumot yo'q")}</table></div></div>
<div class="c"><b>Ma'lumotlarni yuklab olish</b><p class="mu">Katalog, o'quvchilar va qo'ldagi kitoblar bitta Excel faylda. Barcha tariflarda ishlaydi.</p><button class="b" onclick="download('reports/data-export','smartlibrary-${esc(S.user.org.code)}.xlsx')">Excel'ga yuklash</button></div>`;
};
function monthlyChart(r) { const m = Math.max(1, ...r.rows.map(x => x[1])); return `<div class="g" style="align-items:flex-end;height:130px;margin:12px 0;flex-wrap:nowrap">${r.rows.map(x => `<div style="flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;font-size:11px" title="${esc(x[0])}: ${x[1]}"><div style="width:80%;height:${x[1] / m * 100}%;background:var(--g);border-radius:4px 4px 0 0"></div>${esc(String(x[0]).slice(0, 3))}</div>`).join('')}</div>`; }

SCREENS.staff = async () => {
  const st = await api('staff');
  return `<h2>Xodimlar</h2><div class="c"><b>Yangi xodim</b><div class="fg" style="margin-top:8px"><label class="mu">Ism familiya<input id="s_n" class="in"></label><label class="mu">Login<input id="s_l" class="in" placeholder="masalan: malika.k"></label><label class="mu">Telefon<input id="s_p" class="in"></label><div class="g"><label><input type="checkbox" id="s_lib" checked> Kutubxonachi</label><label><input type="checkbox" id="s_adm"> Admin</label></div><button class="b bp" onclick="addStaff()">Qo'shish</button></div><p class="mu">Kichik muassasada bitta akkauntga ikkala rolni berish mumkin. Kutubxonachilar soni cheklanmagan.</p></div>
<div class="c sc"><table><tr><th>Xodim<th>Rollar<th>Oxirgi kirish<th></tr>${st.map(u => `<tr><td><b>${esc(u.full_name)}</b><br><span class="mu">${esc(u.username)}</span>${u.is_active ? '' : ' <span class="tg x">o\'chirilgan</span>'}<td><label><input type="checkbox" ${u.is_librarian ? 'checked' : ''} onchange="setStaff(${u.id},{is_librarian:this.checked})"> Kutubxonachi</label><br><label><input type="checkbox" ${u.is_org_admin ? 'checked' : ''} onchange="setStaff(${u.id},{is_org_admin:this.checked})"> Admin</label><td>${dtt(u.last_login)}<td><div class="g"><button class="b" onclick="resetStaff(${u.id})">Parolni tiklash</button>${u.id !== S.user.id ? `<button class="b ${u.is_active ? 'dg' : ''}" onclick="toggleStaff(${u.id},${!u.is_active})">${u.is_active ? "O'chirish" : 'Faollashtirish'}</button>` : ''}</div>`).join('')}</table></div>`;
};
async function addStaff() {
  const body = {full_name: val('s_n'), username: val('s_l').toLowerCase(), phone: val('s_p'), is_librarian: $('#s_lib').checked, is_org_admin: $('#s_adm').checked};
  if (!body.full_name || !body.username) return note(0, 'Ism va loginni kiriting');
  try { const r = await api('staff', {method: 'POST', body}); await refresh(1, `${r.full_name} qo'shildi`); tempPw(r.username, r.temp_password, "Xodim qo'shildi"); }
  catch (e) { note(0, e.message); }
}
async function setStaff(id, body) { try { await api('staff/' + id, {method: 'PATCH', body}); refresh(1, 'Rollar saqlandi'); } catch (e) { refresh(0, e.message); } }
function toggleStaff(id, on) { ask(on ? 'Faollashtirasizmi?' : "Xodimni o'chirasizmi?", on ? 'Xodim yana tizimga kira oladi.' : "Xodim tizimga kira olmaydi. Uning amallari jurnalda qoladi.", async () => { await api('staff/' + id, {method: 'PATCH', body: {is_active: on}}); refresh(1, 'Saqlandi'); }); }
function resetStaff(id) { ask('Parolni tiklaysizmi?', 'Yangi vaqtinchalik parol yaratiladi, eski parol ishlamaydi.', async () => { const r = await api(`staff/${id}/reset-password`, {method: 'POST'}); tempPw(r.username, r.temp_password, 'Parol tiklandi'); }); }

SCREENS.set = async () => {
  const s = await api('settings');
  const n = (k, l, extra = '') => `<label class="mu">${l}<input id="st_${k}" class="in" type="number" min="0" value="${s[k]}" ${extra}></label>`;
  return `<h2>Sozlamalar</h2><div class="c"><b>Berish</b><div class="fg" style="margin-top:8px">${n('loan_days', 'Berish muddati (kun)')}${n('max_loans', 'Bir o\'quvchiga limit (kitob)')}${n('hold_days', 'Band qilingan kitob kutadi (kun)')}${n('reminder_days_before', 'Eslatma: muddatdan necha kun oldin')}</div></div>
<div class="c"><b>Jarima</b><div class="fg" style="margin-top:8px"><label class="mu">Jarima turi<select id="st_fine_type" class="in">${opt([['none', "Yo'q"], ['points', 'Ball'], ['money', 'Pul'], ['both', 'Ball va pul']], s.fine_type)}</select></label>${n('fine_per_day', "Pul jarimasi (so'm/kun)")}</div>
<p class="mu">Ball qoidasi: 1–<b>X</b> kun kechiksa <b>A</b> ball, X+1–<b>Y</b> kun <b>B</b> ball, undan ko'p <b>C</b> ball.</p><div class="fg">${n('points_tier1_days', 'X (kun)')}${n('points1', 'A (ball)')}${n('points_tier2_days', 'Y (kun)')}${n('points2', 'B (ball)')}${n('points3', 'C (ball)')}</div></div>
<button class="b bp" onclick="saveSettings()">Saqlash</button>`;
};
function saveSettings() {
  const body = {fine_type: val('st_fine_type')};
  for (const k of ['loan_days', 'max_loans', 'hold_days', 'reminder_days_before', 'fine_per_day', 'points_tier1_days', 'points_tier2_days', 'points1', 'points2', 'points3']) body[k] = +val('st_' + k);
  ask("Sozlamalarni saqlaysizmi?", "Yangi qoidalar keyingi berish va qaytarishlardan boshlab ishlaydi.", async () => { await api('settings', {method: 'PUT', body}); refresh(1, 'Sozlamalar saqlandi'); });
}

SCREENS.log = async () => {
  const q = S.p.q || '';
  const L = await api('audit?q=' + encodeURIComponent(q));
  return `<h2>Harakatlar jurnali</h2><div class="c"><form class="g" onsubmit="event.preventDefault();S.p.q=val('lg_q');draw()"><input id="lg_q" class="in" style="flex:1" placeholder="Amal yoki xodim" value="${esc(q)}"><button class="b">Qidirish</button></form><p class="mu">Oxirgi 300 ta yozuv.</p></div><div class="c sc"><table><tr><th>Vaqt<th>Kim<th>Amal</tr>${L.map(e => `<tr><td>${dtt(e.at)}<td>${esc(e.actor)}<td>${esc(e.summary)}`).join('') || empty(3)}</table></div>`;
};

SCREENS.tic = async () => {
  const sa = S.role === 'super';
  const T = await api('tickets');
  const open = S.p.ticket ? T.find(t => t.id === S.p.ticket) : null;
  if (open) return `<button class="b" onclick="S.p={};draw()">← Ro'yxatga qaytish</button><h2 style="margin-top:12px">${esc(open.subject)} <span class="tg">${esc(open.status_label)}</span></h2>${sa ? `<p class="mu">${esc(open.org_name)}</p>` : ''}${open.messages.map(m => `<div class="c bx" style="--cl:${m.from_platform ? '#3F7CC4' : 'var(--g)'}"><b>${esc(m.author_name)}</b> <span class="mu">${dtt(m.created_at)}</span><div style="white-space:pre-wrap">${esc(m.text)}</div></div>`).join('')}${open.status !== 'closed' ? `<div class="c"><textarea id="tk_r" class="in" rows="3" placeholder="Javob"></textarea><div class="g" style="margin-top:8px"><button class="b bp" onclick="replyTicket(${open.id})">Yuborish</button>${sa ? `<button class="b" onclick="closeTicket(${open.id})">Yopish</button>` : ''}</div></div>` : ''}`;
  return `<h2>Murojaatlar</h2>${sa ? '' : `<div class="c"><b>Platformaga murojaat</b><div class="fg" style="margin-top:8px;grid-template-columns:1fr"><input id="tk_s" class="in" placeholder="Mavzu"><textarea id="tk_t" class="in" rows="3" placeholder="Xabar"></textarea><button class="b bp" onclick="newTicket()">Yuborish</button></div></div>`}<div class="c sc"><table><tr><th>Mavzu${sa ? '<th>Muassasa' : ''}<th>Holat<th>Yangilangan</tr>${T.map(t => `<tr><td><button class="lk" onclick="S.p.ticket=${t.id};draw()">${esc(t.subject)}</button>${sa ? `<td>${esc(t.org_name)}` : ''}<td><span class="tg ${t.status === 'open' ? 'w' : ''}">${esc(t.status_label)}</span><td>${dtt(t.updated_at)}`).join('') || empty(4)}</table></div>`;
};
async function newTicket() { const subject = val('tk_s'), text = val('tk_t'); if (!subject || !text) return note(0, 'Mavzu va xabarni yozing'); try { const t = await api('tickets', {method: 'POST', body: {subject, text}}); S.p = {ticket: t.id}; refresh(1, 'Murojaat yuborildi'); } catch (e) { note(0, e.message); } }
async function replyTicket(id) { const text = val('tk_r'); if (!text) return; try { await api(`tickets/${id}/reply`, {method: 'POST', body: {text}}); refresh(1, 'Yuborildi'); } catch (e) { note(0, e.message); } }
function closeTicket(id) { ask('Murojaatni yopasizmi?', 'Yopilgandan keyin javob yozib bo\'lmaydi.', async () => { await api(`tickets/${id}/close`, {method: 'POST'}); refresh(1, 'Yopildi'); }); }

/* ================= SUPER-ADMIN ================= */
const TYPES = [['school', 'Maktab'], ['lyceum', 'Litsey'], ['college', 'Kollej'], ['university', 'OTM'], ['private_school', 'Xususiy maktab'], ['other', 'Boshqa']];
const PLANS = [['basic', "Boshlang'ich"], ['standard', 'Standart'], ['premium', 'Premium']];
const STATUSES = [['active', 'Faol'], ['trial', 'Sinov'], ['suspended', "To'xtatilgan"]];
const REG = ['Toshkent sh.', 'Toshkent v.', 'Samarqand', 'Buxoro', 'Andijon', 'Farg‘ona', 'Namangan', 'Qashqadaryo', 'Surxondaryo', 'Xorazm', 'Navoiy', 'Jizzax', 'Sirdaryo', 'Qoraqalpog‘iston'];
const DIST = {};
['Bektemir,Chilonzor,Yashnobod,Yakkasaroy,Mirobod,Mirzo Ulug‘bek,Olmazor,Sergeli,Shayxontohur,Uchtepa,Yunusobod,Yangihayot', 'Zangiota,Qibray,Chirchiq,Angren,Bo‘stonliq,Oqqo‘rg‘on,Piskent,Yangiyo‘l,Olmaliq,Ohangaron', 'Samarqand sh.,Urgut,Kattaqo‘rg‘on,Pastdarg‘om,Bulung‘ur,Jomboy,Ishtixon', 'Buxoro sh.,Kogon,G‘ijduvon,Vobkent,Qorako‘l,Romitan,Shofirkon', 'Andijon sh.,Asaka,Xonobod,Shahrixon,Marhamat,Paxtaobod,Qo‘rg‘ontepa', 'Farg‘ona sh.,Marg‘ilon,Qo‘qon,Quva,Rishton,Beshariq,Oltiariq', 'Namangan sh.,Chust,Pop,Uychi,Kosonsoy,To‘raqo‘rg‘on,Chortoq', 'Qarshi,Shahrisabz,Kitob,G‘uzor,Koson,Muborak,Yakkabog‘', 'Termiz,Denov,Sherobod,Boysun,Jarqo‘rg‘on,Qumqo‘rg‘on,Sariosiyo', 'Urganch,Xiva,Xonqa,Shovot,Hazorasp,Bog‘ot,Yangiariq', 'Navoiy sh.,Zarafshon,Karmana,Uchquduq,Nurota,Konimex,Xatirchi', 'Jizzax sh.,Zomin,Forish,G‘allaorol,Do‘stlik,Paxtakor,Arnasoy', 'Guliston,Yangiyer,Sirdaryo,Boyovut,Sardoba,Xovos,Mirzaobod', 'Nukus,Qo‘ng‘irot,Beruniy,To‘rtko‘l,Xo‘jayli,Chimboy,Mo‘ynoq'].forEach((s, i) => DIST[REG[i]] = s.split(','));
const pair = a => a.map(x => [x, x]);
const statusTag = o => o.status === 'active' ? '<span class="tg">Faol</span>' : o.status === 'trial' ? '<span class="tg w">Sinov</span>' : '<span class="tg x">To\'xtatilgan</span>';
const sugCode = n => { const d = (n.match(/\d+/) || [''])[0], l = n.replace(/\d+/g, ' ').split(/[^A-Za-z]+/).filter(Boolean).map(x => x[0]).join('').toUpperCase(); return (d + l).slice(0, 6); };

SCREENS.org = async () => {
  if (S.p.org) return orgCard(S.p.org);
  const f = S.p.f || {};
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
  const O = await api('platform/orgs?' + qs);
  const A = O.filter(o => o.status === 'active').length, T = O.filter(o => o.status === 'trial').length, E = O.filter(o => o.status !== 'suspended' && o.days_left <= 30).length;
  const fl = (l, k, items) => `<label class="mu">${l}<select class="in" onchange="S.p.f={...(S.p.f||{}),${k}:this.value};draw()"><option value="">Hammasi</option>${opt(items, f[k])}</select></label>`;
  return `<h2>Muassasalar</h2><div class="st">${stat(A, 'Faol')}${stat(T, 'Sinovda')}${stat(E, 'Muddati tugayapti (30 kun)', 1)}</div>
<div class="c"><button class="b bp" onclick="S.p.add=!S.p.add;draw()">${S.p.add ? 'Yopish' : 'Yangi muassasa'}</button>${S.p.add ? orgForm() : ''}</div>
<div class="c"><div class="g" style="align-items:flex-end">${fl('Turi', 'type', TYPES)}${fl('Viloyat', 'region', pair(REG))}${fl('Tarif', 'plan', PLANS)}${fl('Holat', 'status', STATUSES)}<button class="b" onclick="S.p.f={};draw()">Tozalash</button></div><p class="mu">${O.length} ta muassasa. Super-admin faqat o'quvchi va nusxa sonini ko'radi, ism va telefonlarni emas.</p></div>
<div class="c sc"><table><tr><th>Muassasa<th>Kod<th>Turi<th>Hudud<th>Tarif<th>Muddat<th>O'quvchi<th>Nusxa<th>Holat</tr>${O.map(o => `<tr><td><button class="lk" onclick="S.p.org=${o.id};draw()">${esc(o.name)}</button><td>${esc(o.code)}<td>${esc(o.type_label)}<td>${esc(o.region)}, ${esc(o.district)}<td>${esc(o.plan_label)}<td>${dt(o.expires_at)}${o.status !== 'suspended' && o.days_left <= 30 ? `<br><span class="tg x">${o.days_left < 0 ? "muddati o'tgan" : o.days_left + ' kun qoldi'}</span>` : ''}<td>${fm(o.members)}<td>${fm(o.copies)}<td>${statusTag(o)}`).join('') || empty(9, 'Hech narsa topilmadi')}</table></div>`;
};
function orgForm() {
  return `<div class="fg" style="margin-top:14px"><b style="grid-column:1/-1">Muassasa</b><label class="mu">Nomi<input id="o_n" class="in" placeholder="masalan, 21-maktab" oninput="$('#o_c').value=sugCode(this.value)"></label><label class="mu">Qisqa kod<input id="o_c" class="in"></label><label class="mu">Turi<select id="o_t" class="in" onchange="orgTypeChanged(this.value)">${opt(TYPES)}</select></label><label class="mu">Viloyat<select id="o_r" class="in" onchange="$('#o_d').innerHTML=opt(pair(DIST[this.value]))">${opt(pair(REG))}</select></label><label class="mu">Tuman<select id="o_d" class="in">${opt(pair(DIST[REG[0]]))}</select></label><label class="mu">Telefon<input id="o_ph" class="in"></label><label class="mu">Tarif<select id="o_p" class="in"><option value="standard">Standart</option></select></label><label class="mu">Amal qilish muddati<input id="o_e" class="in" type="date"></label><b style="grid-column:1/-1">Birinchi admin</b><label class="mu">Ism familiya<input id="o_an" class="in"></label><label class="mu">Login<input id="o_al" class="in"></label><p class="mu" style="grid-column:1/-1">Davlat maktabi uchun tarif faqat Standart. Yangi muassasa «sinov» holatida ochiladi. Parolni tizim yaratadi.</p><button class="b bp" onclick="addOrg()">Muassasani qo'shish</button></div>`;
}
function orgTypeChanged(t) { $('#o_p').innerHTML = t === 'school' ? opt([['standard', 'Standart']]) : opt(PLANS, 'standard'); }
async function addOrg() {
  const body = {name: val('o_n'), code: val('o_c').toUpperCase(), type: val('o_t'), region: val('o_r'), district: val('o_d'), phone: val('o_ph'), plan: val('o_p'), expires_at: val('o_e'), admin_full_name: val('o_an'), admin_username: val('o_al').toLowerCase()};
  if (!body.name || !body.code || !body.expires_at || !body.admin_full_name || !body.admin_username) return note(0, "Nomi, kod, muddat va admin ma'lumotlarini to'ldiring");
  try { const r = await api('platform/orgs', {method: 'POST', body}); S.p = {org: r.id}; await refresh(1, `«${r.name}» qo'shildi (sinov)`); tempPw(r.admin.username, r.admin.temp_password, 'Birinchi admin yaratildi'); }
  catch (e) { note(0, e.message); }
}
async function orgCard(id) {
  const o = await api('platform/orgs/' + id), s = o.stats;
  const det = (l, v) => `<span><span class="mu">${l}</span><br><b>${esc(v === null || v === undefined || v === "" ? "—" : v)}</b></span>`;
  const blk = (t, cl, b) => `<div class="c bx" style="--cl:${cl}"><b>${t}</b><div class="g" style="gap:22px;margin-top:10px">${b}</div></div>`;
  return `<button class="b" onclick="S.p={};draw()">← Ro'yxatga qaytish</button><h2 style="margin-top:12px">${esc(o.name)} ${statusTag(o)}</h2>
${blk('Asosiy', '#2E7D6B', det('Kod', o.code) + det('Turi', o.type_label) + det('Viloyat', o.region) + det('Tuman', o.district) + det('Telefon', o.phone))}
${blk('Obuna', '#D9922B', det('Tarif', o.plan_label) + det('Tugash sanasi', dt(o.expires_at)) + det('Qolgan', o.days_left < 0 ? `muddati o'tgan (${-o.days_left} kun)` : o.days_left + ' kun'))}
<div class="c bx" style="--cl:#3F7CC4"><b>Umumiy statistika</b> <span class="mu">(faqat sonlar)</span><div class="st" style="margin:10px 0 0">${stat(fm(s.members), "O'quvchilar")}${stat(s.librarians, 'Kutubxonachilar')}${stat(fm(s.titles), 'Kitob nomlari')}${stat(fm(s.copies), 'Nusxalar')}${stat(fm(s.loans_this_month), 'Shu oy berilgan')}${stat(s.overdue, 'Qarzdorlar')}</div><p class="mu">Oxirgi kirish: ${dtt(o.last_activity_at)}</p></div>
<div class="c bx" style="--cl:#C2547A"><b>Muassasa admini</b>${o.admins.map(a => `<div class="g" style="justify-content:space-between;padding:8px 0"><span><b>${esc(a.full_name)}</b> <span class="mu">${esc(a.username)}</span></span><button class="b" onclick="resetAdmin(${o.id},${a.id})">Parolni tiklash</button></div>`).join('') || '<div class="m er" style="margin-top:10px">Admin yo\'q</div>'}<div class="g" style="margin-top:10px"><input id="oa_n" class="in" placeholder="Admin ismi"><input id="oa_l" class="in" placeholder="Login"><button class="b bp" onclick="addAdmin(${o.id})">Admin qo'shish</button></div></div>
<div class="c bx" style="--cl:#17806F"><b>Amallar</b><div class="g" style="margin-top:10px"><select id="ox" class="in">${opt([[30, '+1 oy'], [90, '+3 oy'], [180, '+6 oy'], [365, '+1 yil']])}</select><button class="b" onclick="extendOrg(${o.id})">Muddatni uzaytirish</button><select id="opl" class="in">${opt(o.type === 'school' ? [['standard', 'Standart']] : PLANS, o.plan)}</select><button class="b" onclick="planOrg(${o.id},'${o.plan}')">Tarifni o'zgartirish</button>${o.status === 'suspended' ? `<button class="b bp" onclick="statusOrg(${o.id},'active')">Faollashtirish</button>` : `${o.status === 'trial' ? `<button class="b bp" onclick="statusOrg(${o.id},'active')">Faollashtirish</button>` : ''}<button class="b dg" onclick="statusOrg(${o.id},'suspended')">To'xtatish</button>`}<button class="b" onclick="S.p.edit=!S.p.edit;draw()">Tahrirlash</button></div>${S.p.edit ? `<div class="fg" style="margin-top:12px"><label class="mu">Nomi<input id="e_n" class="in" value="${esc(o.name)}"></label><label class="mu">Telefon<input id="e_ph" class="in" value="${esc(o.phone)}"></label><label class="mu">Turi<select id="e_t" class="in">${opt(TYPES, o.type)}</select></label><label class="mu">Viloyat<select id="e_r" class="in" onchange="$('#e_d').innerHTML=opt(pair(DIST[this.value]))">${opt(pair(REG), o.region)}</select></label><label class="mu">Tuman<select id="e_d" class="in">${opt(pair(DIST[o.region] || [o.district]), o.district)}</select></label><button class="b bp" onclick="saveOrg(${o.id})">Saqlash</button></div>` : ''}</div>
<div class="c bx" style="--cl:#7C8A84"><b>Tarix</b>${o.history.map(h => `<div class="g" style="justify-content:space-between;padding:6px 0"><span>${esc(h.summary)}</span><span class="mu">${dtt(h.at)} · ${esc(h.actor)}</span></div>`).join('')}</div>`;
}
function extendOrg(id) { const d = +val('ox'), l = $('#ox').selectedOptions[0].textContent; ask('Muddatni uzaytirasizmi?', `Muddat ${l} ga uzaytiriladi.`, async () => { const r = await api(`platform/orgs/${id}/extend`, {method: 'POST', body: {days: d}}); refresh(1, `Muddat ${dt(r.expires_at)} gacha uzaytirildi`); }); }
function planOrg(id, cur) { const p = val('opl'); if (p === cur) return note(0, "Tarif o'zgarmadi"); ask("Tarifni o'zgartirasizmi?", `${PLANS.find(x => x[0] === cur)[1]} → ${PLANS.find(x => x[0] === p)[1]}`, async () => { await api(`platform/orgs/${id}/change-plan`, {method: 'POST', body: {plan: p}}); refresh(1, "Tarif o'zgartirildi"); }); }
function statusOrg(id, s) { const on = s === 'active'; ask(on ? 'Faollashtirasizmi?' : "To'xtatasizmi?", on ? 'Muassasa xodimlari yana ishlay boshlaydi.' : "Muassasa xodimlari tizimga kira olmaydi, bot ham ishlamaydi. Ma'lumotlar o'chmaydi.", async () => { await api(`platform/orgs/${id}/set-status`, {method: 'POST', body: {status: s}}); refresh(1, on ? 'Faollashtirildi' : "To'xtatildi"); }, !on); }
function saveOrg(id) { const body = {name: val('e_n'), phone: val('e_ph'), type: val('e_t'), region: val('e_r'), district: val('e_d')}; ask("O'zgarishlarni saqlaysizmi?", `«${body.name}» ma'lumotlari yangilanadi.`, async () => { await api('platform/orgs/' + id, {method: 'PATCH', body}); S.p.edit = 0; refresh(1, "Ma'lumotlar saqlandi"); }); }
function addAdmin(id) { const full_name = val('oa_n'), username = val('oa_l').toLowerCase(); if (!full_name || !username) return note(0, 'Admin ismi va loginini kiriting'); ask("Admin qo'shasizmi?", `${full_name} (${username}) admin bo'ladi. Vaqtinchalik parol yaratiladi.`, async () => { const r = await api(`platform/orgs/${id}/admins`, {method: 'POST', body: {full_name, username}}); await refresh(1, "Admin qo'shildi"); tempPw(r.username, r.temp_password, "Admin qo'shildi"); }); }
function resetAdmin(org, uid) { ask('Parolni tiklaysizmi?', 'Yangi vaqtinchalik parol yaratiladi. Eski parol ishlamaydi.', async () => { const r = await api(`platform/orgs/${org}/admins/${uid}/reset-password`, {method: 'POST'}); tempPw(r.username, r.temp_password, 'Parol tiklandi'); }); }

SCREENS.plan = async () => {
  const P = await api('platform/plans');
  const FT = {basic: ['Katalog, berish, qaytarish, qidiruv, jarima', "Excel import, skaner", 'Telegram bot', 'Asosiy hisobotlar', "Ma'lumotlarni Excel'ga yuklash"], standard: ['Basic imkoniyatlari', "To'liq hisobotlar, PDF va Excel", 'Sharh va baholash, Mini App', 'Kunlik zaxira nusxa (30 kun)'], premium: ['Standart imkoniyatlari', 'Bir nechta filial (rejada)', 'Ustuvor yordam']};
  return `<h2>Tariflar</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px">${P.map((p, k) => `<div class="c bx" style="--cl:${['#D9922B', '#2E7D6B', '#3F7CC4'][k]};margin:0"><b>${esc(p.plan_label)}</b><div style="margin:10px 0"><span style="font-size:24px;font-weight:800">${p.org_count}</span> <span class="mu">muassasa</span></div><ul style="padding-left:18px">${FT[p.plan].map(x => `<li>${esc(x)}</li>`).join('')}</ul><div class="fg"><label class="mu">O'quvchi limiti<input id="pl_m_${p.plan}" class="in" type="number" value="${p.max_members ?? ''}"></label><label class="mu">Nusxa limiti<input id="pl_c_${p.plan}" class="in" type="number" value="${p.max_copies ?? ''}"></label><label class="mu">Narx (so'm/yil)<input id="pl_p_${p.plan}" class="in" type="number" value="${p.price ?? ''}"></label><button class="b" onclick="savePlan('${p.plan}')">Saqlash</button></div><p class="mu">Bo'sh qoldirilsa, limit yo'q.</p></div>`).join('')}</div>`;
};
function savePlan(p) { const g = k => val(`pl_${k}_${p}`) === '' ? null : +val(`pl_${k}_${p}`); ask('Limitlarni saqlaysizmi?', 'Yangi limitlar darhol ishlaydi.', async () => { await api('platform/plans/' + p, {method: 'PATCH', body: {max_members: g('m'), max_copies: g('c'), price: g('p')}}); refresh(1, 'Saqlandi'); }); }

SCREENS.pay = async () => {
  const [P, O] = await Promise.all([api('platform/payments?page=' + (S.p.page || 1)), api('platform/orgs')]);
  const rows = list(P);
  return `<h2>To'lovlar</h2><div class="c"><b>To'lovni qayd etish</b><div class="fg" style="margin-top:8px"><label class="mu">Muassasa<select id="py_o" class="in">${opt(O.map(o => [o.id, o.name]))}</select></label><label class="mu">Summa (so'm)<input id="py_a" class="in" type="number"></label><label class="mu">Davr / izoh<input id="py_n" class="in" placeholder="2026-2027 o'quv yili"></label><label class="mu">Sana<input id="py_d" class="in" type="date" value="${new Date().toISOString().slice(0, 10)}"></label><button class="b bp" onclick="addPay()">Saqlash</button></div></div>
<div class="c sc"><table><tr><th>Sana<th>Muassasa<th>Summa<th>Izoh</tr>${rows.map(p => `<tr><td>${dt(p.paid_at)}<td>${esc(p.org_name)}<td>${fm(p.amount)} so'm<td>${esc(p.period_note)}`).join('') || empty(4)}</table>${pager(P)}</div>`;
};
function addPay() { const body = {org: +val('py_o'), amount: +val('py_a'), period_note: val('py_n'), paid_at: val('py_d')}; if (!body.amount) return note(0, 'Summani kiriting'); ask("To'lovni saqlaysizmi?", `${fm(body.amount)} so'm qayd etiladi.`, async () => { await api('platform/payments', {method: 'POST', body}); refresh(1, "To'lov qayd etildi"); }); }

SCREENS.stat = async () => {
  const s = await api('platform/stats');
  const lbl = (arr, k, L) => arr.map(x => [(L.find(y => y[0] === x[k]) || [0, x[k]])[1], x.n]);
  const R = s.by_region.map(x => [x.region, x.n]), Y = lbl(s.by_type, 'type', TYPES), St = lbl(s.by_status, 'status', STATUSES);
  const mx = a => Math.max(1, ...a.map(x => x[1]));
  return `<h2>Platforma statistikasi</h2><div class="st">${stat(s.orgs, 'Muassasalar')}${stat(fm(s.members), "O'quvchilar")}${stat(fm(s.copies), 'Kitob nusxalari')}${stat(s.librarians, 'Kutubxonachilar')}${stat(fm(s.loans_this_month), 'Shu oy berilgan')}${stat(s.expiring_30, 'Muddati tugayapti', 1)}${stat(fm(s.payments_total), "To'lovlar (so'm)")}</div>
<div class="c bx" style="--cl:#3F7CC4"><b>Faollik: tizimga kirgan muassasalar</b>${[['1', 'Bugun'], ['7', '7 kun ichida'], ['30', '30 kun ichida']].map(([k, l]) => bar(l, s.active_orgs[k], s.orgs)).join('')}</div>
<div class="c bx"><b>Holat</b>${St.map(([l, v]) => bar(l, v, s.orgs)).join('')}</div><div class="c bx" style="--cl:#2E7D6B"><b>Viloyatlar</b>${R.map(([l, v]) => bar(l, v, mx(R))).join('')}</div><div class="c bx" style="--cl:#D9922B"><b>Turi</b>${Y.map(([l, v]) => bar(l, v, mx(Y))).join('')}</div><p class="mu">Faqat umumiy sonlar. O'quvchilarning shaxsiy ma'lumotlari ko'rsatilmaydi.</p>`;
};
SCREENS.plog = async () => {
  const q = S.p.q || '';
  const L = await api('platform/log?q=' + encodeURIComponent(q));
  return `<h2>Harakatlar jurnali</h2><div class="c"><form class="g" onsubmit="event.preventDefault();S.p.q=val('pl_q');draw()"><input id="pl_q" class="in" style="flex:1" placeholder="Muassasa yoki amal" value="${esc(q)}"><button class="b">Qidirish</button></form></div><div class="c sc"><table><tr><th>Vaqt<th>Kim<th>Muassasa<th>Amal</tr>${L.map(e => `<tr><td>${dtt(e.at)}<td>${esc(e.actor)}<td>${esc(e.org)}<td>${esc(e.summary)}`).join('') || empty(4)}</table></div>`;
};
SCREENS.sa = async () => {
  const L = await api('platform/superadmins');
  return `<h2>Super-adminlar</h2><div class="c"><div class="g"><input id="sa_n" class="in" placeholder="Ism"><input id="sa_l" class="in" placeholder="Login"><button class="b bp" onclick="addSA()">Qo'shish</button></div></div><div class="c">${L.map(u => `<div class="g" style="justify-content:space-between;padding:8px 0"><span><b>${esc(u.full_name)}</b> <span class="mu">${esc(u.username)}</span> ${u.is_active ? '' : '<span class="tg x">o\'chirilgan</span>'}</span>${u.id !== S.user.id ? `<button class="b" onclick="toggleSA(${u.id},${!u.is_active})">${u.is_active ? "O'chirish" : 'Faollashtirish'}</button>` : '<span class="mu">siz</span>'}</div>`).join('')}</div>`;
};
function addSA() { const full_name = val('sa_n'), username = val('sa_l').toLowerCase(); if (!full_name || !username) return note(0, 'Ism va loginni kiriting'); ask("Super-admin qo'shasizmi?", `${full_name} platformani to'liq boshqara oladi.`, async () => { const r = await api('platform/superadmins', {method: 'POST', body: {full_name, username}}); await refresh(1, "Qo'shildi"); tempPw(r.username, r.temp_password, "Super-admin qo'shildi"); }, true); }
function toggleSA(id, on) { ask(on ? 'Faollashtirasizmi?' : "O'chirasizmi?", '', async () => { await api(`platform/superadmins/${id}/set-active`, {method: 'POST', body: {is_active: on}}); refresh(1, 'Saqlandi'); }); }

/* ---------- Boshlash ---------- */
(async function init() {
  if (TOKEN) { try { S.user = await api('auth/me'); } catch (_) { S.user = null; } }
  S.role = localStorage.getItem('sl_role');
  S.tab = (location.hash || '').slice(1);
  draw();
})();


/* ---------- ISBN Scanner Queue (Mobil ilovadan skaner qilingan ISBN navbati) ---------- */

// NAV ichiga qo'shish kerak: librarian va admin uchun
// NAV.librarian.push(['scan', 'ISBN Navbati']);
// NAV.admin.push(['scan', 'ISBN Navbati']);

async function scanScreen() {
  const filter = S.p.f || 'pending';
  const list = await api(`library/scan-queue?status=${filter}`);
  
  if (list.length === 0) {
    return `<div class="hd"><h3>📱 ISBN Scanner Navbati</h3></div>
<div class="g" style="margin-bottom:16px">
  <button class="b ${filter === 'pending' ? 'bp' : ''}" onclick="go('scan', {f:'pending'})">Kutilmoqda</button>
  <button class="b ${filter === 'completed' ? 'bp' : ''}" onclick="go('scan', {f:'completed'})">Saqlangan</button>
  <button class="b ${filter === 'rejected' ? 'bp' : ''}" onclick="go('scan', {f:'rejected'})">Bekor qilingan</button>
  <button class="b ${filter === 'all' ? 'bp' : ''}" onclick="go('scan', {f:''})">Barchasi</button>
</div>
<p class="mu">📭 Hech narsa yo'q. Mobil ilovada kutubxonachi ISBN skaner qilganda bu yerda ko'rinadi.</p>`;
  }
  
  const rows = list.map(s => {
    const title = s.google_data?.title || 'Malumot topilmadi';
    const authors = s.google_data?.authors || '—';
    const statusColor = {pending: 'orange', processing: 'blue', completed: 'green', rejected: 'red'}[s.status] || 'gray';
    
    return `<tr onclick="openScanModal(${s.id})" style="cursor:pointer">
      <td>${esc(s.isbn)}</td>
      <td><b>${esc(title)}</b><br><small>${esc(authors)}</small></td>
      <td><span style="color:${statusColor};font-weight:bold">${esc(s.status_label)}</span></td>
      <td>${esc(s.scanned_by?.full_name || '—')}</td>
      <td>${dtt(s.created_at)}</td>
    </tr>`;
  }).join('');
  
  return `<div class="hd"><h3>📱 ISBN Scanner Navbati</h3><div class="g"><button class="b" onclick="go('scan', {f:'pending'})">🔄 Yangilash</button></div></div>
<div class="g" style="margin-bottom:16px">
  <button class="b ${filter === 'pending' ? 'bp' : ''}" onclick="go('scan', {f:'pending'})">Kutilmoqda (${list.filter(s => s.status === 'pending').length})</button>
  <button class="b ${filter === 'completed' ? 'bp' : ''}" onclick="go('scan', {f:'completed'})">Saqlangan</button>
  <button class="b ${filter === 'rejected' ? 'bp' : ''}" onclick="go('scan', {f:'rejected'})">Bekor qilingan</button>
  <button class="b ${filter === '' ? 'bp' : ''}" onclick="go('scan', {f:''})">Barchasi</button>
</div>
<table class="t"><thead><tr><th>ISBN</th><th>Kitob malumoti</th><th>Holat</th><th>Skaner qildi</th><th>Vaqt</th></tr></thead><tbody>${rows}</tbody></table>`;
}

async function openScanModal(scanId) {
  const scan = await api(`library/scan-queue/${scanId}`);
  const g = scan.google_data || {};
  
  const canProcess = scan.status === 'pending' && S.role !== 'admin';  // faqat librarian
  const canReject = scan.status === 'pending';
  
  const modalContent = `<div class="ov" role="dialog" aria-modal="true"><div class="md" style="max-width:700px;max-height:90vh;overflow-y:auto">
    <div class="g" style="justify-content:space-between;align-items:start">
      <div>
        <b style="font-size:18px">ISBN: ${esc(scan.isbn)}</b>
        <p style="margin:4px 0;color:gray">Skaner qildi: ${esc(scan.scanned_by?.full_name || '—')} (${dtt(scan.created_at)})</p>
      </div>
      <button class="b" onclick="$('#modal').innerHTML=''" style="font-size:20px">✕</button>
    </div>
    
    ${scan.status === 'completed' ? `<div class="m ok">✅ Saqlangan! Kitob ID: <a href="#" onclick="go('cat',{id:${scan.created_book_id}});$('#modal').innerHTML=''">${scan.created_book_id}</a></div>` : ''}
    ${scan.status === 'rejected' ? `<div class="m er">❌ Bekor qilingan: ${esc(scan.reject_reason)}</div>` : ''}
    
    <hr style="margin:16px 0">
    
    <h4 style="margin-bottom:8px">📚 Google Books / Open Library dan:</h4>
    ${g.source ? `<p class="mu">Manba: <b>${g.source === 'google' ? 'Google Books' : 'Open Library'}</b></p>` : ''}
    ${g.thumbnail ? `<img src="${esc(g.thumbnail)}" alt="Cover" style="max-width:120px;max-height:180px;margin:8px 0">` : ''}
    
    <form id="scanForm" onsubmit="processScan(event, ${scanId})" class="fg" style="grid-template-columns:1fr;gap:12px">
      <label class="mu">Kitob nomi <span style="color:red">*</span>
        <input class="in" name="title" value="${esc(g.title || '')}" required ${canProcess ? '' : 'readonly'}>
      </label>
      
      <label class="mu">Muallif(lar)
        <input class="in" name="authors" value="${esc(g.authors || '')}${ canProcess ? '' : ' readonly'}">
      </label>
      
      <div class="g" style="grid-template-columns:1fr 1fr">
        <label class="mu">Janr
          <input class="in" name="genre" value="${esc(g.categories || '')}" placeholder="Badiiy adabiyot" ${canProcess ? '' : 'readonly'}>
        </label>
        <label class="mu">Til
          <input class="in" name="language" value="${esc(g.language || 'uz')}" ${canProcess ? '' : 'readonly'}>
        </label>
      </div>
      
      <div class="g" style="grid-template-columns:1fr 1fr 1fr">
        <label class="mu">Nashriyot
          <input class="in" name="publisher" value="${esc(g.publisher || '')}" ${canProcess ? '' : 'readonly'}>
        </label>
        <label class="mu">Yil
          <input class="in" type="number" name="year" value="${esc(g.published_date?.match(/\\d{4}/)?.[0] || '')}" ${canProcess ? '' : 'readonly'}>
        </label>
        <label class="mu">Sahifalar
          <input class="in" type="number" name="pages" value="${esc(g.pages || '')}" ${canProcess ? '' : 'readonly'}>
        </label>
      </div>
      
      <label class="mu">Izoh
        <textarea class="in" name="description" rows="3" ${canProcess ? '' : 'readonly'}>${esc(g.description || '')}</textarea>
      </label>
      
      ${g.thumbnail ? `<input type="hidden" name="cover_url" value="${esc(g.thumbnail)}">` : ''}
      
      ${canProcess ? `<hr style="margin:8px 0">
      
      <h4 style="margin-bottom:8px">📦 Nusxalar</h4>
      <div class="g" style="grid-template-columns:1fr 1fr">
        <label class="mu">Nechta nusxa <span style="color:red">*</span>
          <input class="in" type="number" name="copies_count" value="1" min="1" max="100" required>
        </label>
        <label class="mu">Javon kodi (ixtiyoriy)
          <input class="in" name="shelf_code" placeholder="A-15-3">
        </label>
      </div>
      
      <div class="g" style="justify-content:flex-end;margin-top:12px">
        <button type="button" class="b" onclick="$('#modal').innerHTML=''">Yopish</button>
        ${canReject ? `<button type="button" class="b" onclick="rejectScan(${scanId})" style="background:#dc3545;color:white">❌ Bekor qilish</button>` : ''}
        <button type="submit" class="b bp">✅ Saqlash</button>
      </div>` : `<div class="g" style="justify-content:flex-end;margin-top:12px">
        <button type="button" class="b" onclick="$('#modal').innerHTML=''">Yopish</button>
      </div>`}
    </form>
  </div></div>`;
  
  $('#modal').innerHTML = modalContent;
}

async function processScan(e, scanId) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const data = {
    title: fd.get('title'),
    authors: fd.get('authors'),
    genre: fd.get('genre'),
    publisher: fd.get('publisher'),
    year: fd.get('year') ? parseInt(fd.get('year')) : null,
    pages: fd.get('pages') ? parseInt(fd.get('pages')) : null,
    language: fd.get('language'),
    description: fd.get('description'),
    cover_url: fd.get('cover_url'),
    copies_count: parseInt(fd.get('copies_count')),
    shelf_code: fd.get('shelf_code'),
  };
  
  try {
    const result = await api(`library/scan-queue/${scanId}/process`, {method: 'POST', body: data});
    $('#modal').innerHTML = '';
    note(1, `✅ Saqlandi! Kitob: "${result.book.title}" (${result.copies.length} nusxa)`);
    go('scan', S.p);
  } catch (e) {
    note(0, e.message);
  }
}

async function rejectScan(scanId) {
  const reason = prompt('Bekor qilish sababi:');
  if (!reason || !reason.trim()) return;
  
  try {
    await api(`library/scan-queue/${scanId}/reject`, {method: 'POST', body: {reason: reason.trim()}});
    $('#modal').innerHTML = '';
    note(1, '❌ Bekor qilindi');
    go('scan', S.p);
  } catch (e) {
    note(0, e.message);
  }
}

// SCREENS obyektiga qo'shamiz:
SCREENS.scan = scanScreen;


/* ---------- QR Code Scanner Session ---------- */

let scannerWS = null;
let scannerSession = null;

async function openQRScannerModal() {
  try {
    // Create session
    const response = await api('library/scanner-session/create', {method: 'POST'});
    scannerSession = response;
    
    // Connect WebSocket
    const wsProtocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${location.host}/ws/scanner/${response.session_id}/`;
    
    scannerWS = new WebSocket(wsUrl);
    
    scannerWS.onopen = () => {
      console.log('WebSocket connected');
    };
    
    scannerWS.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('WebSocket message:', data);
      
      if (data.type === 'isbn_scanned') {
        handleScannedISBN(data.isbn, data.google_data);
      }
    };
    
    scannerWS.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    scannerWS.onclose = () => {
      console.log('WebSocket closed');
      scannerWS = null;
    };
    
    // Show QR code modal
    const qrUrl = `/api/library/scanner-session/${response.session_id}/qr`;
    const mobileUrl = `${location.origin}/mobile-scanner.html?session=${response.session_id}`;
    
    $('#modal').innerHTML = `<div class="ov" role="dialog" aria-modal="true"><div class="md" style="max-width:500px">
      <div class="g" style="justify-content:space-between;align-items:center">
        <b style="font-size:18px">📱 Mobil ilovada skaner qiling</b>
        <button class="b" onclick="closeQRScannerModal()" style="font-size:20px">✕</button>
      </div>
      
      <div style="text-align:center;margin:20px 0">
        <img src="${qrUrl}" alt="QR Code" style="width:300px;height:300px;border:2px solid #ddd;border-radius:8px">
      </div>
      
      <div class="m" style="background:#e3f2fd;color:#1976d2;border:1px solid #90caf9">
        <b>📲 Qanday ishlaydi:</b>
        <ol style="margin:10px 0 0 20px;text-align:left">
          <li>Telefonda kamera ilovasini oching</li>
          <li>Yuqoridagi QR kodni skaner qiling</li>
          <li>Browser ochiladi (login kerak emas!)</li>
          <li>ISBN barkodini skaner qiling</li>
          <li>Bu ekranda avtomatik paydo bo'ladi!</li>
        </ol>
      </div>
      
      <p class="mu" style="margin-top:16px">
        Yoki telefonda to'g'ridan-to'g'ri oching:<br>
        <a href="${mobileUrl}" target="_blank" style="color:#007bff;word-break:break-all">${mobileUrl}</a>
      </p>
      
      <div class="g" style="justify-content:center;margin-top:20px">
        <button class="b" onclick="closeQRScannerModal()">Yopish</button>
      </div>
    </div></div>`;
    
  } catch (err) {
    note(0, err.message);
  }
}

function closeQRScannerModal() {
  if (scannerWS) {
    scannerWS.close();
    scannerWS = null;
  }
  scannerSession = null;
  $('#modal').innerHTML = '';
}

async function handleScannedISBN(isbn, googleData) {
  note(1, `📱 ISBN qabul qilindi: ${isbn}`);
  
  // Close QR modal
  closeQRScannerModal();
  
  // Open book creation modal with pre-filled data
  const title = googleData?.title || '';
  const authors = googleData?.authors || '';
  const publisher = googleData?.publisher || '';
  const year = googleData?.published_date?.match(/\d{4}/)?.[0] || '';
  const pages = googleData?.pages || '';
  const language = googleData?.language || 'uz';
  const description = googleData?.description || '';
  const coverUrl = googleData?.thumbnail || '';
  const genre = googleData?.categories || '';
  
  $('#modal').innerHTML = `<div class="ov" role="dialog" aria-modal="true"><div class="md" style="max-width:700px;max-height:90vh;overflow-y:auto">
    <div class="g" style="justify-content:space-between;align-items:start">
      <div>
        <b style="font-size:18px">📚 Yangi kitob qo'shish</b>
        <p style="margin:4px 0;color:gray">ISBN: ${esc(isbn)}</p>
      </div>
      <button class="b" onclick="$('#modal').innerHTML=''" style="font-size:20px">✕</button>
    </div>
    
    <div class="m ok" style="margin:16px 0">✅ ISBN mobil ilovadan skaner qilindi! Malumotlarni tekshiring va saqlang.</div>
    
    ${coverUrl ? `<img src="${esc(coverUrl)}" alt="Cover" style="max-width:120px;max-height:180px;margin:8px 0">` : ''}
    
    <form id="quickBookForm" onsubmit="saveQuickBook(event, '${esc(isbn)}')" class="fg" style="grid-template-columns:1fr;gap:12px">
      <label class="mu">Kitob nomi <span style="color:red">*</span>
        <input class="in" name="title" value="${esc(title)}" required autofocus>
      </label>
      
      <label class="mu">Muallif(lar)
        <input class="in" name="authors" value="${esc(authors)}">
      </label>
      
      <div class="g" style="grid-template-columns:1fr 1fr">
        <label class="mu">Janr
          <input class="in" name="genre" value="${esc(genre)}" placeholder="Badiiy adabiyot">
        </label>
        <label class="mu">Til
          <input class="in" name="language" value="${esc(language)}">
        </label>
      </div>
      
      <div class="g" style="grid-template-columns:1fr 1fr 1fr">
        <label class="mu">Nashriyot
          <input class="in" name="publisher" value="${esc(publisher)}">
        </label>
        <label class="mu">Yil
          <input class="in" type="number" name="year" value="${esc(year)}">
        </label>
        <label class="mu">Sahifalar
          <input class="in" type="number" name="pages" value="${esc(pages)}">
        </label>
      </div>
      
      <label class="mu">Izoh
        <textarea class="in" name="description" rows="3">${esc(description)}</textarea>
      </label>
      
      <input type="hidden" name="cover_url" value="${esc(coverUrl)}">
      
      <hr style="margin:8px 0">
      
      <h4 style="margin-bottom:8px">📦 Nusxalar</h4>
      <div class="g" style="grid-template-columns:1fr 1fr">
        <label class="mu">Nechta nusxa <span style="color:red">*</span>
          <input class="in" type="number" name="copies_count" value="1" min="1" max="100" required>
        </label>
        <label class="mu">Javon kodi (ixtiyoriy)
          <input class="in" name="shelf_code" placeholder="A-15-3">
        </label>
      </div>
      
      <div class="g" style="justify-content:flex-end;margin-top:12px">
        <button type="button" class="b" onclick="$('#modal').innerHTML=''">Bekor qilish</button>
        <button type="submit" class="b bp">✅ Saqlash</button>
      </div>
    </form>
  </div></div>`;
}

async function saveQuickBook(e, isbn) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const data = {
    isbn: isbn,
    title: fd.get('title'),
    authors: fd.get('authors'),
    genre: fd.get('genre'),
    publisher: fd.get('publisher'),
    year: fd.get('year') ? parseInt(fd.get('year')) : null,
    pages: fd.get('pages') ? parseInt(fd.get('pages')) : null,
    language: fd.get('language'),
    description: fd.get('description'),
    cover_url: fd.get('cover_url'),
  };
  
  const copiesCount = parseInt(fd.get('copies_count'));
  const shelfCode = fd.get('shelf_code');
  
  try {
    // Create book
    const book = await api('books', {method: 'POST', body: data});
    
    // Create copies
    const copyPromises = [];
    for (let i = 0; i < copiesCount; i++) {
      copyPromises.push(api('copies', {method: 'POST', body: {book: book.id}}));
    }
    await Promise.all(copyPromises);
    
    $('#modal').innerHTML = '';
    note(1, `✅ Saqlandi! Kitob: "${book.title}" (${copiesCount} nusxa)`);
    
    // Refresh catalog if on that page
    if (S.tab === 'cat') {
      await draw();
    }
  } catch (err) {
    note(0, err.message);
  }
}


// Mobil ilova uchun QR kod (login)
let mobileQRSession = null;

async function showMobileQR() {
  try {
    const response = await api('library/scanner-session/create', {method: 'POST'});
    mobileQRSession = response;
    
    const qrUrl = `/api/library/scanner-session/${response.session_id}/qr`;
    const mobileLoginUrl = `exp://192.168.1.100:8081?session=${response.session_id}`;
    
    $('#modal').innerHTML = `<div class="ov" role="dialog" aria-modal="true"><div class="md" style="max-width:500px">
      <div class="g" style="justify-content:space-between;align-items:center">
        <b style="font-size:18px">📱 Mobil ilovadan kirish</b>
        <button class="b" onclick="$('#modal').innerHTML=''" style="font-size:20px">✕</button>
      </div>
      
      <div style="text-align:center;margin:20px 0">
        <img src="${qrUrl}" alt="QR Code" style="width:250px;height:250px;border:2px solid #ddd;border-radius:8px">
      </div>
      
      <div class="m" style="background:#e3f2fd;color:#1976d2;border:1px solid #90caf9">
        <b>📲 Qanday ishlaydi:</b>
        <ol style="margin:10px 0 0 20px;text-align:left">
          <li>Mobil ilovani oching (Expo Go yoki o'rnatilgan ilova)</li>
          <li>Yuqoridagi QR kodni skaner qiling</li>
          <li>Avtomatik login qilinadi (parol kerak emas!)</li>
          <li>ISBN barkodini skaner qilishni boshlang</li>
        </ol>
      </div>
      
      <div class="g" style="justify-content:center;margin-top:20px">
        <button class="b" onclick="$('#modal').innerHTML=''">Yopish</button>
      </div>
    </div></div>`;
    
  } catch (err) {
    note(0, err.message);
  }
}
