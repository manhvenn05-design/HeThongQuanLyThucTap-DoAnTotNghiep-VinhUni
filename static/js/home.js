(() => {
  'use strict';
  const slides = [...document.querySelectorAll('.hero-slide')];
  const dots = [...document.querySelectorAll('.slide-dots button')];
  const hero = document.querySelector('.hero');
  let current = 0;
  let timer;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, i) => slide.classList.toggle('is-active', i === current));
    dots.forEach((dot, i) => {
      dot.classList.toggle('is-active', i === current);
      if (i === current) dot.setAttribute('aria-current', 'true');
      else dot.removeAttribute('aria-current');
    });
  }
  function stop() { window.clearInterval(timer); }
  function start() { if (!reducedMotion && slides.length > 1 && !document.hidden) timer = window.setInterval(() => show(current + 1), 6000); }
  document.querySelector('.slide-prev')?.addEventListener('click', () => { stop(); show(current - 1); start(); });
  document.querySelector('.slide-next')?.addEventListener('click', () => { stop(); show(current + 1); start(); });
  dots.forEach((dot, i) => dot.addEventListener('click', () => { stop(); show(i); start(); }));
  hero?.addEventListener('mouseenter', stop);
  hero?.addEventListener('mouseleave', () => { stop(); start(); });
  document.addEventListener('visibilitychange', () => { stop(); start(); });
  start();

  const menuButton = document.querySelector('.nav-toggle');
  const menu = document.querySelector('.nav-links');
  function closeMenu() { menu?.classList.remove('is-open'); menuButton?.setAttribute('aria-expanded', 'false'); }
  menuButton?.addEventListener('click', () => {
    const open = menu?.classList.toggle('is-open');
    menuButton.setAttribute('aria-expanded', String(Boolean(open)));
  });
  menu?.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });

  const Calendar = window.VinhUniCalendar;
  const timezone = Calendar?.TIMEZONE || 'Asia/Ho_Chi_Minh';
  const clock = document.getElementById('publicClock');
  function updateClock() {
    if (!clock) return;
    clock.textContent = new Intl.DateTimeFormat('vi-VN', {
      timeZone: timezone, weekday: 'long', day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
    }).format(new Date());
    clock.dateTime = new Date().toISOString();
  }
  updateClock();
  if (clock) window.setInterval(updateClock, 1000);

  const calendar = document.getElementById('publicCalendar');
  const calendarTitle = document.getElementById('calendarTitle');
  const calendarSelected = document.getElementById('calendarSelected');
  let today = Calendar?.todayVN();
  let calendarYear = today?.y;
  let calendarMonth = today?.m;
  const tooltip = calendar ? document.createElement('div') : null;
  let tooltipButton = null;
  let tooltipMode = null;
  let tooltipTimer = 0;
  if (tooltip) {
    tooltip.id = 'calendarEventTooltip';
    tooltip.className = 'calendar-event-tooltip';
    tooltip.setAttribute('role', 'tooltip');
    tooltip.hidden = true;
    document.body.append(tooltip);
  }
  function positionTooltip() {
    if (!tooltipButton || !tooltip || tooltip.hidden) return;
    const rect = tooltipButton.getBoundingClientRect();
    const width = tooltip.offsetWidth;
    const height = tooltip.offsetHeight;
    const left = Math.max(8, Math.min(window.innerWidth - width - 8, rect.left + rect.width / 2 - width / 2));
    let top = rect.bottom + 8;
    if (top + height > window.innerHeight - 8) top = rect.top - height - 8;
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${Math.max(8, top)}px`;
  }
  function hideTooltip(immediate = false) {
    if (!tooltip) return;
    window.clearTimeout(tooltipTimer);
    tooltipButton?.removeAttribute('aria-describedby');
    tooltipButton = null;
    tooltipMode = null;
    tooltip.classList.remove('is-visible');
    if (immediate) tooltip.hidden = true;
    else tooltipTimer = window.setTimeout(() => { if (!tooltipButton) tooltip.hidden = true; }, 150);
  }
  function showTooltip(button, events, mode) {
    if (!tooltip || !events.length) return;
    if (tooltipButton === button && mode === 'focus' && (tooltipMode === 'mouse' || tooltipMode === 'touch')) return;
    window.clearTimeout(tooltipTimer);
    tooltipButton?.removeAttribute('aria-describedby');
    tooltipButton = button;
    tooltipMode = mode;
    const heading = document.createElement('strong');
    heading.textContent = `${String(Number(button.dataset.day)).padStart(2, '0')}/${String(calendarMonth).padStart(2, '0')}/${calendarYear}`;
    const list = document.createElement('ul');
    for (const event of events) {
      const item = document.createElement('li');
      item.textContent = event.name;
      list.append(item);
    }
    tooltip.replaceChildren(heading, list);
    tooltip.hidden = false;
    positionTooltip();
    button.setAttribute('aria-describedby', tooltip.id);
    window.requestAnimationFrame(() => { if (tooltipButton === button) tooltip.classList.add('is-visible'); });
  }
  document.addEventListener('pointerdown', event => {
    if (tooltipButton && !tooltipButton.contains(event.target)) hideTooltip();
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') hideTooltip(); });
  window.addEventListener('scroll', () => hideTooltip(true), {passive: true});
  window.addEventListener('resize', positionTooltip);
  function renderCalendar() {
    if (!calendar || !calendarTitle || !Calendar) return;
    hideTooltip(true);
    calendarTitle.textContent = `Tháng ${calendarMonth} / ${calendarYear}`;
    calendar.replaceChildren();
    const eventsByDay = Calendar.eventsInMonth(calendarYear, calendarMonth);
    for (const day of ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']) {
      const label = document.createElement('span'); label.className = 'calendar-weekday'; label.textContent = day; calendar.append(label);
    }
    const first = (new Date(calendarYear, calendarMonth - 1, 1).getDay() + 6) % 7;
    const count = new Date(calendarYear, calendarMonth, 0).getDate();
    for (let i = 0; i < first; i++) calendar.append(document.createElement('span'));
    for (let day = 1; day <= count; day++) {
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'calendar-date'; button.textContent = String(day);
      button.dataset.day = String(day);
      const events = eventsByDay.get(Calendar.dayNum(calendarYear, calendarMonth, day)) || [];
      button.setAttribute('aria-label', `${day}/${calendarMonth}/${calendarYear}${events.length ? ` – ${events.map(event => event.name).join(', ')}` : ''}`);
      if (events.length) {
        button.dataset.eventCategory = events[0].category || 'cultural';
        const mark = document.createElement('span'); mark.className = 'calendar-date__mark'; mark.setAttribute('aria-hidden', 'true');
        button.append(mark);
        button.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse' || event.pointerType === 'pen') showTooltip(button, events, 'mouse'); });
        button.addEventListener('pointerleave', event => { if (event.pointerType === 'mouse' || event.pointerType === 'pen') hideTooltip(); });
        button.addEventListener('pointerdown', event => { if (event.pointerType === 'touch') showTooltip(button, events, 'touch'); });
        button.addEventListener('focus', () => showTooltip(button, events, 'focus'));
        button.addEventListener('blur', () => { if (tooltipButton === button && tooltipMode !== 'touch') hideTooltip(); });
      }
      if (day === today.d && calendarMonth === today.m && calendarYear === today.y) {
        button.classList.add('is-today'); button.setAttribute('aria-current', 'date');
      }
      button.addEventListener('click', () => {
        calendar.querySelectorAll('.is-selected').forEach(item => item.classList.remove('is-selected'));
        button.classList.add('is-selected');
        calendarSelected.textContent = `Đã chọn ngày ${day}/${calendarMonth}/${calendarYear}${events.length ? ` · ${events.map(event => event.name).join('; ')}` : ''}.`;
      });
      calendar.append(button);
    }
    if (calendarSelected) calendarSelected.textContent = calendarMonth === today.m && calendarYear === today.y
      ? `Hôm nay: ${today.d}/${today.m}/${today.y} · Giờ Việt Nam.` : 'Chọn một ngày trên lịch.';
  }
  document.getElementById('calendarPrev')?.addEventListener('click', () => {
    calendarMonth--; if (calendarMonth < 1) { calendarMonth = 12; calendarYear--; } renderCalendar();
  });
  document.getElementById('calendarNext')?.addEventListener('click', () => {
    calendarMonth++; if (calendarMonth > 12) { calendarMonth = 1; calendarYear++; } renderCalendar();
  });
  renderCalendar();
  if (calendar && Calendar) window.setInterval(() => {
    const current = Calendar.todayVN();
    if (current.n !== today.n) { today = current; renderCalendar(); }
  }, 60000);

  const headerWeather = document.getElementById('publicWeather');
  const weatherNowTemp = document.getElementById('weatherNowTemp');
  const weatherNowLabel = document.getElementById('weatherNowLabel');
  const weatherUpdated = document.getElementById('weatherUpdated');
  const forecast = document.getElementById('weatherForecast');
  const weatherLabel = code => code === 0 ? 'Quang đãng' : code <= 3 ? 'Ít mây' : code <= 48 ? 'Sương mù'
    : code <= 67 ? 'Có mưa' : code <= 77 ? 'Có tuyết' : code <= 82 ? 'Mưa rào'
    : code <= 86 ? 'Mưa tuyết' : code <= 99 ? 'Có dông' : 'Chưa rõ';
  const weatherIcon = code => code === 0 ? '☀' : code <= 3 ? '☁' : code <= 48 ? '≋'
    : code <= 82 ? '☂' : code <= 99 ? '☈' : '◌';
  function renderWeather(data) {
    const current = data?.current;
    if (!Number.isFinite(current?.temperature_2m)) throw new Error('Missing weather');
    const label = weatherLabel(current.weather_code);
    const temp = `${Math.round(current.temperature_2m)}°C`;
    if (headerWeather) headerWeather.textContent = `Vinh · ${temp} · ${label}`;
    if (weatherNowTemp) weatherNowTemp.textContent = temp;
    if (weatherNowLabel) weatherNowLabel.textContent = label;
    if (weatherUpdated) weatherUpdated.textContent = 'Cập nhật từ Open-Meteo · giờ Việt Nam';
    if (forecast && data.daily) {
      forecast.replaceChildren();
      data.daily.time.slice(0, 4).forEach((dateText, i) => {
        const date = new Date(`${dateText}T12:00:00`);
        const day = new Intl.DateTimeFormat('vi-VN', { weekday: 'short', day: '2-digit', month: '2-digit' }).format(date);
        const code = data.daily.weather_code[i];
        const card = document.createElement('div'); card.className = 'weather-day';
        const title = document.createElement('strong'); title.textContent = day;
        const icon = document.createElement('span'); icon.textContent = weatherIcon(code); icon.setAttribute('aria-hidden', 'true');
        const condition = document.createElement('small'); condition.textContent = weatherLabel(code);
        const range = document.createElement('b'); range.textContent = `${Math.round(data.daily.temperature_2m_min[i])}–${Math.round(data.daily.temperature_2m_max[i])}°`;
        card.append(title, icon, condition, range); forecast.append(card);
      });
    }
  }
  async function updateWeather() {
    if (!headerWeather && !forecast) return;
    try {
      const cached = JSON.parse(localStorage.getItem('vinhuni_public_weather') || 'null');
      if (cached && Date.now() - cached.saved < 15 * 60 * 1000) { renderWeather(cached.data); return; }
    } catch (_) { /* Storage can be disabled. */ }
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    try {
      const url = 'https://api.open-meteo.com/v1/forecast?latitude=18.68&longitude=105.68&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=Asia%2FHo_Chi_Minh&forecast_days=4';
      const response = await fetch(url, { signal: controller.signal });
      if (!response.ok) throw new Error('Weather unavailable');
      const data = await response.json(); renderWeather(data);
      try { localStorage.setItem('vinhuni_public_weather', JSON.stringify({ saved: Date.now(), data })); } catch (_) { /* Storage can be disabled. */ }
    } catch (_) {
      if (headerWeather) headerWeather.textContent = 'Thời tiết Vinh: chưa có dữ liệu';
      if (weatherNowLabel) weatherNowLabel.textContent = 'Chưa tải được dự báo';
      if (forecast) forecast.textContent = 'Dự báo tạm thời chưa khả dụng. Vui lòng thử lại sau.';
    } finally { window.clearTimeout(timeout); }
  }
  updateWeather();
  if (headerWeather || forecast) window.setInterval(() => { if (!document.hidden) updateWeather(); }, 15 * 60 * 1000);
})();
