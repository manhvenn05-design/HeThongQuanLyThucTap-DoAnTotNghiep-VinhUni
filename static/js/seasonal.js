/*
 * Seasonal UI — trang trí theo mùa / ngày lễ, thuần giao diện.
 * Nguyên tắc: tĩnh là mặc định, chuyển động chỉ là điểm nhấn hiếm (mở trang + nhịp ngắn cục bộ),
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
  const canMove = () => mode === 'auto' && !reducedQuery.matches;

  // ---------- Ngày / mùa / chủ đề hiện tại ----------
  const realToday = () => C.todayVN();
  const getToday = () => {
    const m = dev.date && /^(\d{4})-(\d{2})-(\d{2})$/.exec(dev.date);
    return m ? C.dayOf(+m[1], +m[2], +m[3]) : realToday();
  };
  let state = {};
  const resolve = () => {
    const today = getToday();
    const chosen = window.VinhUniAppearance?.get().season || 'auto';
    let season = NAMES[chosen] ? chosen : (NAMES[dev.season] ? dev.season : C.seasonOfMonth(today.m));
    const hol = dev.theme === 'none' ? null : C.activeTheme(today);
    let theme = season;
    if (dev.theme && dev.theme !== 'none') theme = dev.theme; else if (hol && !NAMES[chosen]) theme = hol.ev.theme;
    if (theme === 'tet') season = 'spring';
    if (theme === 'xmas') season = 'winter';
    state = {today, season, theme, next: C.nextEvent(today)};
  };

  // ---------- Dựng nội dung tĩnh ----------
  const decorateLogos = () => {
    for (const wrap of $$('[data-logo-deco]')) {
      let badge = wrap.querySelector('.sd-badge');
      if (mode === 'off') { badge?.remove(); continue; }
      if (!badge) {
        badge = document.createElement('span');
        badge.className = 'sd-badge';
        badge.setAttribute('aria-hidden', 'true');
        wrap.append(badge);
      }
      if (badge.dataset.theme === state.theme) continue;
      badge.dataset.theme = state.theme;
      badge.innerHTML = A.badge(state.theme);
    }
  };
  const air = season => {
    const count = {spring:8,summer:9,autumn:5,winter:24}[season];
    const glyph = A.airborne(season);
    return Array.from({length:count}, (_,i) => {
      const size = glyph ? rand(12,season === 'spring' ? 19 : 24) : rand(2,6);
      const x = 42 + (i+Math.random())*51/count;
      const speed = rand(6,11);
      // Distribute the phases independently of position so the particles do not form a line.
      const phase = (i * .618 + Math.random() * .18) % 1;
      const sway = season === 'winter' ? rand(-60,24) : rand(-105,-42);
      return `<i style="--x:${x}%;--size:${size}px;--sway:${sway}px;--alpha:${rand(.58,.95)};--speed:${speed}s;--delay:-${speed*phase}s">${glyph}</i>`;
    }).join('');
  };
  const decorateArt = () => {
    const slots = [
      ['.site-header .brand-row', 'sd-garden', A.scene],
      ['.hero-shade', 'sd-air', air],
      ['.public-footer', 'sd-motif', A.motif]
    ];
    for (const [selector, classes, draw] of slots) {
      for (const host of $$(selector)) {
        let art = host.querySelector(':scope > [data-sd-art]');
        if (mode === 'off') { art?.remove(); continue; }
        if (!art) {
          art = document.createElement('span');
          art.className = classes;
          art.dataset.sdArt = '';
          art.setAttribute('aria-hidden','true');
          host.insertBefore(art, host.querySelector(':scope > .header-status'));
        }
        if (art.dataset.season === state.season) continue;
        art.dataset.season = state.season;
        art.innerHTML = draw(state.season);
      }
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
      const key = `${state.season}:${state.theme}:${mode}:${width}`;
      if (s.dataset.renderKey === key) continue;
      s.dataset.renderKey = key;
      s.dataset.theme = state.theme;
      if (mode === 'off' || width < 320) { s.innerHTML = ''; continue; }
      if (state.season !== 'winter') {
        s.innerHTML = '';
        continue;
      }
      const count = Math.max(8, Math.floor((width - 24) / 32));
      const gap = (width - 24) / count;
      const groups = Math.ceil(count / 5);
      const groupWidth = width / groups;
      const bulbs = Array.from({length: count}, (_, i) => {
        const x = Math.round(12 + gap * (i + .5));
        const t = (x % groupWidth) / groupWidth;
        const drop = 2 + 48 * t * (1 - t);
        return `<span class="sd-bulb sd-bulb--${i % 4}" style="left:${x}px;top:${drop}px;--tilt:${[-9, 7, -5, 10][i % 4]}deg"><i><b></b></i></span>`;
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
    const condensed = String(header.getBoundingClientRect().bottom <= utility.getBoundingClientRect().bottom + 2);
    if (root.dataset.headerCondensed !== condensed) root.dataset.headerCondensed = condensed;
  };
  const ensureControls = () => {
    if (document.querySelector('.sd-settings')) return;
    const el = document.createElement('div');
    el.className = 'sd-settings';
    el.innerHTML = `<button type="button" class="sd-settings__button" data-fx-open title="Tùy chỉnh giao diện" aria-label="Tùy chỉnh giao diện" aria-expanded="false" aria-controls="sd-settings-panel"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M4 17h16M8 4v6M16 14v6"/></svg></button><div class="sd-settings__panel" id="sd-settings-panel" role="dialog" aria-label="Tùy chỉnh giao diện" hidden><div class="sd-settings__head"><strong>Tùy chỉnh giao diện</strong><button type="button" data-fx-close aria-label="Đóng tùy chỉnh giao diện">×</button></div><div data-appearance-options></div><div class="sd-settings__options" role="radiogroup" aria-label="Chế độ hiệu ứng">${MODES.map(m => `<label><input type="radio" name="seasonal-mode" value="${m}" data-fx-mode><span>${MODE_LABEL[m]}</span></label>`).join('')}</div></div>`;
    document.body.append(el);
    const groups = [
      ['scheme','Giao diện',[['light','Sáng'],['dark','Tối'],['system','Hệ thống']]],
      ['season','Mùa trang trí',[['auto','Tự động'],['spring','Xuân'],['summer','Hạ'],['autumn','Thu'],['winter','Đông']]],
      ['accent','Màu chủ đạo',[['cet','CET Red'],['navy','Academic Navy'],['emerald','Emerald'],['blue','Royal Blue'],['plum','Plum'],['burgundy','Burgundy']]]
    ];
    el.querySelector('[data-appearance-options]').innerHTML = groups.map(([name,label,items]) => `<fieldset class="appearance-group"><legend>${label}</legend><div class="appearance-choices appearance-choices--${name}">${items.map(([value,text])=>`<label><input type="radio" name="appearance-${name}" data-appearance="${name}" value="${value}"><span>${name==='accent'?`<i class="appearance-swatch" data-swatch="${value}"></i>`:''}${text}</span></label>`).join('')}</div></fieldset>`).join('');
    const reset=document.createElement('button'); reset.type='button'; reset.className='appearance-reset'; reset.textContent='Khôi phục mặc định';reset.dataset.appearanceReset='';el.querySelector('.sd-settings__panel').append(reset);
    el.querySelector('.sd-settings__options').insertAdjacentHTML('beforebegin','<p class="appearance-label">Hiệu ứng</p>');
    el.querySelector('.sd-settings__options').insertAdjacentHTML('afterend','<p class="appearance-hint">Màu bổ sung là lựa chọn cá nhân. Logo CET giữ nguyên nhận diện.</p>');
  };
  const renderControls = () => {
    for (const input of $$('[data-fx-mode]')) input.checked = input.value === mode;
    const appearance=window.VinhUniAppearance?.get(); for(const input of $$('input[data-appearance]')) input.checked=appearance?.[input.dataset.appearance]===input.value;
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
    root.toggleAttribute('data-sd-paused',document.hidden);
    root.dataset.motion = canMove() ? 'on' : 'off';
    decorateLogos(); decorateArt(); renderStrips(); renderLabels(); renderControls();
    if (dev.panel) syncPanel();
  };

  // ---------- Điểm nhấn chuyển động (WAAPI, tự gỡ sau khi chạy) ----------
  const live = new Set();
  let introTimer = 0;
  const cancelAll = () => {
    clearTimeout(introTimer);
    clearTimeout(ledTimer);
    clearTimeout(timer);
    for (const animation of live) animation.cancel();
    live.clear();
    $$('.sd-fx').forEach(el => el.remove());
  };
  const play = (el, frames, opt) => {
    const a = el.animate(frames, Object.assign({fill: 'backwards', easing: 'cubic-bezier(.4,0,.2,1)'}, opt));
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

  const scope = document.querySelector('.app-header') ? 'app' : 'public';
  const visible = el => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight;
  };

  // One timer for the visible strand. Spread highlights over distinct sections.
  let ledTimer = 0;
  const scheduleLights = (first = false) => {
    clearTimeout(ledTimer);
    if (!canMove() || document.hidden || state.season !== 'winter') return;
    ledTimer = setTimeout(() => {
      const strand = $$('.sd-header-strip:not(:empty)').find(visible);
      if (strand && !busy()) {
        const bulbs = $$('.sd-bulb i', strand);
        const groups = scope === 'app' || bulbs.length < 25 ? 2 : 3;
        const dimAt = first || Math.random() < .55 ? -1 : Math.floor(rand(0,groups));
        const start = Math.floor(rand(0,groups));
        for (let i=0; i<groups; i++) {
          const zone = (i+start)%groups;
          const bulb = bulbs[Math.floor((zone+rand(.08,.92))*bulbs.length/groups)];
          if (!bulb) continue;
          const dim = i === dimAt;
          const timing = {duration:rand(2100,2450), delay:i*270, easing:'linear'};
          const rest = {opacity:1, transform:'scale(1)', easing:'ease-in-out'};
          const peak = {opacity:dim ? .26 : 1, transform:dim ? 'scale(.92)' : 'scale(1.17)', easing:'ease-in-out'};
          play(bulb,[rest,{...peak,offset:.4},{...peak,offset:.59},rest],timing);
          if (!dim) play(bulb.firstElementChild,
            [{opacity:0},{opacity:1,offset:.37},{opacity:1,offset:.6},{opacity:0}],timing);
        }
      }
      scheduleLights();
    }, first ? 450 : rand(3050,4150));
  };

  const drift = (host,season) => {
    const leaf = season === 'autumn';
    const count = season === 'spring' ? 2 : 1;
    const html = leaf ? A.parts.svg(A.parts.blade(2,18,-32,.53,A.parts.autumn[0]),'0 0 24 24','sd-falling-leaf')
      : season === 'winter' ? A.parts.svg(A.parts.flake(12,12,10,0,'var(--sd-ice)',1.4),'0 0 24 24','sd-ice')
      : season === 'summer' ? petal('#ff7547','#cb3b21',15) : petal('#ffbecb','#db627c',15);
    const size = leaf ? 25 : 17;
    for (let i=0; i<count; i++) {
      const distance = Math.min(50,host.clientWidth*rand(.16,.26))*(season === 'summer'?1:-1);
      const fx = mk(host,html,{left:(({spring:74,summer:19,autumn:74,winter:46}[season])+10*i)+'%',top:season==='summer'?'65%':'27%',width:size+'px',height:size+'px'});
      const point = (x,y,angle,opacity,offset) => ({
        transform:'translate('+distance*x+'px,'+y+'px) rotate('+angle+'deg)',opacity,offset,
        easing:'cubic-bezier(.34,.12,.52,.98)'
      });
      const frames = leaf ?
        [point(.3,0,-20,0,0),point(1,14,39,.96,.26),point(-.65,41,-35,1,.6),point(.5,65,107,0,1)] :
        [point(0,0,5,0,0),point(.46,-6,32,.92,.25),point(1.1,14,99,.85,.64),point(.73,season==='summer'?24:57,165,0,1)];
      play(fx,frames,{duration:leaf?4250:rand(2700,3550),delay:i*560+(season==='spring'?600:0),easing:'linear'});
    }
  };
  const flourish = host => {
    if (host.getAnimations({subtree:true}).length) return;
    const cap = host.querySelector('.sd-cap');
    const maple = host.querySelector('.sd-maple');
    const halo = host.querySelector('.sd-halo');
    const flowers = $$('.sd-flower',host);
    const ice = host.querySelector('.sd-flake');
    if (cap) {
      play(cap,[{transform:'none'},{transform:'rotate(-6deg)'},{transform:'rotate(2deg)'},{transform:'none'}],{duration:1650});
      play(cap.querySelector('.sd-pom'),[{transform:'none'},{transform:'translate(1px,-4px)'},{transform:'translate(-2px,2px)'},{transform:'none'}],{delay:180,duration:1500});
    } else if (maple) {
      play(maple,[{transform:'none'},{transform:'translate(-3px,-4px) rotate(20deg)'},{transform:'rotate(-10deg)'},{transform:'none'}],{duration:2100});
    } else if (halo) {
      play(halo,[{transform:'none'},{transform:'rotate(9deg)',opacity:.72},{transform:'none'}],{duration:2100});
    } else if (flowers.length) {
      flowers.forEach((flower,i)=>play(flower,[
        {transform:'scale(1)'},{transform:'scale(1.2) rotate(14deg)'},{transform:'scale(1)'}
      ],{delay:i*180,duration:1600}));
    } else if (ice) {
      play(ice,[{opacity:1,transform:'none'},{opacity:.52,transform:'rotate(-32deg)'},{opacity:1,transform:'none'}],{duration:2400});
    } else {
      play(host.querySelector('svg'),[{transform:'none'},{transform:'translateY(-4px) rotate(-7deg)'},{transform:'none'}],{duration:1800});
    }
  };

  // A breeze starts in a different blossom each time, then releases a pair of petals.
  const breeze = (garden, welcome) => {
    const flowers = $$('.sd-flower',garden);
    if (!flowers.length) return;
    const start = welcome ? 1 : Math.floor(Math.random()*flowers.length);
    const count = welcome ? 4 : 3;
    for (let i=0; i<count; i++) {
      const flower = flowers[(start+i)%flowers.length];
      play(flower,[
        {transform:welcome?'scale(.25) rotate(-18deg)':'none',opacity:welcome ? .3 : 1},
        {transform:'scale(1.13) rotate(11deg)',opacity:1},
        {transform:'scale(.96) rotate(-6deg)'},
        {transform:'none'}
      ],{duration:welcome?1850:2850,delay:i*310});
    }
  };
  let beat = 0;
  const runEgg = welcome => {
    if (!canMove() || document.hidden) return false;
    const garden = document.querySelector('.sd-garden');
    const badge = document.querySelector('.sd-badge');
    const season = state.season;
    if (!welcome) beat++;
    if (badge && visible(badge) && (welcome || scope==='app' || beat%2===0)) flourish(badge);
    if (garden && visible(garden)) {
      if (season === 'spring') {
        breeze(garden,welcome);
        if (!welcome) drift(garden,season);
      } else if (season === 'summer') {
        play(garden.querySelector('.sd-rays'),[
          {opacity:welcome ? .4 : 1,transform:'none'},
          {opacity:.57,transform:'rotate(-6deg) scale(.9)'},
          {opacity:1,transform:'rotate(5deg) scale(1.1)'},
          {opacity:1,transform:'none'}
        ],{duration:4250});
        drift(garden,season);
      } else if (season === 'winter') {
        const crystals = $$('.sd-flake',garden);
        const ice = crystals[beat%crystals.length];
        play(ice,[{transform:'none'},{transform:'rotate(60deg)',opacity:.55},{transform:'rotate(120deg)',opacity:1}],{duration:3200});
        if (!welcome && beat%2) drift(garden,season);
      } else drift(garden,season);
      return true;
    }
    const accent = $$('.sd-motif').find(visible);
    if (accent) flourish(accent);
    return Boolean(accent || badge);
  };

  document.addEventListener('pointerover',event=>{
    if (!canMove() || document.hidden) return;
    const target = event.target.closest('.logo-wrap,.public-footer__brand');
    if (!target || target.contains(event.relatedTarget)) return;
    const art = target.querySelector('.sd-badge') || target.closest('.public-footer')?.querySelector('.sd-motif');
    if (art && !art.getAnimations({subtree:true}).length) flourish(art);
  });

  // ---------- Lịch xuất hiện ----------
  let timer = 0;
  const busy = () => {
    const el = document.activeElement;
    if (el && !el.closest('.sd-settings') && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable)) return true;
    for (const m of $$('dialog[open], [role="dialog"], [aria-modal="true"], .fixed.inset-0')) {
      if (m.closest('.sd-dev')) continue;
      const cs = getComputedStyle(m);
      if (cs.display !== 'none' && cs.visibility !== 'hidden' && m.getClientRects().length && m.offsetWidth > innerWidth * .5 && m.offsetHeight > innerHeight * .5 && !m.classList.contains('hidden')) return true;
    }
    return false;
  };
  const schedule = () => {
    scheduleLights(true);
    scheduleAmbient();
  };
  const scheduleAmbient = () => {
    clearTimeout(timer);
    if (!canMove() || document.hidden) return;
    timer = setTimeout(() => {
      if (!busy()) runEgg(false);
      scheduleAmbient();
    },scope === 'app' ? rand(11500,17000) : rand(5300,8100));
  };
  const intro = () => {
    if (!canMove() || document.hidden) return;
    const key = 'vinhuni_deco_intro:' + scope + ':' + state.theme;
    try { if (sessionStorage.getItem(key)) return; } catch (_) {}
    introTimer = setTimeout(() => {
      if (busy() || !runEgg(true)) return;
      try { sessionStorage.setItem(key, '1'); } catch (_) {}
    }, 350);
  };
  const refresh = (preview = false) => {
    const previous = state.season;
    cancelAll();
    renderAll();
    if (previous !== state.season) beat = 0;
    if (preview && previous !== state.season) runEgg(true);
    schedule();
  };

  // ---------- Đổi chế độ ----------
  const setMode = m => {
    mode = m;
    try { localStorage.setItem('vinhuni_fx_mode', m); localStorage.setItem('vinhuni_effects', m === 'off' ? 'off' : 'on'); } catch (_) {}
    refresh();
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
    } else if (e.target.closest('[data-appearance-reset]')) { window.VinhUniAppearance?.reset(); setMode('auto'); }
    else if (e.target.closest('[data-fx-close]')) { closeControls(); document.querySelector('[data-fx-open]')?.focus(); }
    else if (!e.target.closest('.sd-settings')) closeControls();
  });
  document.addEventListener('change', e => { if (e.target.matches('[data-fx-mode]')) setMode(e.target.value); if(e.target.matches('input[data-appearance]'))window.VinhUniAppearance?.set(e.target.dataset.appearance,e.target.value); });
  document.addEventListener('keydown', e => { if(e.key==='Tab'){ const panel=document.querySelector('.sd-settings__panel');if(panel&&!panel.hidden){const controls=[...panel.querySelectorAll('button,input')].filter(x=>!x.disabled);const first=controls[0],last=controls[controls.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}} if (e.key === 'Escape' && !document.querySelector('.sd-settings__panel')?.hidden) { closeControls(); document.querySelector('[data-fx-open]')?.focus(); } });
  document.addEventListener('visibilitychange', () => {
    root.toggleAttribute('data-sd-paused',document.hidden);
    if (document.hidden) cancelAll();
    else { dayCheck(); schedule(); }
  });
  reducedQuery.addEventListener?.('change', () => { refresh(); });
  let resizeT = 0;
  window.addEventListener('resize', () => { clearTimeout(resizeT); resizeT = setTimeout(() => { const m = canMove() ? 'on' : 'off'; if (m !== root.dataset.motion) { refresh(); } else renderStrips(); updatePublicHeader(); }, 200); });
  window.addEventListener('scroll', updatePublicHeader, {passive: true});

  window.addEventListener('appearancechange', () => { refresh(true); });
  window.addEventListener('storage', e => { if(e.key==='vinhuni_fx_mode'){ mode=MODES.includes(e.newValue)?e.newValue:'auto';refresh();} });

  // ---------- Tự cập nhật khi sang ngày mới (múi giờ Việt Nam) ----------
  let dayTimer = 0, lastDay = null;
  const dayCheck = () => {
    if (dev.date) return;
    const n = realToday().n;
    if (lastDay !== null && n !== lastDay) { refresh(); }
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
      window.__saveDev(); refresh(true);
    });
    panel.addEventListener('click', e => {
      const a = e.target.dataset.a; if (!a) return;
      if (a === 'egg') { cancelAll(); runEgg(true); schedule(); }
      if (a === 'reset') { dev = {panel: true}; window.__saveDev(); refresh(true); }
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
    intro(); schedule();
  };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', init) : init();
})();
