/*
 * Seasonal UI — trang trí theo mùa / ngày lễ, thuần giao diện.
 * Nguyên tắc: tĩnh là mặc định, chuyển động chỉ là điểm nhấn hiếm (mở trang + 60–180s/lần),
 * chỉ trong các vùng được quy hoạch (logo, thanh header, banner), không phủ toàn màn hình.
 */
(() => {
  'use strict';
  const C = window.VinhUniCalendar, A = window.VinhUniArt;
  if (!C || !A) return;
  const root = document.documentElement;
  const $$ = (s, p) => Array.from((p || document).querySelectorAll(s));
  const rand = (a, b) => a + Math.random() * (b - a);
  const NAMES = {spring: 'Mùa xuân', summer: 'Mùa hạ', autumn: 'Mùa thu', winter: 'Mùa đông'};
  const RANGE = {spring: 'tháng 2 – 4', summer: 'tháng 5 – 7', autumn: 'tháng 8 – 10', winter: 'tháng 11 – 1'};
  const P = A.palette;

  // ---------- Chế độ xem trước (chỉ trên localhost) ----------
  const isDev = /^(localhost|127\.0\.0\.1|\[::1\]|.+\.localhost)$/.test(location.hostname);
  let dev = {};
  if (isDev) {
    try { dev = JSON.parse(sessionStorage.getItem('vinhuni_dev_preview') || '{}'); } catch (_) { dev = {}; }
    const q = new URLSearchParams(location.search);
    if (q.get('preview') === 'off') dev = {};
    else if (q.has('preview')) dev.panel = true;
    for (const k of ['date', 'season', 'theme']) if (q.has(k)) dev[k] = q.get(k) || undefined;
    const saveDev = () => { try { sessionStorage.setItem('vinhuni_dev_preview', JSON.stringify(dev)); } catch (_) {} };
    saveDev(); window.__saveDev = saveDev;
  }

  // ---------- Chế độ hiệu ứng: auto | static | off ----------
  const MODES = ['auto', 'static', 'off'], MODE_LABEL = {auto: 'Tự động', static: 'Tĩnh', off: 'Tắt'};
  let mode = 'auto';
  try {
    const m = localStorage.getItem('vinhuni_fx_mode');
    if (MODES.includes(m)) mode = m; else if (localStorage.getItem('vinhuni_effects') === 'off') mode = 'off';
  } catch (_) {}
  const reducedQuery = matchMedia('(prefers-reduced-motion: reduce)');
  const canMove = () => mode === 'auto' && !reducedQuery.matches && window.innerWidth >= 640;

  // ---------- Ngày / mùa / chủ đề hiện tại ----------
  const realToday = () => C.todayVN();
  const getToday = () => {
    const m = dev.date && /^(\d{4})-(\d{2})-(\d{2})$/.exec(dev.date);
    return m ? C.dayOf(+m[1], +m[2], +m[3]) : realToday();
  };
  let state = {};
  const resolve = () => {
    const today = getToday();
    const season = NAMES[dev.season] ? dev.season : C.seasonOfMonth(today.m);
    const hol = dev.theme === 'none' ? null : C.activeTheme(today);
    let theme = season;
    if (dev.theme && dev.theme !== 'none') theme = dev.theme; else if (hol) theme = hol.ev.theme;
    state = {today, season, theme, next: C.nextEvent(today)};
  };

  // ---------- Dựng nội dung tĩnh ----------
  const logoLayers = new Set();
  const decorateLogos = () => {
    for (const wrap of $$('[data-logo-deco]')) {
      let badge = wrap.querySelector('.sd-badge'), fx = wrap.querySelector('.sd-logo-fx');
      if (!badge) { badge = document.createElement('span'); badge.className = 'sd-badge'; badge.setAttribute('aria-hidden', 'true'); wrap.append(badge); }
      if (!fx) { fx = document.createElement('span'); fx.className = 'sd-logo-fx'; fx.setAttribute('aria-hidden', 'true'); wrap.append(fx); }
      badge.dataset.theme = state.theme;
      badge.innerHTML = mode === 'off' ? '' : A.badge(state.theme);
    }
  };
  const decorateArt = () => {
    for (const el of $$('[data-season-art]')) {
      el.dataset.theme = state.theme;
      // Dashboard cards often hold figures and actions: leave those surfaces clear.
      if (mode === 'off' || !el.closest('.hero, .login-stage')) el.innerHTML = '';
      else if (el.classList.contains('season-art--login') && ['winter', 'xmas'].includes(state.theme)) el.innerHTML = A.loginAccent();
      else el.innerHTML = A.art(state.theme);
    }
  };
  const ensureStrips = () => {
    for (const host of $$('.app-header, .site-header, .utility-bar')) {
      if (!host.querySelector('.sd-header-strip')) { const s = document.createElement('span'); s.className = 'sd-header-strip'; s.setAttribute('aria-hidden', 'true'); host.append(s); }
    }
  };
  const renderStrips = () => {
    ensureStrips();
    for (const s of $$('.sd-header-strip')) {
      const width = Math.round(s.parentElement.getBoundingClientRect().width);
      const key = `${state.theme}:${mode}:${width}`;
      if (s.dataset.renderKey === key) continue;
      s.dataset.renderKey = key;
      s.dataset.theme = state.theme;
      if (mode === 'off' || width < 320) { s.innerHTML = ''; continue; }
      if (state.theme !== 'xmas') {
        s.innerHTML = `<span class="sd-edge sd-edge--left">${A.badge(state.theme)}</span><span class="sd-edge sd-edge--right">${A.badge(state.theme)}</span>`;
        continue;
      }
      const count = Math.max(8, Math.floor((width - 24) / 32));
      const gap = (width - 24) / count;
      const groups = Math.ceil(count / 5);
      const groupWidth = width / groups;
      const bulbs = Array.from({length: count}, (_, i) => {
        const x = Math.round(12 + gap * (i + .5));
        const t = (x % groupWidth) / groupWidth;
        const drop = Math.round(2 + 12 * 4 * t * (1 - t));
        return `<span class="sd-bulb sd-bulb--${i % 4}" style="left:${x}px;top:${drop}px;--tilt:${[-9, 7, -5, 10][i % 4]}deg;--phase:${(i * 1.7) % 7}s"><i></i></span>`;
      }).join('');
      let path = 'M0 2';
      for (let i = 0; i < groups; i++) {
        path += ` Q${Math.round((i + .5) * groupWidth)} 26 ${Math.round((i + 1) * groupWidth)} 2`;
      }
      s.innerHTML = `<svg class="sd-wire" viewBox="0 0 ${width} 30" preserveAspectRatio="none" aria-hidden="true"><path d="${path}"/></svg>${bulbs}`;
    }
  };
  const updatePublicHeader = () => {
    const header = document.querySelector('.site-header');
    const utility = document.querySelector('.utility-bar');
    if (!header || !utility) return;
    root.dataset.headerCondensed = header.getBoundingClientRect().bottom <= utility.getBoundingClientRect().bottom + 2 ? 'true' : 'false';
  };
  const ensureControls = () => {
    if (document.querySelector('.sd-settings')) return;
    const el = document.createElement('div');
    el.className = 'sd-settings';
    el.innerHTML = `<button type="button" class="sd-settings__button" data-fx-open title="Cài đặt hiệu ứng" aria-label="Cài đặt hiệu ứng" aria-expanded="false" aria-controls="sd-settings-panel"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 3 1.6 5.4L19 10l-5.4 1.6L12 17l-1.6-5.4L5 10l5.4-1.6L12 3Z"/><path d="m19.5 16 .7 1.8L22 18.5l-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8Z"/></svg></button><div class="sd-settings__panel" id="sd-settings-panel" role="dialog" aria-label="Cài đặt hiệu ứng" hidden><div class="sd-settings__head"><strong>Cài đặt hiệu ứng</strong><button type="button" data-fx-close aria-label="Đóng cài đặt hiệu ứng">×</button></div><div class="sd-settings__options" role="radiogroup" aria-label="Chế độ hiệu ứng">${MODES.map(m => `<label><input type="radio" name="seasonal-mode" value="${m}" data-fx-mode><span>${MODE_LABEL[m]}</span></label>`).join('')}</div></div>`;
    document.body.append(el);
  };
  const renderControls = () => {
    for (const input of $$('[data-fx-mode]')) input.checked = input.value === mode;
  };
  const renderLabels = () => {
    const calendarIcon = document.querySelector('.header-status .countdown-wrap svg');
    if (calendarIcon) for (const wrap of $$('.season-mobileline .countdown-wrap')) {
      if (!wrap.querySelector('svg')) wrap.prepend(calendarIcon.cloneNode(true));
    }
    for (const chip of $$('[data-season-chip]')) {
      chip.innerHTML = `<span class="season-chip__icon">${A.icon(state.season)}</span><span class="season-chip__name">${NAMES[state.season]}</span>`;
      chip.title = `${NAMES[state.season]} (${RANGE[state.season]}) — quy ước hiển thị giao diện, không phải dự báo thời tiết`;
    }
    const d = C.describe(state.next, state.today);
    for (const el of $$('[data-countdown]')) {
      el.hidden = !d.text;
      el.replaceChildren();
      if (d.days >= 2) {
        const number = String(d.days);
        const at = d.text.indexOf(number);
        el.append(document.createTextNode(d.text.slice(0, at)));
        const emphasis = document.createElement('strong');
        emphasis.textContent = number;
        el.append(emphasis, document.createTextNode(d.text.slice(at + number.length)));
      } else el.textContent = d.text;
      el.setAttribute('aria-label', d.text);
      el.removeAttribute('title');
    }
  };
  const renderAll = () => {
    resolve();
    root.dataset.season = state.season;
    root.dataset.seasonTheme = state.theme;
    root.dataset.effects = mode;
    root.dataset.motion = canMove() ? 'on' : 'off';
    decorateLogos(); decorateArt(); renderStrips(); renderLabels(); renderControls();
    if (dev.panel) syncPanel();
  };

  // ---------- Điểm nhấn chuyển động (WAAPI, tự gỡ sau khi chạy) ----------
  const live = new Set();
  const cancelAll = () => { for (const a of Array.from(live)) a.cancel(); live.clear(); };
  const play = (el, frames, opt) => {
    const a = el.animate(frames, Object.assign({fill: 'both', easing: 'cubic-bezier(.4,0,.2,1)'}, opt));
    live.add(a);
    const done = () => { live.delete(a); if (el.classList.contains('sd-fx')) el.remove(); };
    a.finished.then(done, done);
    return a;
  };
  const mk = (zone, html, style) => {
    const d = document.createElement('span');
    d.className = 'sd-fx'; d.setAttribute('aria-hidden', 'true'); d.innerHTML = html;
    Object.assign(d.style, style); zone.append(d); return d;
  };
  const sv = (inner, vb, w, h) => `<svg viewBox="${vb}" width="${w}" height="${h}" fill="none" stroke-linecap="round" stroke-linejoin="round">${inner}</svg>`;
  const petal = (fill, stroke, s) => sv(`<path d="M12 2C19 6 19 17 12 22C5 17 5 6 12 2Z" fill="${fill}" fill-opacity=".6" stroke="${stroke}" stroke-width="1.2"/>`, '0 0 24 24', s, s);
  const leafSvg = (fill, stroke, s) => sv(`<path d="M2 22C2 10 10 3 22 2C21 14 14 22 2 22Z" fill-opacity=".4" fill="${fill}" stroke="${stroke}" stroke-width="1.2"/><path d="M4 20L16 8" stroke="${stroke}" stroke-width="1"/>`, '0 0 24 24', s, s);
  const flakeSvg = s => A.parts.svg(A.parts.flake(12, 12, 10, 0, P.steel, 1.3), '0 0 24 24', 'sd-icon-svg').replace('<svg ', `<svg width="${s}" height="${s}" `);
  const fall = (el, dx, dy, spin, ms, op, delay) => play(el, [
    {transform: 'translate(0,0) rotate(0deg)', opacity: 0},
    {transform: `translate(${dx * .25}px,${dy * .3}px) rotate(${spin * .3}deg)`, opacity: op, offset: .2},
    {transform: `translate(${-dx * .1}px,${dy * .6}px) rotate(${spin * .6}deg)`, opacity: op, offset: .6},
    {transform: `translate(${dx}px,${dy}px) rotate(${spin}deg)`, opacity: 0}], {duration: ms, delay: delay || 0});

  const visibleBox = el => { const r = el.getBoundingClientRect(); return r.width > 40 && r.height > 20 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth; };
  const zone = name => {
    const sel = {logo: '.sd-logo-fx', banner: '.hero > .season-art, .login-stage > .season-art', header: '.sd-header-strip'}[name];
    const list = $$(sel).filter(el => el.isConnected && (name === 'logo' ? true : visibleBox(el)) && el.getClientRects().length);
    return list.length ? list[Math.floor(Math.random() * list.length)] : null;
  };

  const swayBadge = z => { const s = z.parentElement.querySelector('.sd-badge svg'); if (s) play(s, [{transform: 'rotate(0)'}, {transform: 'rotate(7deg)'}, {transform: 'rotate(-3deg)'}, {transform: 'rotate(0)'}], {duration: 2800, easing: 'ease-in-out'}); };
  const EGG = {
    badgeSway: swayBadge,
    petalsFall: (z, a, b) => { const w = z.clientWidth; [[0, 5200, 62], [1400, 6000, 96]].forEach(([delay, ms, off]) => fall(mk(z, petal(a || P.blush, b || P.peach, 11), {left: (w - off) + 'px', top: '12%'}), 14, Math.max(36, z.clientHeight * .7), 160, ms, .8, delay)); },
    phuongPetal: z => { const w = z.clientWidth; fall(mk(z, petal('#C98F78', P.clay, 13), {left: (w - 84) + 'px', top: '14%'}), 18, Math.max(36, z.clientHeight * .7), 190, 5600, .8); },
    leafFall: z => { const w = z.clientWidth; fall(mk(z, leafSvg('#D3B98B', P.ochre, 15), {left: (w - 96) + 'px', top: '14%'}), -22, Math.max(40, z.clientHeight * .7), 260, 6200, .85); },
    branchSway: z => { $$('.sd-sway', z).forEach(g => play(g, [{transform: 'rotate(0deg)'}, {transform: 'rotate(-1.4deg)'}, {transform: 'rotate(1deg)'}, {transform: 'rotate(0deg)'}], {duration: 4800, easing: 'ease-in-out'})); },
    crystalTurn: z => { const c = z.querySelector('.sd-flake'); if (c) play(c, [{transform: 'rotate(0deg)'}, {transform: 'rotate(40deg)'}, {transform: 'rotate(0deg)'}], {duration: 7000, easing: 'ease-in-out'}); },
    flagWave: z => { $$('.sd-cloth', z).forEach(g => play(g, [{transform: 'skewY(0deg)'}, {transform: 'skewY(2.4deg)'}, {transform: 'skewY(-1.6deg)'}, {transform: 'skewY(0deg)'}], {duration: 4400, easing: 'ease-in-out'})); },
    hatSettle: z => { const h = z.parentElement.querySelector('.sd-hat-svg'); if (h) play(h, [{transform: 'translateY(-8px) rotate(-6deg)', opacity: 0}, {transform: 'translateY(1px) rotate(1deg)', opacity: 1, offset: .6}, {transform: 'translateY(0) rotate(0)', opacity: 1}], {duration: 1800}); }
  };
  // Mỗi mùa/ngày lễ: tối đa 2–3 điểm nhấn. Mục đầu tiên có vùng 'logo' là hiệu ứng chào khi mở trang.
  const EGGS = {
    spring: [['logo', 'badgeSway'], ['banner', 'petalsFall']],
    summer: [['logo', 'badgeSway'], ['banner', 'phuongPetal']],
    autumn: [['logo', 'badgeSway'], ['banner', 'leafFall'], ['banner', 'branchSway']],
    winter: [['logo', 'badgeSway'], ['banner', 'crystalTurn']],
    xmas: [['logo', 'hatSettle'], ['banner', 'crystalTurn']],
    tet: [['logo', 'badgeSway'], ['banner', 'petalsFall'], ['banner', 'branchSway']],
    national: [['logo', 'badgeSway'], ['banner', 'flagWave']],
    teacher: [['logo', 'badgeSway'], ['banner', 'branchSway']]
  };
  const runEgg = (pick) => {
    const list = (EGGS[state.theme] || []).filter(([z]) => zone(z));
    if (!list.length) return false;
    const [zn, name] = pick ? list.find(e => e[0] === 'logo') || list[0] : list[Math.floor(Math.random() * list.length)];
    const z = zone(zn);
    if (!z) return false;
    const args = state.theme === 'tet' && name === 'petalsFall' ? ['#EEDFA3', P.mai] : [];
    EGG[name](z, ...args);
    return true;
  };

  // ---------- Lịch xuất hiện ----------
  let timer = 0;
  const busy = () => {
    const el = document.activeElement;
    if (el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable)) return true;
    for (const m of $$('dialog[open], [role="dialog"], [aria-modal="true"], .fixed.inset-0')) {
      if (m.closest('.sd-dev')) continue;
      const cs = getComputedStyle(m);
      if (cs.display !== 'none' && cs.visibility !== 'hidden' && m.getClientRects().length && m.offsetWidth > innerWidth * .5 && m.offsetHeight > innerHeight * .5 && !m.classList.contains('hidden')) return true;
    }
    return false;
  };
  const schedule = ms => {
    clearTimeout(timer); timer = 0;
    if (!canMove() || document.hidden) return;
    timer = setTimeout(() => { if (busy() || document.hidden) schedule(30000); else { runEgg(false); schedule(rand(60000, 180000)); } }, ms);
  };
  const scope = document.querySelector('.app-header') ? 'app' : 'public';
  const intro = () => {
    if (!canMove()) return;
    const key = `vinhuni_deco_intro:${scope}:${state.theme}`;
    try { if (sessionStorage.getItem(key)) return; sessionStorage.setItem(key, '1'); } catch (_) {}
    setTimeout(() => { if (!busy()) runEgg(true); }, 700);
  };
  const restart = () => { cancelAll(); schedule(rand(20000, 45000)); };

  // ---------- Đổi chế độ ----------
  const setMode = m => {
    mode = m;
    try { localStorage.setItem('vinhuni_fx_mode', m); localStorage.setItem('vinhuni_effects', m === 'off' ? 'off' : 'on'); } catch (_) {}
    cancelAll(); renderAll(); schedule(rand(20000, 45000));
  };
  const closeControls = () => {
    const panel = document.querySelector('.sd-settings__panel'), button = document.querySelector('[data-fx-open]');
    if (panel) panel.hidden = true;
    if (button) button.setAttribute('aria-expanded', 'false');
  };
  document.addEventListener('click', e => {
    const button = e.target.closest('[data-fx-open]');
    if (button) {
      const panel = document.querySelector('.sd-settings__panel');
      const opening = panel.hidden;
      panel.hidden = !opening;
      button.setAttribute('aria-expanded', String(opening));
      if (opening) panel.querySelector('input:checked')?.focus();
    } else if (e.target.closest('[data-fx-close]')) { closeControls(); document.querySelector('[data-fx-open]')?.focus(); }
    else if (!e.target.closest('.sd-settings')) closeControls();
  });
  document.addEventListener('change', e => { if (e.target.matches('[data-fx-mode]')) setMode(e.target.value); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !document.querySelector('.sd-settings__panel')?.hidden) { closeControls(); document.querySelector('[data-fx-open]')?.focus(); } });
  document.addEventListener('visibilitychange', () => { if (document.hidden) { clearTimeout(timer); cancelAll(); } else { dayCheck(); schedule(rand(20000, 45000)); } });
  reducedQuery.addEventListener?.('change', () => { cancelAll(); renderAll(); schedule(rand(20000, 45000)); });
  let resizeT = 0;
  window.addEventListener('resize', () => { clearTimeout(resizeT); resizeT = setTimeout(() => { const m = canMove() ? 'on' : 'off'; if (m !== root.dataset.motion) { cancelAll(); renderAll(); schedule(rand(20000, 45000)); } else renderStrips(); updatePublicHeader(); }, 200); });
  window.addEventListener('scroll', updatePublicHeader, {passive: true});

  // ---------- Tự cập nhật khi sang ngày mới (múi giờ Việt Nam) ----------
  let dayTimer = 0, lastDay = null;
  const dayCheck = () => {
    if (dev.date) return;
    const n = realToday().n;
    if (lastDay !== null && n !== lastDay) { cancelAll(); renderAll(); schedule(rand(20000, 45000)); }
    lastDay = n;
    clearTimeout(dayTimer);
    const msLeft = 86400000 - ((Date.now() + 7 * 3600000) % 86400000);
    dayTimer = setTimeout(dayCheck, msLeft + 1500);
  };

  // ---------- Bảng xem trước (chỉ khi có ?preview trên localhost) ----------
  let panel = null;
  const iso = n => { const t = C.fromDayNum(n); return `${t.y}-${String(t.m).padStart(2, '0')}-${String(t.d).padStart(2, '0')}`; };
  const buildPanel = () => {
    panel = document.createElement('div');
    panel.className = 'sd-dev';
    const evOpts = C.EVENTS.map(e => `<option value="${e.id}">${e.name}</option>`).join('');
    panel.innerHTML = `<strong>Xem trước mùa (chỉ localhost)</strong>
      <label>Ngày giả lập <input type="date" data-k="date"></label>
      <label>Sự kiện <select data-k="event"><option value="">—</option>${evOpts}</select></label>
      <label>Lệch ngày <select data-k="offset"><option value="-30">−30 (còn nhiều ngày)</option><option value="-11">−11</option><option value="-2">−2</option><option value="-1">−1 (ngày mai)</option><option value="0" selected>0 (đúng ngày)</option><option value="1">+1 (sau sự kiện)</option><option value="4">+4</option></select></label>
      <label>Mùa <select data-k="season"><option value="">Tự động</option><option value="spring">Xuân</option><option value="summer">Hạ</option><option value="autumn">Thu</option><option value="winter">Đông</option></select></label>
      <label>Chủ đề <select data-k="theme"><option value="">Tự động</option><option value="none">Chỉ mùa</option><option value="xmas">Giáng sinh</option><option value="tet">Tết</option><option value="national">Quốc khánh</option><option value="teacher">Nhà giáo</option></select></label>
      <div class="sd-dev__row"><button type="button" data-a="egg">Chạy hiệu ứng</button><button type="button" data-a="reset">Đặt lại</button><button type="button" data-a="hide">Ẩn</button></div>
      <small data-k="info"></small>`;
    document.body.append(panel);
    panel.addEventListener('change', e => {
      const k = e.target.dataset.k; if (!k) return;
      const v = e.target.value;
      if (k === 'date') dev.date = v || undefined;
      if (k === 'season') dev.season = v || undefined;
      if (k === 'theme') dev.theme = v || undefined;
      if (k === 'event' || k === 'offset') {
        const id = panel.querySelector('[data-k="event"]').value, off = Number(panel.querySelector('[data-k="offset"]').value);
        if (id) { const o = C.occurrences(realToday(), C.EVENTS, 400).find(x => x.ev.id === id && x.start >= realToday().n - 0); if (o) dev.date = iso(o.start + off); }
      }
      window.__saveDev(); cancelAll(); renderAll();
    });
    panel.addEventListener('click', e => {
      const a = e.target.dataset.a; if (!a) return;
      if (a === 'egg') { cancelAll(); runEgg(false) || runEgg(true); }
      if (a === 'reset') { dev = {panel: true}; window.__saveDev(); cancelAll(); renderAll(); }
      if (a === 'hide') { dev.panel = false; window.__saveDev(); panel.remove(); panel = null; }
    });
  };
  const syncPanel = () => {
    if (!panel) buildPanel();
    const set = (k, v) => { const el = panel.querySelector(`[data-k="${k}"]`); if (el && document.activeElement !== el) el.value = v || ''; };
    set('date', dev.date || iso(state.today.n)); set('season', dev.season); set('theme', dev.theme);
    panel.querySelector('[data-k="info"]').textContent = `${C.formatDate(state.today.n)} · ${NAMES[state.season]} · chủ đề: ${state.theme}`;
  };

  // ---------- Khởi động ----------
  const init = () => {
    ensureControls();
    renderAll(); updatePublicHeader(); dayCheck();
    if (typeof ResizeObserver !== 'undefined') {
      const headerObserver = new ResizeObserver(() => { renderStrips(); updatePublicHeader(); });
      $$('.app-header, .site-header, .utility-bar').forEach(host => headerObserver.observe(host));
    }
    if (location.pathname.indexOf('/login') === 0) { try { for (let i = sessionStorage.length - 1; i >= 0; i--) { const k = sessionStorage.key(i); if (k && k.indexOf('vinhuni_deco_intro:app:') === 0) sessionStorage.removeItem(k); } } catch (_) {} }
    intro(); schedule(rand(60000, 120000));
  };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', init) : init();
})();
