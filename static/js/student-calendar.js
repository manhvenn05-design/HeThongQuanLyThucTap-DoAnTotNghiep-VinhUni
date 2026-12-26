(() => {
  const root = document.querySelector('.student-calendar');
  if (!root) return;
  const grid = document.getElementById('studentCalendarGrid');
  const title = document.getElementById('studentCalendarTitle');
  const selectedTitle = document.getElementById('studentCalendarSelectedTitle');
  const selected = document.getElementById('studentCalendarSelected');
  const upcoming = document.getElementById('studentCalendarUpcoming');
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Ho_Chi_Minh', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const datePart = key => Number(parts.find(part => part.type === key).value);
  const today = { year: datePart('year'), month: datePart('month'), day: datePart('day') };
  const keyOf = (year, month, day) => `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
  const todayKey = keyOf(today.year, today.month, today.day);
  const events = [...document.querySelectorAll('#studentCalendarData [data-date]')].map(node => ({...node.dataset})).sort((a, b) => a.date.localeCompare(b.date) || a.time.localeCompare(b.time));
  const byDate = new Map();
  events.forEach(event => byDate.set(event.date, [...(byDate.get(event.date) || []), event]));
  let year = today.year;
  let month = today.month;
  let selectedKey = todayKey;
  const dateLabel = key => { const [y, m, d] = key.split('-'); return `${d}/${m}/${y}`; };
  const kind = event => event.type === 'CHOT_DE_TAI' ? 'Chốt đề tài' : event.type === 'NOP_TIEN_DO' ? 'Nộp minh chứng tiến độ' : 'Nộp báo cáo cuối';
  const empty = text => { const p = document.createElement('p'); p.className = 'student-calendar__empty'; p.textContent = text; return p; };

  function showDay(key) {
    selectedKey = key;
    selectedTitle.textContent = `Ngày ${dateLabel(key)}`;
    selected.replaceChildren();
    grid.querySelectorAll('.student-calendar__day').forEach(button => {
      const active = button.dataset.date === key;
      button.classList.toggle('is-selected', active);
      button.setAttribute('aria-pressed', String(active));
    });
    const dayEvents = byDate.get(key) || [];
    if (!dayEvents.length) {
      selected.append(empty(events.length ? 'Ngày này không có mốc thực tập.' : 'Chưa có lịch thực tập cho hồ sơ của bạn. Khi có đợt và mốc thời gian, các hạn sẽ hiện ở đây.'));
      return;
    }
    dayEvents.forEach(event => {
      const card = document.createElement('article'); card.className = 'student-calendar__event';
      if (event.date < todayKey) card.classList.add('is-past');
      const heading = document.createElement('strong'); heading.textContent = event.title;
      const detail = document.createElement('p'); detail.textContent = `${kind(event)} · Hạn ${dateLabel(event.date)} lúc ${event.time}${event.opens ? ` · Mở từ ${event.opens}` : ''}`;
      const link = document.createElement('a'); link.href = event.href; link.textContent = 'Xem mục liên quan →';
      card.append(heading, detail, link); selected.append(card);
    });
  }

  function renderMonth() {
    title.textContent = `Tháng ${month} / ${year}`;
    grid.replaceChildren();
    ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].forEach(name => { const span = document.createElement('span'); span.className = 'student-calendar__weekday'; span.textContent = name; grid.append(span); });
    const offset = (new Date(Date.UTC(year, month - 1, 1)).getUTCDay() + 6) % 7;
    for (let i = 0; i < offset; i++) { const blank = document.createElement('span'); blank.className = 'student-calendar__blank'; grid.append(blank); }
    const count = new Date(Date.UTC(year, month, 0)).getUTCDate();
    for (let day = 1; day <= count; day++) {
      const key = keyOf(year, month, day); const dayEvents = byDate.get(key) || [];
      const button = document.createElement('button'); button.type = 'button'; button.className = 'student-calendar__day'; button.dataset.date = key; button.textContent = day;
      button.classList.toggle('is-today', key === todayKey); button.classList.toggle('has-event', dayEvents.length > 0);
      button.setAttribute('aria-label', `${dateLabel(key)}${dayEvents.length ? `, ${dayEvents.map(event => event.title).join(', ')}` : ''}`);
      button.addEventListener('click', () => showDay(key)); grid.append(button);
    }
    showDay(selectedKey);
  }

  function shiftMonth(amount) {
    const next = new Date(Date.UTC(year, month - 1 + amount, 1));
    year = next.getUTCFullYear(); month = next.getUTCMonth() + 1;
    selectedKey = keyOf(year, month, 1);
    renderMonth();
  }
  document.getElementById('studentCalendarPrev').addEventListener('click', () => shiftMonth(-1));
  document.getElementById('studentCalendarNext').addEventListener('click', () => shiftMonth(1));
  document.getElementById('studentCalendarToday').addEventListener('click', () => { year = today.year; month = today.month; selectedKey = todayKey; renderMonth(); });
  const nextEvents = events.filter(event => event.date >= todayKey).slice(0, 3);
  if (!nextEvents.length) upcoming.append(empty(events.length ? 'Không còn hạn nào sắp tới.' : 'Chưa có mốc nào được giao.'));
  else nextEvents.forEach(event => {
    const link = document.createElement('a'); link.href = event.href;
    const name = document.createElement('span'); name.textContent = event.title;
    const time = document.createElement('time'); time.dateTime = event.date; time.textContent = dateLabel(event.date);
    link.append(name, time); upcoming.append(link);
  });
  renderMonth();
})();
