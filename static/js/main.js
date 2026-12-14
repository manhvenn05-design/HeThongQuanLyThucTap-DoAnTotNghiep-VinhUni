(() => {
  'use strict';
  const timezone = 'Asia/Ho_Chi_Minh';
  const clocks = [document.getElementById('vnClock'), document.getElementById('vnClockMobile')].filter(Boolean);
  const clockFormat = new Intl.DateTimeFormat('vi-VN', {timeZone: timezone, weekday:'long', day:'2-digit', month:'2-digit', year:'numeric', hour:'2-digit', minute:'2-digit', second:'2-digit', hourCycle:'h23'});
  const updateClock = () => {if (clocks.length) {const p = Object.fromEntries(clockFormat.formatToParts(new Date()).filter(x => x.type !== 'literal').map(x => [x.type,x.value]));const weekday=p.weekday.charAt(0).toUpperCase()+p.weekday.slice(1);for(const clock of clocks){clock.textContent=`${weekday}, ${p.day}/${p.month}/${p.year} — ${p.hour}:${p.minute}:${p.second}`;clock.dateTime = new Date().toISOString();}}};
  updateClock();
  if (clocks.length) setInterval(updateClock, 1000);

  // Hiệu ứng theo mùa/ngày lễ do seasonal.js quản lý (chỉ trong các vùng trang trí được quy hoạch).

  const mobileButton = document.getElementById('mobileMenuButton');
  const closeMobile = () => {document.body.classList.remove('mobile-nav-open');mobileButton?.setAttribute('aria-expanded','false');};
  mobileButton?.addEventListener('click', () => {const open = document.body.classList.toggle('mobile-nav-open');mobileButton.setAttribute('aria-expanded', String(open));});
  document.getElementById('sidebarBackdrop')?.addEventListener('click', closeMobile);
  document.addEventListener('keydown', event => {if(event.key === 'Escape') closeMobile();});

  const weather = [document.getElementById('vinhWeather'), document.getElementById('vinhWeatherMobile')].filter(Boolean);
  const weatherText = code => code === 0 ? 'Quang đãng' : code <= 3 ? 'Ít mây' : code <= 48 ? 'Sương mù' : code <= 67 ? 'Mưa' : code <= 77 ? 'Tuyết' : code <= 82 ? 'Mưa rào' : code <= 86 ? 'Tuyết rào' : code <= 99 ? 'Dông' : 'Không rõ';
  const renderWeather = data => {if(Number.isFinite(data.temperature) && Number.isFinite(data.code)) for(const widget of weather) widget.textContent = `Vinh · ${Math.round(data.temperature)}°C · ${weatherText(data.code)}`;};
  const updateWeather = () => {
    if (!weather.length || document.hidden) return;
    try {const cached = JSON.parse(localStorage.getItem('vinhuni_weather') || 'null');if(cached && Date.now()-cached.saved < 15*60*1000) {renderWeather(cached);return;}} catch(_) {}
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    fetch('https://api.open-meteo.com/v1/forecast?latitude=18.68&longitude=105.68&current=temperature_2m,weather_code&timezone=Asia%2FHo_Chi_Minh',{signal:controller.signal})
      .then(response => {if(!response.ok) throw Error('weather unavailable');return response.json();})
      .then(result => {const data={temperature:result.current?.temperature_2m,code:result.current?.weather_code,saved:Date.now()};renderWeather(data);try{localStorage.setItem('vinhuni_weather',JSON.stringify(data));}catch(_){}})
      .catch(() => {for(const widget of weather) widget.textContent='Thời tiết Vinh: chưa có dữ liệu';})
      .finally(() => clearTimeout(timeout));
  };
  updateWeather();
  if (weather.length) {setInterval(updateWeather, 15*60*1000);document.addEventListener('visibilitychange', () => {if(!document.hidden) updateWeather();});}
})();
