/* Seasonal botanical illustrations shared by public and workspace headers. */
(function (root) {
  'use strict';
  const P = {
    peach: '#C98F9C', blush: '#EAD4DA', cream: '#E5D6A5', mai: '#C4A24E',
    clay: '#B97E66', sage: '#7F9A7C', ochre: '#A98558', bark: '#9A7A66', twig: '#A38F80',
    steel: '#8FA6BC', flag: '#B24A45', star: '#D9B65E', paper: '#F7F2F0'
  };
  const n = v => Math.round(v * 10) / 10;
  const line = (d, c, w, extra) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}"${extra || ''}/>`;
  const wrap = (inner, vb, cls, align = 'xMaxYMin meet') => `<svg class="${cls}" viewBox="${vb}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" preserveAspectRatio="${align}"><g stroke-linecap="round" stroke-linejoin="round">${inner}</g></svg>`;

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
  const group = (x,y,angle,scale,inner) =>
    `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${inner}</g>`;
  const repeat = (count,fn) => Array.from({length:count},(_,i)=>fn(i)).join('');
  const paint = (d,fill) => `<path d="${d}" fill="${fill}"/>`;
  const bark = 'var(--sd-bark)';
  const foliage = ['#67894e','#96b66a','#e1df9c'];
  const autumn = [
    ['#cc792d','#efad36','#ffdf88'], ['#b14b27','#df7432','#ffc064'],
    ['#934132','#b55833','#eea060'], ['#bc8d2c','#e3bd42','#fff0aa']
  ];
  // A curved midrib divides the sunlit blade from the darker half.
  const blade = (x,y,a,s,p=foliage) => group(x,y,a,s,
    paint('M0 0Q9-15 25-8Q34-4 42-5C32-1 21 16 0 0Z',p[0]) +
    paint('M0 0Q9-15 25-8Q34-4 42-5Q27-7 0 0',p[1]) +
    line('M-4 1Q19-5 37-5M7-2Q10-6 15-8M14-3Q18-7 23-8M10-2Q15 2 19 3M20-4Q24-1 27 0',p[2],.85));
  const bloom = (x,y,r,angle,kind) => {
    const flame = kind==='flame', gold = kind==='mai';
    const tones = kind==='cream' ? ['#c07c47','#ffedcd','#fff8ea'] : flame ? ['#c73527','#f34f35','#ff7851'] :
      gold ? ['#db8319','#ffbd28','#ffdf6b'] : ['#c94868','#f08099','#ffb6bf'];
    const petals = repeat(5,i=>{
      const standard=flame&&i===4;
      const path=flame?'M0 1C-1-6-10-9-9-16Q-8-20-5-19Q-3-24 1-21Q7-23 7-18C13-15 3-7 0 1Z':
        'M0 1C-6-2-13-12-6-18Q-3-21 0-17Q4-21 7-17C13-10 5-2 0 1Z';
      return group(0,0,[73,146,212,284,0][i],[.9,1,.88,1,1.04][i],
        paint(path,standard?'#ffdc8a':tones[1+i%2]) +
        paint('M0 0Q-5-3-6-12L-2-8L0-14L1-7L5-11Q5-6 0 0',tones[0])+
        line(standard?'M0-9L-2-17M1-11L3-17M-4-12L-6-15':'M0-5Q-3-9-3-14',standard?'#d34028':'#fff3bf',.85));
    });
    const stamens=repeat(flame?6:9,i=>group(0,0,flame?i*13-25:i*40,1,
      line(flame?'M0 0Q6-8 2-16':'M0 0L1-7','#ffeaaa',.75)+
      `<circle cx="${flame?2:1}" cy="${flame?-16:-7}" r="1.25" fill="${gold?'#8a4922':'#ffc046'}"/>`));
    return group(x,y,angle,r/20,`<g class="sd-flower">${petals}<circle r="4" fill="${tones[0]}"/>${stamens}</g>`);
  };
  const shoot = (x,y,a,gold) => group(x,y,a,1,
    paint('M0 0C-11-12 6-16 4-8Q5-3 0 0',gold?'#eca624':'#dd5576')+
    paint('M0 1L-5-6L0-4L4-6Z','#688358'));
  const spring = right => {
    const kind=right?'mai':'peach';
    return paint('M-2 2C27 8 40 28 73 29L103 35C66 33 47 35 24 20L-2 12Z',bark)+
      line('M41 26Q58 33 64 54T91 72M72 31Q98 34 113 50L145 56L162 67M112 49Q122 32 136 30L152 22M87 34Q95 30 100 17M28 20L27 49',bark,2.2)+
      blade(36,23,-21,.85)+blade(26,38,120,.66)+blade(68,60,29,.65)+blade(95,37,-13,.6)+blade(135,30,3,.7)+blade(146,56,-9,.75)+
      shoot(27,48,22,right)+shoot(100,18,12,right)+shoot(150,24,49,right)+shoot(160,66,117,right)+
      bloom(20,16,14,18,kind)+bloom(58,37,21,-12,kind)+bloom(73,25,11,21,kind)+
      bloom(89,71,13,-16,kind)+bloom(115,49,17,16,kind)+bloom(136,30,10,8,kind);
  };
  // Double rows of leaflets along a flamboyant's feather-like fronds.
  const frond = (x,y,a,s) => group(x,y,a,s,line('M0 0Q37-6 76 0','#587c50',1.6)+
    repeat(11,i=>group(i*6+4,n(-3*Math.sin(i*.28)),i*1.4-10,1-i*.046,
      paint('M0 0Q-3-13 5-17Q10-13 0 0','#658e57')+
      paint('M1 0Q2 15 10 15Q12 9 1 0','#8eae64')))+
    paint('M65 0Q74-5 80 1Q72 6 65 0','#769851'));

  // A fan of fine rays, centred on the logo rim or on a partial sun.
  const sun = (x,y,r,count,step,first) => group(x,y,first,1,
    repeat(count,i=>group(0,0,i*step,1,
      line('M0 -'+r+'v-'+(i%2?4:9),'var(--sd-sun)',1.9))));
  const maple = (x,y,a,s,tone) => group(x,y,a,s,
    paint('M0 14L-15 17L-12 12L-24 3L-18 2L-19-6L-8-1L-11-17L-5-14L0-26L5-14L11-17L8-1L19-6L18 2L24 3L12 12L15 17Z',tone[1])+
    paint('M0 14L-15 17L-12 12L-24 3L-18 2L-19-6L-8-1L-11-17L-5-14L0-26Z',tone[0])+
    line('M0 24V-19M0 10L-15 3M0 10L15 3M0 2L6-9M0 2L-6-9',tone[2],1.15));
  const wind = (d,w=1.3) => line(d,'var(--sd-wind)',w);
  const headerArt = {
    spring: () => group(186,0,0,1,'<g transform="scale(-1 1)">'+spring(false)+'</g>')+
      line('M44 57L22 47M159 48L158 70',bark,1.7)+bloom(22,47,8,35,'cream')+blade(46,39,-132,.38)+bloom(158,70,11,30,'cream'),
    summer: () =>
      frond(3,93,-28,.82)+frond(41,91,-7,1.1)+frond(16,95,-78,.62)+
      bloom(16,73,14,24,'flame')+bloom(43,78,17,-15,'flame')+bloom(64,85,10,27,'flame'),
    autumn: () => wind('M1 87C48 94 60 46 100 61S164 66 187 33')+
      wind('M24 90C76 73 77 67 122 79S171 80 188 71',.8)+
      wind('M104 50C166 73 164 15 141 27C127 35 144 52 164 37L187 18')+
      blade(11,76,-23,.52,autumn[0])+maple(67,58,-31,.77,autumn[0])+
      blade(92,74,18,.67,autumn[2])+maple(160,66,28,1.12,autumn[1])+
      blade(110,42,-51,.86,autumn[3])+blade(169,28,-43,.49,autumn[0]),
    winter: () => crystal(92,42,10,10,'var(--sd-ice)',1.6)+
      crystal(133,25,6,13,'var(--sd-ice)',1.1)+crystal(292,33,9,-14,'var(--sd-ice)',1.4)+
      crystal(322,18,5,6,'var(--sd-ice)',1)
  };

  // One continuous skyline in the free space between the seal and the clock.
  const disc = (x,y,r,tone) => group(x,y,0,1,
    '<circle r="'+(r+12)+'" fill="'+tone+'" opacity=".13"/><circle r="'+r+'" fill="'+tone+'"/>');
  const flight = (x,y,tone) => group(x,y,0,1,'<g class="sd-flight">'+
    group(0,0,-12,1,paint('M-17-6Q-7-8 0 0Q6-10 19-10Q6-6 1 6Q-4-3-17-6',tone))+
    group(36,9,11,.6,paint('M-17-6Q-7-8 0 0Q6-10 19-10Q6-6 1 6Q-4-3-17-6',tone))+
    group(54,-9,-6,.43,paint('M-17-6Q-7-8 0 0Q6-10 19-10Q6-6 1 6Q-4-3-17-6',tone))+'</g>');
  const fir = (x,y,k,color) => group(x,y,0,k,
    paint('M0-60L10-38L5-40L15-22L8-24L20-4L3-7V0H-3V-7L-20-4L-9-24L-15-22L-5-40L-10-38Z',color)+
    paint('M0-60L6-47L1-50L-5-46ZM-6-36L-1-39L8-35L1-30Z M-11-19L-2-23L9-20L-1-16Z','#e7f6ff'));
  const skyline = {
    spring: () => disc(136,56,28,'#ffa28b')+
      paint('M0 86Q42 90 82 66T182 76Q234 88 279 56T420 75V120H0Z','#ee9baa66')+
      paint('M0 105Q70 57 168 89T329 81T420 92V120H0Z','#9fbc81')+
      paint('M0 100Q98 131 199 96T420 106V120H0Z','#689880')+
      paint('M0 112Q86 86 181 112T420 98V120H0Z','#accf86')+
      line('M70 107Q151 97 216 120M236 95Q335 82 406 111','#f0e5ac',1.5)+
      flight(168,35,'var(--sd-bird)')+
      group(210,3,0,1.09,headerArt.spring()),
    summer: () => '<g class="sd-rays">'+disc(166,54,26,'#ffbd3b')+sun(166,54,33,24,15,0)+'</g>'+
      paint('M0 87L89 72L129 79L183 85L225 79L320 61L365 73L420 65V120H0Z','#77baba')+
      paint('M0 88Q70 79 190 86T420 78V120H0Z','#43a2be')+
      paint('M0 102Q62 95 140 101T301 100T420 95V120H0Z','#67c9ce')+
      paint('M0 110Q92 122 160 111T293 113T420 106V120H0Z','#2589ab')+
      line('M132 89H200M148 94H184M162 99H194M141 105H176M221 111H256M298 94H370M341 99H382','#fff1bc',2)+
      '<g class="sd-sail">'+line('M270 44V93','#8d5935',1.8)+
      paint('M267 45Q263 63 232 85L267 82Z','#fff9de')+
      paint('M274 53L298 85H274Z','#f47843')+
      paint('M229 89H304L292 97H243Z','#21536c')+'</g>'+
      flight(312,33,'var(--sd-bird)')+group(16,4,0,1.23,headerArt.summer()),
    autumn: () => disc(182,59,35,'#f59c3a')+
      line('M78 61H155M123 66H170M206 51H267','#fff3cd',2)+
      paint('M0 90L56 77L96 60L154 88L221 73L260 82L343 55L420 88V120H0Z','#d99858')+
      paint('M0 92Q50 61 135 88T270 90T420 78V120H0Z','#b9633b')+
      paint('M0 109Q74 94 128 106T256 101T420 112V120H0Z','#863e2e')+
      paint('M88 120Q126 114 186 111T195 99Q219 101 218 105Q217 111 170 120Z','#ffcf86')+
      flight(110,37,'var(--sd-bird)')+group(209,-4,-3,1.03,headerArt.autumn()),
    winter: () => disc(216,41,23,'var(--sd-moon)')+
      paint('M0 93L76 54L120 74L176 27L208 54L244 46L311 83L358 66L420 91V120H0Z','#83abc9')+
      paint('M125 70L176 27L208 54L178 41L185 58L164 43Z M216 58L244 46L280 66L246 56L231 65L237 54Z','#f7fcff')+
      paint('M0 100Q54 69 138 86T274 83T420 92V120H0Z','#547fa1')+
      repeat(10,i=>fir(i*40+28,111-(i%3)*5,[.78,.5,.65,.42][i%4],'#396587'))+
      paint('M0 107Q57 86 161 99T295 98T420 95V120H0Z','#c4deed')+
      paint('M181 106V80L207 62L234 80V106Z','#87483f')+
      paint('M173 82L207 57L243 82H232L207 66L184 82Z','#fff')+
      '<path class="sd-window" d="M190 85h9v10h-9ZM216 85h9v10h-9Z" fill="#ffdc82"/>'+
      paint('M0 108Q80 96 173 104T300 107T420 98V120H0Z','#edf8ff')+
      fir(95,119,1.32,'#1e5764')+fir(132,121,.86,'#287080')+
      fir(307,119,1,'#1e5764')+fir(341,116,1.54,'#305d74')+
      headerArt.winter()
  };

  // Original seal has radius 44 in this coordinate system. Keep its lettering clear.
  const garland = kind =>
    line('M45 98A48 48 0 0 0 98 45','#779854',2)+
    blade(72,94,168,.69)+blade(83,91,155,.49)+blade(93,71,-76,.6)+blade(91,79,-36,.43)+
    bloom(98,67,10,19,'cream')+bloom(67,99,9,30,kind)+bloom(88,87,16,12,kind)+
    '<circle cx="103" cy="54" r="3" fill="#e8828e"/><circle cx="45" cy="102" r="2.5" fill="#e3a14e"/>';
  const cap = () =>
    '<g class="sd-cap" stroke-linejoin="round">'+
    '<path d="M42 3Q53-15 73-16C84-17 96-4 100 11Q88 4 84 22Z" fill="#c12439" stroke="#89162c"/>'+
    paint('M69-13C87-15 89 6 97 8Q86 4 84 20L73 12Q85 0 69-13','#961b32')+
    line('M51-1Q59-10 70-12','#f46864',2)+
    '<path d="M40 1C52-3 76 2 88 16C93 21 88 28 83 24Q66 6 41 9C35 9 34 3 40 1Z" fill="#fff9ea" stroke="#d0b692" stroke-width="1.2"/>'+
    line('M41 7Q64 3 85 22','#e8d9c5',2)+
    '<g class="sd-pom"><circle cx="99" cy="12" r="6.8" fill="#fffaf0" stroke="#d3bca2"/>'+
    line('M95 15Q99 20 104 14','#e5d6c5',1.6)+'</g></g>';
  const rim = {
    spring:()=>garland('peach'), tet:()=>garland('mai'),
    summer:()=>line('M4 63A48 48 0 0 1 69 6','var(--sd-sun)',2)+
      '<g class="sd-halo">'+sun(50,50,52,10,9,-70)+
      '<circle cx="18" cy="15" r="11" fill="#ffbe48" stroke="#ed8b2e" stroke-width="1.5"/>'+
      line('M12 14Q14 9 19 9','#fff3bd',2)+'</g>'+
      blade(5,58,83,.52)+bloom(0,51,12,-16,'flame'),
    autumn:()=>wind('M-2 33Q-7 94 60 101M4 46Q2 89 48 98',1.7)+
      blade(5,68,-98,.61,autumn[0])+blade(19,94,17,.78,autumn[3])+
      '<g class="sd-maple">'+maple(11,83,-47,.68,autumn[1])+'</g>'+
      '<circle cx="33" cy="92" r="2.4" fill="#e6a345"/>',
    winter:cap, xmas:cap
  };
  const motif = {
    spring:()=>blade(30,16,160,.38)+blade(52,18,-25,.44)+bloom(34,15,10,18,'peach')+bloom(48,18,7,-20,'cream'),
    summer:()=>frond(35,19,169,.43)+frond(48,19,-14,.4)+bloom(42,15,12,15,'flame'),
    autumn:()=>blade(7,20,-18,.54,autumn[0])+maple(41,14,-18,.52,autumn[1])+blade(55,22,-26,.55,autumn[3]),
    winter:()=>crystal(41,15,13,10,'var(--sd-ice)',1.8)+crystal(16,17,6,30,'var(--sd-ice)',1.4)+crystal(66,13,6,30,'var(--sd-ice)',1.4)
  };


  const BADGE = {
    national: () => `<path d="M10 4V38" stroke="${P.twig}" stroke-width="1.6" fill="none"/><path d="M11 6C17 3 23 9 33 6V24C23 27 17 21 11 24Z" fill="${P.flag}" fill-opacity=".9" stroke="#98393A" stroke-width=".8"/><path d="M22 10.8l1.3 3 3.2.3-2.4 2 .8 3.2-2.9-1.7-2.9 1.7.8-3.2-2.4-2 3.2-.3z" fill="${P.star}"/>`,
    teacher: () => line('M20 37C20 31 21 26 23 21', P.sage, 1.3) + leaf(20, 32, 11, -140, P.sage, '#A9BBA5') + blossom(23, 15, 9, 0, {fill: P.blush, stroke: P.peach, center: P.mai}),

  };
  // ---------- Biểu tượng nhãn mùa (24×24, monoline) ----------
  const ICON = {
    spring: () => blossom(12, 12.6, 8.6, 0, {fill: P.blush, stroke: P.peach, center: P.mai}),
    summer: () => `<circle cx="12" cy="12" r="4" fill="none" stroke="${P.clay}" stroke-width="1.4"/>` + [0, 1, 2, 3, 4, 5, 6, 7].map(i => `<path d="M12 3.4V6" transform="rotate(${i * 45} 12 12)" stroke="${P.clay}" stroke-width="1.4"/>`).join(''),
    autumn: () => leaf(3.5, 19.5, 17, -50, P.ochre, '#B79568'),
    winter: () => crystal(12, 12, 9.6, 0, P.steel, 1.4)
  };
  root.VinhUniArt = {
    scene: season => wrap(skyline[season](),'0 0 420 120','sd-scene','xMidYMax meet'),
    airborne: season => {
      if (season === 'autumn') return wrap(maple(0,0,0,1,autumn[0]),'-26 -26 52 52','sd-amber');
      if (season === 'spring') return wrap(
        paint('M1 14Q-1 5 4 2Q8-1 9 3Q14 0 14 4C14 10 8 16 1 14','#ffa5b7')+
        line('M2 13Q7 11 9 6','#ffe1d7',1.4),'0 0 16 16','sd-peach');
      return '';
    },
    motif: season => wrap(motif[season](),'0 0 82 30','sd-medallion'),
    badge: theme => BADGE[theme] ? wrap(BADGE[theme](),'0 0 40 40','sd-symbol')
      : wrap((rim[theme] || rim.winter)(),'0 0 100 100','sd-badge-svg'),
    icon: season => wrap((ICON[season] || ICON.winter)(), '0 0 24 24', 'sd-icon-svg'),
    parts: {blade, autumn, svg: wrap, flake: crystal}
  };
})(window);
