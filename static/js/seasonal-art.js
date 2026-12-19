/*
 * Seasonal art — một ngôn ngữ hình ảnh: nét mảnh (monoline), nền tô rất nhạt, màu trầm.
 * Mỗi mùa chỉ có MỘT họa tiết chủ đạo (nhánh/lá/tinh thể). Không sticker, không emoji.
 * art(theme)   → họa tiết banner (viewBox 360×150, neo bên phải)
 * badge(theme) → dấu nhỏ cạnh logo (viewBox 40×40); xmas là mũ Noel riêng
 * icon(season) → biểu tượng nhãn mùa (viewBox 24×24)
 */
(function (root) {
  'use strict';
  const P = {
    peach: '#C98F9C', blush: '#EAD4DA', cream: '#E5D6A5', mai: '#C4A24E',
    clay: '#B97E66', sage: '#7F9A7C', ochre: '#A98558', bark: '#9A7A66', twig: '#A38F80',
    steel: '#8FA6BC', flag: '#B24A45', star: '#D9B65E', paper: '#F7F2F0'
  };
  const n = v => Math.round(v * 10) / 10;
  const line = (d, c, w, extra) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}"${extra || ''}/>`;
  const wrap = (inner, vb, cls) => `<svg class="${cls}" viewBox="${vb}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" preserveAspectRatio="xMaxYMin meet"><g stroke-linecap="round" stroke-linejoin="round">${inner}</g></svg>`;

  // Hoa 5 cánh: cánh tròn có khuyết nhẹ, nhị mảnh. Nhóm trong `sd-flower` nhận animation.
  const blossom = (x, y, r, rot, o) => {
    o = o || {};
    const fill = o.fill || P.blush, stroke = o.stroke || P.peach, w = o.wide ? 1.12 : 1;
    let petals = '', stamens = '';
    for (let i = 0; i < 5; i++) {
      petals += `<path transform="rotate(${i * 72})" d="M0 0C${n(-r * .62 * w)} ${n(-r * .3)} ${n(-r * .6 * w)} ${n(-r * 1.02)} ${n(-r * .06)} ${n(-r * .94)}Q0 ${n(-r * .86)} ${n(r * .06)} ${n(-r * .94)}C${n(r * .6 * w)} ${n(-r * 1.02)} ${n(r * .62 * w)} ${n(-r * .3)} 0 0Z"/>`;
    }
    const sl = o.long ? .78 : .46;
    for (let i = 0; i < 7; i++) {
      const a = (i * 51.4 + 10) * Math.PI / 180, l = r * sl * (i % 2 ? .85 : 1);
      stamens += `<path d="M0 0L${n(Math.cos(a) * l)} ${n(Math.sin(a) * l)}"/><circle cx="${n(Math.cos(a) * l)}" cy="${n(Math.sin(a) * l)}" r="${n(Math.max(.7, r * .05))}" fill="${o.center || stroke}" stroke="none"/>`;
    }
    return `<g transform="translate(${x} ${y}) rotate(${rot})"><g class="sd-flower"><g fill="${fill}" fill-opacity=".62" stroke="${stroke}" stroke-width="1">${petals}</g><g stroke="${o.center || stroke}" stroke-width=".7" fill="none">${stamens}</g></g></g>`;
  };
  const bud = (x, y, r, stroke, fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" fill-opacity=".55" stroke="${stroke}" stroke-width=".9"/>`;
  // Lá có gân giữa + gân phụ; tô nhạt, viền mảnh.
  const leaf = (x, y, len, rot, stroke, fill) => {
    const w = len * .34;
    let veins = '';
    for (let i = 1; i <= 3; i++) { const t = i * .22; veins += `M${n(len * t)} 0L${n(len * (t + .12))} ${n(-w * .55)}M${n(len * t)} 0L${n(len * (t + .12))} ${n(w * .55)}`; }
    return `<g transform="translate(${x} ${y}) rotate(${rot})"><g class="sd-leaf"><path d="M0 0C${n(len * .25)} ${n(-w)} ${n(len * .75)} ${n(-w * .9)} ${len} 0C${n(len * .75)} ${n(w * .9)} ${n(len * .25)} ${n(w)} 0 0Z" fill="${fill}" fill-opacity=".3" stroke="${stroke}" stroke-width=".95"/><path d="M0 0H${n(len * .9)}${veins}" fill="none" stroke="${stroke}" stroke-width=".6" opacity=".8"/></g></g>`;
  };
  // Tinh thể tuyết: 6 nhánh, mỗi nhánh có 3 cặp chồi nhỏ dần.
  const crystal = (x, y, r, rot, c, sw) => {
    let arm = `M0 0V${-r}`;
    for (const t of [.38, .62, .82]) { const b = r * (.26 - (t - .38) * .3); arm += `M0 ${n(-r * t)}L${n(b)} ${n(-r * t - b * .9)}M0 ${n(-r * t)}L${n(-b)} ${n(-r * t - b * .9)}`; }
    let a = '';
    for (let i = 0; i < 6; i++) a += `<path transform="rotate(${i * 60})" d="${arm}"/>`;
    return `<g transform="translate(${x} ${y}) rotate(${rot})"><g class="sd-flake" fill="none" stroke="${c}" stroke-width="${sw || 1.1}">${a}<circle r="${n(r * .1)}"/></g></g>`;
  };
  const rachisLeaf = (path, pts, c) => line(path, c, 1.1) + pts.map(([x, y, a]) =>
    [-1, 1].map(s => `<ellipse cx="0" cy="${s * 6.4}" rx="1.9" ry="6" transform="translate(${x} ${y}) rotate(${a}) rotate(${s * -18})" fill="${c}" fill-opacity=".22" stroke="${c}" stroke-width=".7"/>`).join('')).join('');

  const branchSpring = (fill, stroke, center, stampLong) => {
    const o = {fill, stroke, center, long: stampLong};
    return '<g class="sd-sway">' + line('M366 6C334 12 306 30 278 38S226 52 200 74', P.twig, 2.1) + line('M306 27C304 44 294 56 282 64', P.twig, 1.3) + line('M250 47C246 60 238 70 228 80', P.twig, 1.2) + line('M334 17C340 28 342 38 338 48', P.twig, 1.1) +
      blossom(280, 40, 17, 12, o) + blossom(228, 82, 11, -16, o) + blossom(336, 52, 9.5, 20, o) +
      bud(200, 74, 3.1, stroke, fill) + bud(252, 46, 2.6, stroke, fill) + bud(300, 20, 2.4, stroke, fill) + '</g>';
  };

  const ART = {
    spring: () => branchSpring(P.blush, P.peach, P.mai),
    tet: () => branchSpring('#EEDFA3', P.mai, '#B8902F'),
    summer: () => {
      const pts = []; for (let i = 0; i < 11; i++) { const t = i / 10; pts.push([n(358 - 112 * t), n(22 + 52 * t), n(35 + 20 * t)]); }
      const o = {fill: P.clay, stroke: P.clay, center: '#A35F49', wide: true, long: true};
      return '<g class="sd-sway">' + rachisLeaf('M366 18C322 26 286 46 246 78', pts, P.sage) + blossom(238, 44, 17, 8, o) + blossom(266, 24, 11.5, -24, o) + bud(222, 62, 2.8, P.clay, P.clay) + '</g>';
    },
    autumn: () => '<g class="sd-sway">' + line('M366 40C326 44 296 62 258 68S208 86 178 82', P.bark, 2) + line('M300 56C296 70 286 80 274 86', P.bark, 1.2) +
      leaf(318, 46, 30, -28, P.ochre, '#C9A66F') + leaf(282, 60, 28, 42, P.ochre, '#B79568') + leaf(244, 71, 26, -30, P.bark, '#C9A66F') + leaf(206, 80, 24, 48, P.ochre, '#B79568') + leaf(274, 86, 22, 96, P.bark, '#C9A66F') + '</g>' +
      leaf(214, 22, 22, 28, P.ochre, '#B79568'),
    winter: () => crystal(288, 66, 36, 6, P.steel, 1.2) + crystal(226, 30, 16, 20, P.steel, 1.05),
    xmas: () => ART.winter(),
    national: () => `<g class="sd-flag"><path d="M296 10V126" stroke="${P.twig}" stroke-width="2" fill="none"/><circle cx="296" cy="8" r="2.6" fill="none" stroke="${P.star}" stroke-width="1.2"/><g class="sd-cloth"><path d="M298 16C318 10 334 22 354 16V68C334 74 318 62 298 68Z" fill="${P.flag}" fill-opacity=".88" stroke="#98393A" stroke-width=".9"/>` +
      (() => { let d = ''; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? 5.5 : 13.5; d += (i ? 'L' : 'M') + n(326 + Math.cos(a) * rr) + ' ' + n(42 + Math.sin(a) * rr); } return `<path d="${d}Z" fill="${P.star}"/>`; })() + '</g></g>',
    teacher: () => '<g class="sd-sway">' + line('M366 20C330 28 304 50 292 94', P.sage, 1.4) + line('M336 38C318 40 302 54 296 72', P.sage, 1.1) +
      leaf(300, 78, 22, 150, P.sage, '#A9BBA5') + blossom(290, 94, 14, 10, {fill: P.blush, stroke: P.peach, center: P.mai}) + blossom(336, 38, 10.5, -14, {fill: '#F3EAD0', stroke: P.mai, center: '#B8902F'}) + '</g>'
  };

  // ---------- Dấu nhỏ cạnh logo ----------
  const BADGE = {
    spring: () => line('M6 35C14 29 21 21 29 11', P.twig, 1.5) + blossom(29, 11, 8.5, 8, {fill: P.blush, stroke: P.peach, center: P.mai}) + bud(15, 27, 2, P.peach, P.blush),
    tet: () => line('M6 35C14 29 21 21 29 11', P.twig, 1.5) + blossom(29, 11, 8.5, 8, {fill: '#EEDFA3', stroke: P.mai, center: '#B8902F'}) + bud(15, 27, 2, P.mai, '#EEDFA3'),
    summer: () => { const pts = [[9,33,-45],[14,29,-45],[20,23,-45],[26,17,-45]]; return rachisLeaf('M7 35C16 30 26 21 34 8', pts, P.sage).replace(/rx="1.9" ry="6"/g, 'rx="1.2" ry="3.5"') + blossom(32, 9, 5.5, 12, {fill: P.clay, stroke: P.clay, center: P.mai}); },
    autumn: () => leaf(7, 34, 28, -52, P.ochre, '#B79568'),
    winter: () => crystal(20, 20, 16, 0, P.steel, 1.2),
    national: () => `<path d="M10 4V38" stroke="${P.twig}" stroke-width="1.6" fill="none"/><path d="M11 6C17 3 23 9 33 6V24C23 27 17 21 11 24Z" fill="${P.flag}" fill-opacity=".9" stroke="#98393A" stroke-width=".8"/><path d="M22 10.8l1.3 3 3.2.3-2.4 2 .8 3.2-2.9-1.7-2.9 1.7.8-3.2-2.4-2 3.2-.3z" fill="${P.star}"/>`,
    teacher: () => line('M20 37C20 31 21 26 23 21', P.sage, 1.3) + leaf(20, 32, 11, -140, P.sage, '#A9BBA5') + blossom(23, 15, 9, 0, {fill: P.blush, stroke: P.peach, center: P.mai}),
    xmas: () => ''
  };
  const HAT = `<svg class="sd-hat-svg" viewBox="0 0 52 48" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false"><g stroke-linejoin="round"><path d="M5 33C8 25 15 16 24 11C31 7 37 8 42 13C38 13 35 16 34 21C33 26 35 30 39 33C29 31 18 31 5 33Z" fill="#A83F47" stroke="#7C3037" stroke-width="1.1"/><path d="M12 29C17 21 25 15 31 13" fill="none" stroke="#C7787B" stroke-width="1.3" stroke-linecap="round"/><path d="M5 33C15 29 29 30 39 34C40 35 40 38 38 40C27 37 16 37 6 40C3 39 2 35 5 33Z" fill="#F6F2EC" stroke="#D1C6BC" stroke-width="1"/><path d="M38 13C42 11 46 14 47 18C48 22 46 24 43 24C39 24 36 20 38 17" fill="#F6F2EC" stroke="#D1C6BC" stroke-width="1"/><path d="M7 36C15 33 26 33 36 36" fill="none" stroke="#FFFFFF" stroke-opacity=".8" stroke-width="1.2" stroke-linecap="round"/></g></svg>`;

  // ---------- Biểu tượng nhãn mùa (24×24, monoline) ----------
  const ICON = {
    spring: () => blossom(12, 12.6, 8.6, 0, {fill: P.blush, stroke: P.peach, center: P.mai}),
    summer: () => `<circle cx="12" cy="12" r="4" fill="none" stroke="${P.clay}" stroke-width="1.4"/>` + [0, 1, 2, 3, 4, 5, 6, 7].map(i => `<path d="M12 3.4V6" transform="rotate(${i * 45} 12 12)" stroke="${P.clay}" stroke-width="1.4"/>`).join(''),
    autumn: () => leaf(3.5, 19.5, 17, -50, P.ochre, '#B79568'),
    winter: () => crystal(12, 12, 9.6, 0, P.steel, 1.4)
  };
  root.VinhUniArt = {
    palette: P,
    art: theme => wrap((ART[theme] || ART.winter)(), '172 0 194 112', 'sd-art-svg'),
    // A small engraved branch beside the login form; the drum remains the main motif.
    loginAccent: () => wrap(
      line('M240 6C205 24 189 52 152 62S99 84 74 101', P.mai, 1.4) +
      line('M208 29C196 15 184 14 175 16C181 29 191 35 203 34', P.mai, 1) +
      line('M187 44C185 60 177 68 167 72C167 57 173 48 185 41', P.mai, 1) +
      line('M159 60C148 48 136 47 126 51C132 63 142 69 154 65', P.mai, 1) +
      line('M131 70C128 84 118 94 106 97C108 83 115 76 128 68', P.mai, 1) +
      '<circle cx="75" cy="101" r="2"/><circle cx="226" cy="16" r="1.5"/>',
      '0 0 240 120', 'sd-login-accent-svg'),
    badge: theme => theme === 'xmas' ? HAT : wrap((BADGE[theme] || BADGE.winter)(), '0 0 40 40', 'sd-badge-svg'),
    icon: season => wrap((ICON[season] || ICON.winter)(), '0 0 24 24', 'sd-icon-svg'),
    parts: {blossom, crystal, leaf, svg: wrap, flake: crystal}
  };
})(window);
