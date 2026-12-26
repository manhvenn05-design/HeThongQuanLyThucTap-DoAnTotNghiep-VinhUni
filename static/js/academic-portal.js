(() => {
  'use strict';
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const fold = value => value.toLocaleLowerCase('vi').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g,'d').toLocaleLowerCase('vi').trim();
  const tabs = $$('.guide-tabs [role="tab"]');
  const activate = tab => tabs.forEach(item => {
    const active = item === tab;
    item.setAttribute('aria-selected', String(active)); item.tabIndex = active ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !active;
  });
  if (tabs.length) {
    activate(tabs[0]);
    tabs.forEach((tab, i) => {
      tab.addEventListener('click', () => activate(tab));
      tab.addEventListener('keydown', event => {
        if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
        event.preventDefault();
        const index = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length-1 : (i+(event.key==='ArrowRight'?1:tabs.length-1))%tabs.length;
        activate(tabs[index]); tabs[index].focus();
      });
    });
  }
  const checks = $$('#readinessList input');
  if (checks.length) {
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem('cet_public_readiness_v1') || '{}') || {}; } catch (_) {}
    const update = () => {
      const count = checks.filter(input => input.checked).length;
      $('#readinessCount').textContent = `${count}/${checks.length} mục đã chuẩn bị`;
      $('#readinessProgress').value = count;
      try { localStorage.setItem('cet_public_readiness_v1', JSON.stringify(Object.fromEntries(checks.map(input => [input.dataset.check,input.checked])))); } catch (_) {}
    };
    checks.forEach(input => {input.checked = saved[input.dataset.check] === true; input.addEventListener('change', update);});
    $('#resetReadiness').addEventListener('click', () => {checks.forEach(input => input.checked = false); update();});
    update();
  }
  const resources = $$('.resource-essays details');
  $('#resourceSearch')?.addEventListener('input', event => {
    const q = fold(event.target.value); let count = 0;
    resources.forEach(item => {item.hidden = !fold(item.textContent).includes(q); if(!item.hidden) count++;});
    $('#resourceResults').textContent = `${count} hướng dẫn phù hợp`;
  });
  const faq = $('.faq-grid > div:last-child');
  if (faq) {
    const label = document.createElement('label'); label.textContent = 'Tra cứu câu hỏi';
    const input = document.createElement('input'); input.type='search';input.className='faq-search';input.placeholder='Nhập từ khóa…';label.append(input);faq.prepend(label);
    const result=document.createElement('p');result.className='editorial-note';result.setAttribute('aria-live','polite');label.after(result);
    input.addEventListener('input',()=>{let n=0;$$('details',faq).forEach(item=>{item.hidden=!fold(item.textContent).includes(fold(input.value));if(!item.hidden)n++;});result.textContent=`${n} câu hỏi phù hợp`;});
  }
  // Upcoming holidays use the existing core; no second calendar/event dataset.
  const agenda = $('#upcomingEvents'), C = window.VinhUniCalendar;
  function renderAgenda() {
    if (!agenda || !C) return;
    const today=C.todayVN();const seen=new Set();agenda.replaceChildren();
    for (const event of C.occurrences(today)) {
      if(seen.has(event.ev.id))continue;seen.add(event.ev.id);
      const row=document.createElement('div');row.className='agenda-row';
      const date=C.fromDayNum(event.start); const time=document.createElement('time');time.textContent=`${String(date.d).padStart(2,'0')}/${String(date.m).padStart(2,'0')}`;time.dateTime=`${date.y}-${String(date.m).padStart(2,'0')}-${String(date.d).padStart(2,'0')}`;
      const copy=document.createElement('div'),title=document.createElement('h3'),note=document.createElement('small');title.textContent=event.ev.name;note.textContent=C.describe(event,today).text;copy.append(title,note);row.append(time,copy);agenda.append(row);
      if(seen.size===4)break;
    }
  }
  renderAgenda();if(agenda)setInterval(renderAgenda,60000);

  const directory = $('#newsDirectory'), extra = $$('#extraStories .extra-story'), storyView = $('#publicStoryView');
  if (directory) {
    const grid=$('.news-card-grid',directory), cards=$$('[data-news-card]',grid);
    extra.forEach(story=>{
      const card=document.createElement('article');card.className='news-list-card text-story';card.dataset.category=story.dataset.category;card.dataset.date=story.dataset.date;
      const body=document.createElement('div');body.className='news-list-body';const meta=document.createElement('div');meta.className='news-meta';meta.textContent=`${story.dataset.category} · ${$('time',story).textContent}`;
      const heading=document.createElement('h2'),link=document.createElement('a');link.href=`?bai=${encodeURIComponent(story.id)}`;link.textContent=$('h2',story).textContent;heading.append(link);
      const summary=document.createElement('p');summary.textContent=$('.story-summary',story).textContent;
      const read=document.createElement('a');read.className='news-read';read.href=link.href;read.textContent='Đọc tóm lược →';body.append(meta,heading,summary,read);card.append(body);cards.push(card);grid.append(card);
    });
    $('#extraStories').hidden=true;
    const dateOf=card=>{let d=card.dataset.date;if(/^\d{2}\/\d{2}\/\d{4}$/.test(d))d=d.split('/').reverse().join('-');return /^\d{4}-\d{2}-\d{2}$/.test(d)?d:'';};
    cards.forEach(card=>{card.dataset.iso=dateOf(card);card.dataset.search=fold(card.textContent);});
    const category=$('#newsCategory'),year=$('#newsYear'),search=$('#newsSearch'),order=$('#newsOrder'),view=$('#newsView');
    for(const value of [...new Set(cards.map(c=>c.dataset.category))].sort((a,b)=>a.localeCompare(b,'vi'))){const o=new Option(value,value);category.add(o);}
    for(const value of [...new Set(cards.map(c=>c.dataset.iso.slice(0,4)).filter(Boolean))].sort().reverse())year.add(new Option(value,value));
    let page=1;
    function filter(reset=false) {
      if(reset)page=1;
      const filtered=cards.filter(c=>c.dataset.search.includes(fold(search.value))&&(!category.value||c.dataset.category===category.value)&&(!year.value||c.dataset.iso.startsWith(year.value)));
      filtered.sort((a,b)=> !a.dataset.iso ? 1 : !b.dataset.iso ? -1 : (order.value==='old'?1:-1)*a.dataset.iso.localeCompare(b.dataset.iso));
      const total=Math.max(1,Math.ceil(filtered.length/6));page=Math.min(page,total);cards.forEach(c=>c.hidden=true);
      filtered.forEach((c,i)=>{c.hidden=i<(page-1)*6||i>=page*6;grid.append(c);});
      $('#newsResultCount').textContent=`${filtered.length}/${cards.length} bài viết · Trang ${page}/${total}`;
      grid.classList.toggle('is-list',view.getAttribute('aria-pressed')==='true');
      const pages=$('#clientNewsPages');pages.replaceChildren();
      for(let i=1;i<=total;i++){const button=document.createElement('button');button.type='button';button.textContent=i;button.setAttribute('aria-label',`Trang ${i}`);if(i===page)button.setAttribute('aria-current','page');button.addEventListener('click',()=>{page=i;filter();directory.scrollIntoView({block:'start'});});pages.append(button);}
      const url=new URL(location.href);for(const [key,value] of [['q',search.value],['chu-de',category.value],['nam',year.value],['sap-xep',order.value==='old'?'old':''],['trang',page>1?String(page):''],['xem',view.getAttribute('aria-pressed')==='true'?'list':'']]){if(value)url.searchParams.set(key,value);else url.searchParams.delete(key);}url.searchParams.delete('page');history.replaceState(null,'',url);
    }
    const initial=new URLSearchParams(location.search); search.value=initial.get('q')||'';category.value=initial.get('chu-de')||'';year.value=initial.get('nam')||'';order.value=initial.get('sap-xep')==='old'?'old':'new';page=Math.max(1,Number(initial.get('trang'))||1);view.setAttribute('aria-pressed',String(initial.get('xem')==='list'));
    search.addEventListener('input',()=>filter(true));[category,year,order].forEach(el=>el.addEventListener('change',()=>filter(true)));view.addEventListener('click',()=>{const active=view.getAttribute('aria-pressed')!=='true';view.setAttribute('aria-pressed',String(active));view.textContent=active?'Xem dạng lưới':'Xem dạng danh sách';filter();});
    const selected=initial.get('bai'), story=extra.find(s=>s.id===selected);
    if(story){directory.hidden=true;$('.news-page-banner').hidden=true;storyView.hidden=false;
      const nav=document.createElement('nav');nav.className='story-tools';nav.setAttribute('aria-label','Đường dẫn');const back=document.createElement('a');back.href=location.pathname;back.textContent='← Tin tức & sự kiện';nav.append(back);
      const copy=story.cloneNode(true);copy.removeAttribute('id');copy.setAttribute('data-reading-article','');const h=$('h2',copy),h1=document.createElement('h1');h1.textContent=h.textContent;h.replaceWith(h1);storyView.append(nav,copy);document.title=h1.textContent+' | Trường Kỹ thuật và Công nghệ';
      const related=document.createElement('aside');related.className='story-related';const title=document.createElement('h2');title.textContent='Đọc thêm';related.append(title);cards.filter(c=>c.dataset.category===story.dataset.category||c.dataset.category==='Trường Kỹ thuật và Công nghệ').slice(0,3).forEach(c=>{const link=$('h2 a',c).cloneNode(true);if(!link.href.includes('bai='+selected))related.append(link);});copy.append(related);
    }else{if(selected){const notice=document.createElement('p');notice.textContent='Không tìm thấy bài tóm lược này. Mời bạn tra cứu bản tin bên dưới.';directory.prepend(notice);}filter();}
  }
  // Reading tools also work on the existing server-rendered article pages.
  const article=$('[data-reading-article]');
  if(article){
    const tools=document.createElement('div');tools.className='story-tools';const button=document.createElement('button');button.type='button';button.textContent='Sao chép liên kết';const status=document.createElement('span');status.setAttribute('aria-live','polite');
    button.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(location.href);status.textContent='Đã sao chép liên kết.';}catch(_){status.textContent='Chọn và sao chép địa chỉ trên thanh trình duyệt.';}});tools.append(button,status);article.prepend(tools);
    const p=document.createElement('div');p.className='reading-progress';p.setAttribute('aria-hidden','true');document.body.append(p);
    let pending=false;const update=()=>{pending=false;const r=article.getBoundingClientRect();p.style.transform=`scaleX(${Math.max(0,Math.min(1,-r.top/Math.max(1,r.height-innerHeight)))})`;};window.addEventListener('scroll',()=>{if(!pending){pending=true;requestAnimationFrame(update);}},{passive:true});update();
  }
  const back=document.createElement('button');back.type='button';back.className='back-top';back.textContent='↑';back.setAttribute('aria-label','Về đầu trang');back.hidden=true;document.body.append(back);
  let scrollPending=false;window.addEventListener('scroll',()=>{if(scrollPending)return;scrollPending=true;requestAnimationFrame(()=>{back.hidden=window.scrollY<650;scrollPending=false;});},{passive:true});back.addEventListener('click',()=>window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));
})();
