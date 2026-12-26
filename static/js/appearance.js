/* Shared appearance tokens; loaded in <head> before paint. */
(() => {
  'use strict';
  const key = 'vinhuni_appearance_v1';
  const defaults = {scheme:'light', accent:'cet', season:'auto'};
  const options = {scheme:['light','dark','system'],accent:['cet','navy','emerald','blue','plum','burgundy'],season:['auto','spring','summer','autumn','winter']};
  const palettes = {
    cet:['#7b1b2c','#611522','#f8ecef','#f1b6c1'], navy:['#25456a','#193553','#edf2f8','#b3cee9'],
    emerald:['#24634e','#194b3b','#edf6f1','#a4d8bf'],blue:['#2e5491','#234273','#edf2fa','#b8cff5'],
    plum:['#714469','#583451','#f6eef5','#dfb8d8'],burgundy:['#743648','#5a2837','#f8eef1','#e6b7c4']
  };
  const root=document.documentElement, system=matchMedia('(prefers-color-scheme: dark)');
  let settings={...defaults};
  const read=()=>{let saved={};try{saved=JSON.parse(localStorage.getItem(key)||'{}')||{};}catch(_){} for(const name of Object.keys(defaults))settings[name]=options[name].includes(saved[name])?saved[name]:defaults[name];};
  const apply=()=>{
    const dark=settings.scheme==='dark'||(settings.scheme==='system'&&system.matches), p=palettes[settings.accent];
    root.dataset.appearance=dark?'dark':'light'; root.dataset.accent=settings.accent;
    root.style.colorScheme=dark?'dark':'light';
    for(const [name,value] of Object.entries({'--color-primary':dark?p[3]:p[0],'--color-primary-fill':p[0],'--color-primary-hover':p[1],'--color-primary-soft':dark?'#29333c':p[2],'--color-on-primary':'#fff','--color-focus':dark?p[3]:p[0]}))root.style.setProperty(name,value);
  };
  window.VinhUniAppearance={get:()=>({...settings}),set(name,value){if(!options[name]?.includes(value))return;settings[name]=value;try{localStorage.setItem(key,JSON.stringify(settings));}catch(_){}apply();window.dispatchEvent(new CustomEvent('appearancechange'));},reset(){settings={...defaults};try{localStorage.removeItem(key);}catch(_){}apply();window.dispatchEvent(new CustomEvent('appearancechange'));}};
  read();apply();system.addEventListener('change',apply);
  addEventListener('storage',event=>{if(event.key===key||event.key===null){read();apply();window.dispatchEvent(new CustomEvent('appearancechange'));}});
})();
