/*
 * Seasonal core — nguồn cấu hình duy nhất cho mùa, ngày lễ, countdown và chủ đề trang trí.
 * Thuần tính toán (không chạm DOM, không gọi mạng) nên chạy được cả trong Node để kiểm thử.
 * Âm lịch: thuật toán Hồ Ngọc Đức (múi giờ UTC+7), đã đối chiếu với ngày Tết các năm 2025–2028.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.VinhUniCalendar = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const TZ = 7;
  const TIMEZONE = 'Asia/Ho_Chi_Minh';
  const INT = Math.floor;

  // ---------- Âm lịch ----------
  function jdFromDate(dd, mm, yy) {
    const a = INT((14 - mm) / 12), y = yy + 4800 - a, m = mm + 12 * a - 3;
    let jd = dd + INT((153 * m + 2) / 5) + 365 * y + INT(y / 4) - INT(y / 100) + INT(y / 400) - 32045;
    if (jd < 2299161) jd = dd + INT((153 * m + 2) / 5) + 365 * y + INT(y / 4) - 32083;
    return jd;
  }
  function jdToDate(jd) {
    let a, b, c;
    if (jd > 2299160) { a = jd + 32044; b = INT((4 * a + 3) / 146097); c = a - INT((b * 146097) / 4); }
    else { b = 0; c = jd + 32082; }
    const d = INT((4 * c + 3) / 1461), e = c - INT((1461 * d) / 4), m = INT((5 * e + 2) / 153);
    return [e - INT((153 * m + 2) / 5) + 1, m + 3 - 12 * INT(m / 10), b * 100 + d - 4800 + INT(m / 10)];
  }
  function newMoon(k) {
    const T = k / 1236.85, T2 = T * T, T3 = T2 * T, dr = Math.PI / 180;
    let Jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3;
    Jd1 += 0.00033 * Math.sin((166.56 + 132.87 * T - 0.009173 * T2) * dr);
    const M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3;
    const Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3;
    const F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3;
    let C1 = (0.1734 - 0.000393 * T) * Math.sin(M * dr) + 0.0021 * Math.sin(2 * dr * M);
    C1 -= 0.4068 * Math.sin(Mpr * dr) - 0.0161 * Math.sin(dr * 2 * Mpr);
    C1 -= 0.0004 * Math.sin(dr * 3 * Mpr);
    C1 += 0.0104 * Math.sin(dr * 2 * F) - 0.0051 * Math.sin(dr * (M + Mpr));
    C1 -= 0.0074 * Math.sin(dr * (M - Mpr)) - 0.0004 * Math.sin(dr * (2 * F + M));
    C1 -= 0.0004 * Math.sin(dr * (2 * F - M)) + 0.0006 * Math.sin(dr * (2 * F + Mpr));
    C1 += 0.0010 * Math.sin(dr * (2 * F - Mpr)) + 0.0005 * Math.sin(dr * (2 * Mpr + M));
    const dt = T < -11 ? 0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
      : -0.000278 + 0.000265 * T + 0.000262 * T2;
    return Jd1 + C1 - dt;
  }
  function sunLongitude(jdn) {
    const T = (jdn - 2451545.0) / 36525, T2 = T * T, dr = Math.PI / 180;
    const M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2;
    const L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2;
    let DL = (1.914600 - 0.004817 * T - 0.000014 * T2) * Math.sin(dr * M);
    DL += (0.019993 - 0.000101 * T) * Math.sin(dr * 2 * M) + 0.000290 * Math.sin(dr * 3 * M);
    let L = (L0 + DL) * dr;
    L -= Math.PI * 2 * INT(L / (Math.PI * 2));
    return L;
  }
  const getSunLongitude = (dayNumber, tz) => INT(sunLongitude(dayNumber - 0.5 - tz / 24.0) / Math.PI * 6);
  const getNewMoonDay = (k, tz) => INT(newMoon(k) + 0.5 + tz / 24.0);
  function getLunarMonth11(yy, tz) {
    const off = jdFromDate(31, 12, yy) - 2415021;
    const k = INT(off / 29.530588853);
    let nm = getNewMoonDay(k, tz);
    if (getSunLongitude(nm, tz) >= 9) nm = getNewMoonDay(k - 1, tz);
    return nm;
  }
  function getLeapMonthOffset(a11, tz) {
    const k = INT((a11 - 2415021.076998695) / 29.530588853 + 0.5);
    let last = 0, i = 1, arc = getSunLongitude(getNewMoonDay(k + i, tz), tz);
    do { last = arc; i++; arc = getSunLongitude(getNewMoonDay(k + i, tz), tz); } while (arc !== last && i < 14);
    return i - 1;
  }
  function convertLunar2Solar(ld, lm, ly, leap, tz) {
    tz = tz === undefined ? TZ : tz; leap = leap || 0;
    let a11, b11;
    if (lm < 11) { a11 = getLunarMonth11(ly - 1, tz); b11 = getLunarMonth11(ly, tz); }
    else { a11 = getLunarMonth11(ly, tz); b11 = getLunarMonth11(ly + 1, tz); }
    const k = INT(0.5 + (a11 - 2415021.076998695) / 29.530588853);
    let off = lm - 11;
    if (off < 0) off += 12;
    if (b11 - a11 > 365) {
      const leapOff = getLeapMonthOffset(a11, tz);
      let leapMonth = leapOff - 2;
      if (leapMonth < 0) leapMonth += 12;
      if (leap !== 0 && lm !== leapMonth) return null;
      if (leap !== 0 || off >= leapOff) off += 1;
    }
    return jdToDate(getNewMoonDay(k + off, tz) + ld - 1);
  }
  function convertSolar2Lunar(dd, mm, yy, tz) {
    tz = tz === undefined ? TZ : tz;
    const dayNumber = jdFromDate(dd, mm, yy);
    const k = INT((dayNumber - 2415021.076998695) / 29.530588853);
    let monthStart = getNewMoonDay(k + 1, tz);
    if (monthStart > dayNumber) monthStart = getNewMoonDay(k, tz);
    let a11 = getLunarMonth11(yy, tz), b11 = a11, lunarYear;
    if (a11 >= monthStart) { lunarYear = yy; a11 = getLunarMonth11(yy - 1, tz); }
    else { lunarYear = yy + 1; b11 = getLunarMonth11(yy + 1, tz); }
    const lunarDay = dayNumber - monthStart + 1;
    const diff = INT((monthStart - a11) / 29);
    let lunarLeap = 0, lunarMonth = diff + 11;
    if (b11 - a11 > 365) {
      const leapDiff = getLeapMonthOffset(a11, tz);
      if (diff >= leapDiff) { lunarMonth = diff + 10; if (diff === leapDiff) lunarLeap = 1; }
    }
    if (lunarMonth > 12) lunarMonth -= 12;
    if (lunarMonth >= 11 && diff < 4) lunarYear -= 1;
    return [lunarDay, lunarMonth, lunarYear, lunarLeap];
  }

  // ---------- Ngày theo lịch (số nguyên) ----------
  const dayNum = (y, m, d) => Math.floor(Date.UTC(y, m - 1, d) / 86400000);
  const fromDayNum = n => { const t = new Date(n * 86400000); return {y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate()}; };
  const fmtParts = typeof Intl !== 'undefined' ? new Intl.DateTimeFormat('en-US', {timeZone: TIMEZONE, year: 'numeric', month: 'numeric', day: 'numeric'}) : null;
  function todayVN(now) {
    now = now || new Date();
    const p = {};
    for (const x of fmtParts.formatToParts(now)) if (x.type !== 'literal') p[x.type] = Number(x.value);
    return {y: p.year, m: p.month, d: p.day, n: dayNum(p.year, p.month, p.day)};
  }
  const dayOf = (y, m, d) => ({y, m, d, n: dayNum(y, m, d)});
  const WEEKDAYS = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
  const pad = n => String(n).padStart(2, '0');
  const formatDate = n => { const t = fromDayNum(n); return `${WEEKDAYS[new Date(n * 86400000).getUTCDay()]}, ${pad(t.d)}/${pad(t.m)}/${t.y}`; };

  // ---------- Mùa (quy ước giao diện, không phải dự báo khí hậu) ----------
  const seasonOfMonth = m => (m >= 2 && m <= 4 ? 'spring' : m >= 5 && m <= 7 ? 'summer' : m >= 8 && m <= 10 ? 'autumn' : 'winter');

  // ---------- Danh sách sự kiện: nguồn dùng chung cho countdown + trang trí ----------
  // type: solar|lunar · priority: 2 = cao, 1 = thường · len: số ngày diễn ra
  // theme: chủ đề trang trí (chỉ một số ngày có) · pre/post: số ngày trang trí trước/sau ngày chính
  const EVENTS = [
    {id: 'tet-duong', name: 'Tết Dương lịch', type: 'solar', m: 1, d: 1, priority: 2, category: 'national'},
    {id: 'tet-am', name: 'Tết Nguyên đán', type: 'lunar', m: 1, d: 1, len: 3, priority: 2, category: 'cultural', theme: 'tet', pre: 14, post: 3, note: 'mùng 1 tháng Giêng âm lịch'},
    {id: 'quoc-te-phu-nu', name: 'Ngày Quốc tế Phụ nữ', type: 'solar', m: 3, d: 8, priority: 1, category: 'cultural'},
    {id: 'doan', name: 'Ngày thành lập Đoàn TNCS Hồ Chí Minh', type: 'solar', m: 3, d: 26, priority: 1, category: 'cultural'},
    {id: 'gio-to', name: 'Giỗ Tổ Hùng Vương', type: 'lunar', m: 3, d: 10, priority: 1, category: 'national', note: 'mùng 10 tháng Ba âm lịch'},
    {id: 'giai-phong', name: 'Ngày Giải phóng miền Nam', type: 'solar', m: 4, d: 30, priority: 1, category: 'national'},
    {id: 'lao-dong', name: 'Ngày Quốc tế Lao động', type: 'solar', m: 5, d: 1, priority: 1, category: 'national'},
    {id: 'thieu-nhi', name: 'Ngày Quốc tế Thiếu nhi', type: 'solar', m: 6, d: 1, priority: 1, category: 'cultural'},
    {id: 'quoc-khanh', name: 'Quốc khánh Việt Nam', type: 'solar', m: 9, d: 2, priority: 2, category: 'national', theme: 'national', pre: 5, post: 0},
    {id: 'phu-nu-vn', name: 'Ngày Phụ nữ Việt Nam', type: 'solar', m: 10, d: 20, priority: 1, category: 'cultural'},
    {id: 'nha-giao', name: 'Ngày Nhà giáo Việt Nam', type: 'solar', m: 11, d: 20, priority: 2, category: 'education', theme: 'teacher', pre: 5, post: 0},
    {id: 'giang-sinh', name: 'Giáng sinh', type: 'solar', m: 12, d: 25, priority: 1, category: 'cultural', theme: 'xmas', pre: 14, post: 0},
    {id: 'giao-thua', name: 'Đêm giao thừa Dương lịch', type: 'solar', m: 12, d: 31, priority: 1, category: 'cultural'}
  ];

  function startOf(ev, year) {
    if (ev.type === 'solar') return dayNum(year, ev.m, ev.d);
    const s = convertLunar2Solar(ev.d, ev.m, year, 0, TZ);
    return s ? dayNum(s[2], s[1], s[0]) : null;
  }

  // Tra cứu một tháng bằng cùng EVENTS/startOf mà countdown và hiệu ứng đang dùng.
  function eventsInMonth(year, month, events) {
    const first = dayNum(year, month, 1);
    const last = dayNum(year, month + 1, 1) - 1;
    const byDay = new Map();
    for (const ev of events || EVENTS) {
      for (let eventYear = year - 1; eventYear <= year + 1; eventYear++) {
        const start = startOf(ev, eventYear);
        if (start === null) continue;
        const end = start + (ev.len || 1) - 1;
        for (let n = Math.max(first, start); n <= Math.min(last, end); n++) {
          if (!byDay.has(n)) byDay.set(n, []);
          byDay.get(n).push(ev);
        }
      }
    }
    for (const list of byDay.values()) list.sort((a, b) => b.priority - a.priority || a.name.localeCompare(b.name, 'vi'));
    return byDay;
  }

  // Mọi lần diễn ra (năm trước/nay/sau) mà chưa kết thúc tại ngày `today`.
  function occurrences(today, events, keepPast) {
    const out = [];
    for (const ev of events || EVENTS) {
      for (let y = today.y - 1; y <= today.y + 1; y++) {
        const start = startOf(ev, y);
        if (start === null) continue;
        const end = start + (ev.len || 1) - 1;
        if (end + (keepPast || 0) >= today.n) out.push({ev, start, end, days: Math.max(0, start - today.n)});
      }
    }
    // Sắp theo ngày bắt đầu hiệu lực (đang diễn ra tính là hôm nay), rồi mức ưu tiên cao trước.
    out.sort((a, b) => (Math.max(a.start, today.n) - Math.max(b.start, today.n)) || (b.ev.priority - a.ev.priority) || a.ev.id.localeCompare(b.ev.id));
    return out;
  }
  const nextEvent = (today, events) => occurrences(today, events)[0] || null;

  // Chủ đề trang trí ngày lễ đang trong cửa sổ hiệu lực (ưu tiên cao hơn, rồi gần ngày lễ hơn).
  function activeTheme(today, events) {
    let best = null;
    for (const o of occurrences(today, (events || EVENTS).filter(e => e.theme), 30)) {
      const from = o.start - (o.ev.pre || 0), to = o.end + (o.ev.post || 0);
      if (today.n < from || today.n > to) continue;
      const dist = Math.abs(o.start - today.n);
      if (!best || o.ev.priority > best.ev.priority || (o.ev.priority === best.ev.priority && dist < best.dist)) best = {...o, dist};
    }
    return best;
  }

  const lowerLead = s => s.replace(/^Ngày /, 'ngày ');
  function describe(o, today) {
    if (!o) return {text: '', title: ''};
    const name = o.ev.name, phrase = lowerLead(name);
    const ongoing = today.n >= o.start && today.n <= o.end;
    let text;
    if (ongoing && o.end > o.start) text = `Đang diễn ra – ${name}`;
    else if (o.days === 0) text = `Hôm nay là ${name.startsWith('Ngày ') ? lowerLead(name) : name}`;
    else if (o.days === 1) text = `Ngày mai là ${phrase}`;
    else text = `Còn ${o.days} ngày đến ${phrase}`;
    const when = formatDate(o.start) + (o.end > o.start ? ` – ${pad(fromDayNum(o.end).d)}/${pad(fromDayNum(o.end).m)}` : '');
    return {text, title: `${name} · ${when}${o.ev.note ? ` (${o.ev.note})` : ''}`, days: o.days};
  }

  return {EVENTS, TIMEZONE, convertLunar2Solar, convertSolar2Lunar, dayNum, fromDayNum, dayOf, todayVN, seasonOfMonth, eventsInMonth, occurrences, nextEvent, activeTheme, describe, formatDate, startOf};
});
