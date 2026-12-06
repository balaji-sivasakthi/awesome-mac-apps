'use strict';
// Curated Mac Apps marketplace: store-style browsing of catalog.json, with sponsors.json and site.json.

const ICONS={
  star:'<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
  spark:'<path d="m12 3 2 5.5L19.5 10 14 12l-2 5.5L10 12 4.5 10 10 8.5z"/><path d="M19 15v4m-2-2h4"/>',
  gift:'<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v8h14v-8M12 8v12M12 8S10.5 3.5 8 4.5 9 8 12 8Zm0 0s1.5-4.5 4-3.5S15 8 12 8Z"/>',
  code:'<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-2.5-13-3 16"/>',
  bookmark:'<path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4z"/>',
  plus:'<circle cx="12" cy="12" r="9"/><path d="M12 8v8m-4-4h8"/>',
  megaphone:'<path d="M3 10v4a1 1 0 0 0 1 1h3l7 4V5L7 9H4a1 1 0 0 0-1 1Zm15-2a5 5 0 0 1 0 8"/>',
  sidebar:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>',
  search:'<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
  pen:'<path d="m15 4 5 5M4 20l4-1 12-12a3 3 0 0 0-4-4L4 15z"/>',
  hammer:'<path d="m14 7 3-3 3 3-3 3m-3-3-9.5 9.5a2.1 2.1 0 0 0 3 3L17 10m-3-3 3 3"/>',
  brush:'<path d="M20 4 10 14m-3 0c-2 0-3 1.5-3 3.5S3 21 3 21s4.5.5 6-1 1.5-3.5 1-4.5"/>',
  spark2:'<path d="M12 3v4m0 10v4M3 12h4m10 0h4M6 6l2.5 2.5m7 7L18 18M6 18l2.5-2.5m7-7L18 6"/>',
  chat:'<path d="M20 12a7.5 7.5 0 0 1-11 6.6L4 20l1.4-4.5A7.5 7.5 0 1 1 20 12Z"/>',
  music:'<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
  bolt:'<path d="m13 2-9 12h7l-1 8 10-13h-7z"/>',
  folder:'<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2h8.5A1.5 1.5 0 0 1 21 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5z"/>',
  shield:'<path d="m12 3 8 3v6c0 4.5-3.5 7.8-8 9-4.5-1.2-8-4.5-8-9V6z"/>',
  globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.5 3.8 5.5 3.8 9S14.5 18.5 12 21c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3Z"/>',
  wallet:'<rect x="3" y="6" width="18" height="14" rx="2.5"/><path d="M16 13h2M3 10h18"/>',
  game:'<path d="M7.5 8h9a4.5 4.5 0 0 1 4.3 5.8l-.9 3a2.5 2.5 0 0 1-4.2 1L13.5 16h-3l-2.2 1.8a2.5 2.5 0 0 1-4.2-1l-.9-3A4.5 4.5 0 0 1 7.5 8ZM8 11v3m-1.5-1.5h3M15.5 12h.01M17.5 14h.01"/>',
  box:'<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9"/>',
  book:'<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20"/>'
};
const icon=name=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+(ICONS[name]||ICONS.box)+'</svg>';
document.querySelectorAll('[data-icon]').forEach(node=>node.innerHTML=icon(node.dataset.icon));

const $=id=>document.getElementById(id);
const REPO='https://github.com/balaji-sivasakthi/curated-mac-apps';
const PAGE=30;
const palettes=[['#5e9eff','#1f6fe5'],['#ff7a6b','#e5463c'],['#4cd7a0','#1fa874'],['#ffb340','#f08a00'],['#b28dff','#7c4dff'],['#5ad1e6','#1a9fc2'],['#ff86b4','#e2477f'],['#9aa3ad','#5f6873'],['#7fd35a','#3f9e2a'],['#6b7cff','#3a45d6']];
const specialIcons={'Raycast':['↗','#ff6b63','#e2373b'],'Obsidian':['◆','#a98bf5','#6a3fd1'],'Ghostty':['👻','#6f9ef0','#2f5fbf'],'IINA':['▶','#7fc4ff','#3a8de0'],'Maccy':['⌘','#b8bcc8','#80869a'],'Alfred':['⌘','#b98bff','#7444cf'],'Homebrew':['🍺','#ffc76b','#e8962b'],'Figma':['◉','#ff7b72','#e04d5f'],'Bitwarden':['▣','#5d93ff','#1f5fdd'],'Keka':['▤','#c4a888','#8f7457'],'Rectangle':['▥','#a7a3ff','#6a63e8'],'Zed':['Z','#5c6370','#2b2f36'],'Blender':['◐','#ffa64d','#e5701a']};
const priorities=['NotchDude','Raycast','Obsidian','Ghostty','Maccy','IINA','Alfred','Rectangle','Zed','Bitwarden','Figma','Keka','Homebrew','HandBrake','CotEditor','Visual Studio Code','Blender','Zotero','Joplin','iTerm2'];
const categoryIcons={'Developer tools':'hammer','Productivity':'bolt','Utilities':'box','Audio & video':'music','Design & creative':'brush','Writing & notes':'pen','AI tools':'spark2','Files & storage':'folder','Communication':'chat','Security & privacy':'shield','Browsers':'globe','Games':'game','Finance':'wallet','Resources':'book'};
const homeShelves=['Developer tools','Productivity','Utilities','Design & creative','Audio & video','Writing & notes','AI tools','Security & privacy'];
const filterTitles={new:'New',free:'Free',open:'Open Source',native:'Native Apps',cli:'CLI & Plugins'};
const validFilters=['all','free','open','native','cli','new'];

let apps=[],categories=[],filtered=[],limit=PAGE,toastTimer,searchTimer;
let sponsors={spotlight:null,featured:[]},site={analytics:{},newWindowDays:14};
let favorites=new Set();
try{const raw=JSON.parse(localStorage.getItem('awesome-mac-saved')||'[]');if(Array.isArray(raw))favorites=new Set(raw.filter(v=>typeof v==='string'))}catch{}

const query=new URLSearchParams(location.search);
const state={
  q:query.get('q')||'',
  category:query.get('category')||'',
  saved:query.get('view')==='saved',
  filter:validFilters.includes(query.get('filter'))?query.get('filter'):'all',
  sort:['az','za','new'].includes(query.get('sort'))?query.get('sort'):'featured'
};
$('search').value=state.q;$('sort').value=state.sort;

// ---------- helpers ----------
function el(tag,className,text){const node=document.createElement(tag);if(className)node.className=className;if(text!==undefined)node.textContent=text;return node}
function link(label,url,className=''){const a=el('a',className,label);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
function slug(text){return String(text).toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu,'-').replace(/^-|-$/g,'')}
function tracked(a,app,kind='click'){a.dataset.track=kind+'/'+slug(app.name);a.dataset.title=app.name;return a}
function track(path,title){try{window.goatcounter?.count?.({path,title,event:true})}catch{}}
function initAnalytics(){const code=site.analytics?.goatcounter;if(!code||!/^[a-z0-9-]+$/.test(code))return;window.goatcounter={path:()=>location.pathname||'/'};const script=document.createElement('script');script.async=true;script.src='https://gc.zgo.at/count.v4.js';script.integrity='sha384-nRw6qfbWyJha9LhsOtSb2YJDyZdKvvCFh0fJYlkquSFjUxp9FVNugbfy8q1jdxI+';script.crossOrigin='anonymous';script.dataset.goatcounter='https://'+code+'.goatcounter.com/count';document.head.append(script)}
function active(entry){return !!entry&&(!entry.until||Date.parse(entry.until+'T23:59:59')>=Date.now())}
function isNew(app){return !!app.added&&(Date.now()-Date.parse(app.added+'T00:00:00'))/864e5<=(site.newWindowDays||14)}
function isFree(app){return /free/i.test(app.availability)}
function displayPrice(app){if(app.availability==='See website')return 'Pricing on site';return app.availability}
function isSponsored(app){return (sponsors.featured||[]).some(e=>active(e)&&e.app===app.name)||(active(sponsors.spotlight)&&sponsors.spotlight.disclosure==='sponsored'&&sponsors.spotlight.app===app.name)}
function sponsoredApps(){return (sponsors.featured||[]).filter(active).map(e=>apps.find(a=>a.name===e.app)).filter(Boolean)}
function isHome(){return !state.q&&!state.category&&!state.saved&&state.filter==='all'}
function toast(message){$('toast').textContent=message;$('toast').classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.remove('visible'),2400)}
// Featured order: hand-picked first, then entries with known pricing, then open source, then A–Z.
function rank(a,b){const ap=priorities.indexOf(a.name),bp=priorities.indexOf(b.name);const r=(ap<0?999:ap)-(bp<0?999:bp);if(r)return r;const k=(b.availability!=='See website')-(a.availability!=='See website');if(k)return k;const s=!!b.source-!!a.source;if(s)return s;return a.name.localeCompare(b.name)}

// ---------- icons and app rows ----------
function appearance(app){if(specialIcons[app.name])return specialIcons[app.name];let sum=0;for(const c of app.name)sum+=c.codePointAt(0);return [app.name.replace(/[^\p{L}\p{N}]/gu,'').slice(0,1).toUpperCase()||'⌘',...palettes[sum%palettes.length]]}
function appIcon(app){
  if(app.icon){
    const img=el('img','app-icon');img.src=app.icon;img.alt='';img.loading='lazy';
    img.onerror=()=>{img.replaceWith(fallbackAppIcon(app))};
    return img
  }
  if(app.name==='NotchDude'){const img=el('img','app-icon');img.src='notchdude-logo.webp';img.alt='';return img}
  return fallbackAppIcon(app)
}
function fallbackAppIcon(app){
  const [glyph,top,bottom]=appearance(app);const node=el('span','app-icon',glyph);
  node.style.setProperty('--icon-top',top);node.style.setProperty('--icon-bottom',bottom);node.setAttribute('aria-hidden','true');return node
}
function fallbackIconUrl(app){
  const [glyph,top,bottom]=appearance(app);
  const label=String(glyph).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="'+top+'"/><stop offset="1" stop-color="'+bottom+'"/></linearGradient></defs><rect width="64" height="64" rx="14" fill="url(#g)"/><text x="32" y="43" text-anchor="middle" font-family="system-ui,sans-serif" font-size="29" font-weight="700" fill="white">'+label+'</text></svg>';
  return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)
}
function lockup(app,{sponsored=false}={}){
  const row=el('article','lockup');
  const main=el('button','lockup-main');main.setAttribute('aria-label',app.name+', details');main.addEventListener('click',()=>showDetail(app));
  const text=el('span','lockup-text');
  text.append(el('span','lockup-name',app.name),el('span','lockup-sub',app.description));
  const meta=el('span','lockup-meta');
  if(sponsored)meta.append(el('span','badge badge-ad','Sponsored'));else if(isNew(app))meta.append(el('span','badge badge-new','New'));
  meta.append(el('span','',app.source?app.category+' · Open source':app.category));
  text.append(meta);main.append(appIcon(app),text);
  const action=el('span','lockup-action');
  const visit=tracked(link('Visit',app.url,'pill'),app,sponsored?'sponsored-click':'click');visit.setAttribute('aria-label','Visit '+app.name+' website');
  action.append(visit,el('span','lockup-price',displayPrice(app)));
  row.append(main,action);return row
}
function shelf(title,subtitle,items,{onSeeAll,sponsored=false,rows=3}={}){
  const section=el('section','shelf');const head=el('div','shelf-head');const titles=el('div');
  titles.append(el('h2','',title));if(subtitle)titles.append(el('p','',subtitle));head.append(titles);
  if(onSeeAll){const more=el('button','see-all','See All');more.addEventListener('click',onSeeAll);head.append(more)}
  const rail=el('div','shelf-track'+(rows===1?' one-row':''));rail.append(...items.map(app=>lockup(app,{sponsored})));
  section.append(head,rail);return section
}

// ---------- rendering ----------
function renderHome(){
  const out=[];const ads=sponsoredApps();
  if(ads.length)out.push(shelf('Sponsored','Paid placements, labelled and time-limited.',ads,{sponsored:true,rows:1}));
  const fresh=apps.filter(isNew).sort((a,b)=>b.added.localeCompare(a.added)||a.name.localeCompare(b.name)).slice(0,12);
  if(fresh.length)out.push(shelf('New This Week','Just added to the collection.',fresh,{onSeeAll:()=>change({filter:'new',sort:'new'},true)}));
  out.push(shelf('Essentials','Apps people install first.',priorities.map(n=>apps.find(a=>a.name===n)).filter(Boolean).slice(0,12)));
  for(const category of homeShelves){
    const items=apps.filter(a=>a.category===category).sort(rank).slice(0,12);
    if(items.length)out.push(shelf(category,null,items,{onSeeAll:()=>change({category},true)}))
  }
  $('shelves').replaceChildren(...out)
}
function applyFilters(){
  const words=state.q.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  filtered=apps.filter(app=>{
    if(state.saved&&!favorites.has(app.id))return false;
    if(state.category&&app.category!==state.category)return false;
    if(state.filter==='open'&&!app.source)return false;
    if(state.filter==='free'&&!isFree(app))return false;
    if(state.filter==='native'&&!app.native)return false;
    if(state.filter==='cli'&&app.kind==='App')return false;
    if(state.filter==='new'&&!isNew(app))return false;
    const text=[app.name,app.description,app.category,...app.categories].join(' ').toLocaleLowerCase();
    return words.every(w=>text.includes(w))
  });
  filtered.sort((a,b)=>{
    if(state.sort==='az')return a.name.localeCompare(b.name);
    if(state.sort==='za')return b.name.localeCompare(a.name);
    if(state.sort==='new'){const d=(b.added||'').localeCompare(a.added||'');if(d)return d}
    if(state.q){const q=state.q.trim().toLocaleLowerCase(),an=a.name.toLocaleLowerCase(),bn=b.name.toLocaleLowerCase();const m=(bn===q)-(an===q)||(bn.startsWith(q))-(an.startsWith(q));if(m)return m}
    return rank(a,b)
  })
}
function renderList(){
  applyFilters();
  const pinned=(!state.q&&!state.saved&&state.filter==='all')?sponsoredApps().filter(a=>!state.category||a.category===state.category):[];
  const rest=filtered.filter(a=>!pinned.includes(a));
  $('app-grid').replaceChildren(...pinned.map(a=>lockup(a,{sponsored:true})),...rest.slice(0,limit).map(a=>lockup(a)));
  $('list-title').textContent=state.saved?'Saved':state.q?'Results for “'+state.q.trim()+'”':state.category||filterTitles[state.filter]||'All Apps';
  const n=filtered.length;
  $('list-sub').textContent=state.saved&&!n?'Apps you save appear here. They stay in this browser.':n.toLocaleString()+(n===1?' app':' apps')+(state.category&&state.filter!=='all'?' · '+filterTitles[state.filter]:'');
  $('empty-state').hidden=n!==0||state.saved;
  $('load-more').hidden=limit>=rest.length;
  document.querySelectorAll('[data-filter]').forEach(b=>{const on=b.dataset.filter===state.filter;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))})
}
function render(){
  const home=isHome();$('home').hidden=!home;$('list').hidden=home;
  if(!home)renderList();
  const navKey=state.saved?'saved':home?'discover':(!state.q&&!state.category&&['new','free','open'].includes(state.filter))?state.filter:'';
  document.querySelectorAll('.nav-item').forEach(b=>{const on=b.dataset.nav===navKey;b.classList.toggle('active',on);on?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current')});
  document.querySelectorAll('.category-button').forEach(b=>{const on=!state.saved&&state.category===b.dataset.category;b.classList.toggle('active',on);on?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current')});
  document.querySelectorAll('.saved-count').forEach(e=>e.textContent=favorites.size||'');
  const params=new URLSearchParams();
  if(state.q)params.set('q',state.q);if(state.category)params.set('category',state.category);if(state.saved)params.set('view','saved');
  if(state.filter!=='all')params.set('filter',state.filter);if(state.sort!=='featured')params.set('sort',state.sort);
  history.replaceState(null,'',location.pathname+(params.size?'?'+params:''))
}
function change(patch,toTop=false){
  Object.assign(state,patch);limit=PAGE;$('search').value=state.q;$('sort').value=state.sort;render();closeMenu();
  if(toTop)window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})
}

// ---------- detail sheet ----------
function showDetail(app){
  const box=$('detail-content');box.replaceChildren();
  const head=el('div','product-head'),titles=el('div');
  titles.append(el('h2','',app.name),el('p','',app.categories.join(' · ')));
  const actions=el('div','product-actions');
  actions.append(tracked(link('Visit Website',app.url,'pill pill-blue'),app,isSponsored(app)?'sponsored-click':'click'));
  if(app.store)actions.append(link('App Store',app.store,'pill'));
  if(app.source)actions.append(link('Source Code',app.source,'pill'));
  const saveBtn=el('button','pill',favorites.has(app.id)?'Saved':'Save');
  saveBtn.addEventListener('click',()=>{toggleSave(app);saveBtn.textContent=favorites.has(app.id)?'Saved':'Save'});
  actions.append(saveBtn);titles.append(actions);head.append(appIcon(app),titles);
  const info=el('dl','info-row');
  for(const [k,v] of [['Price',app.availability==='See website'?'On website':app.availability],['Category',app.category],['Type',app.kind==='App'?'Mac app':app.kind],...(app.source?[['Code','Open source']]:[])]){const c=el('div','info-cell');c.append(el('dt','',k),el('dd','',v));info.append(c)}
  box.append(head,info,el('p','product-body',app.description));
  if(isSponsored(app))box.append(el('p','product-note','This app has a paid, labelled placement on this site.'));
  box.append(el('p','product-note','Check the developer’s website for current pricing, system requirements, and installation instructions.'));
  $('detail-dialog').showModal()
}
function toggleSave(app){
  favorites.has(app.id)?favorites.delete(app.id):favorites.add(app.id);
  let persisted=true;try{localStorage.setItem('awesome-mac-saved',JSON.stringify([...favorites]))}catch{persisted=false}
  const saved=favorites.has(app.id);toast(saved?(persisted?'Saved':'Saved for this visit'):'Removed from Saved');
  if(state.saved)render();else document.querySelectorAll('.saved-count').forEach(e=>e.textContent=favorites.size||'')
}

// ---------- sidebar ----------
function initCategories(){
  const counts=new Map();for(const a of apps)counts.set(a.category,(counts.get(a.category)||0)+1);
  categories=Object.keys(categoryIcons).filter(c=>counts.has(c));
  $('categories').replaceChildren(...categories.map(category=>{
    const b=el('button','category-button');b.dataset.category=category;b.innerHTML=icon(categoryIcons[category]);
    b.append(el('span','',category),el('span','category-count',counts.get(category).toLocaleString()));
    b.addEventListener('click',()=>change({category,filter:'all',q:'',saved:false},true));return b
  }));
  $('submit-category').replaceChildren(...categories.filter(c=>c!=='Resources').map(c=>{const o=el('option','',c);o.value=c;return o}))
}
function closeMenu(){$('sidebar').classList.remove('open');$('scrim').classList.remove('open');$('menu-toggle').setAttribute('aria-expanded','false')}
function renderSpotlight(){
  const spot=sponsors.spotlight;if(!active(spot))return;const app=apps.find(a=>a.name===spot.app);if(!app)return;
  const paid=spot.disclosure==='sponsored';
  $('feature-label').textContent=(paid?'Sponsored':spot.disclosure==='house'?'From the maintainer':(spot.label||'In the spotlight')).toUpperCase();
  $('feature-name').textContent=app.name;$('feature-lockup-name').textContent=app.name;
  $('feature-tagline').textContent=spot.tagline||app.description;$('feature-chip').textContent=displayPrice(app);
  $('hero').setAttribute('aria-label','Open '+app.name);
  if(spot.image){$('feature-shot').src=spot.image;$('feature-shot').alt=spot.imageAlt||''}
  const featureIcon=$('feature-icon');
  featureIcon.onerror=()=>{featureIcon.onerror=null;featureIcon.src=fallbackIconUrl(app)};
  featureIcon.src=spot.icon||app.icon||(app.name==='NotchDude'?'notchdude-logo.webp':fallbackIconUrl(app));
  $('hero').dataset.app=app.name
}

// ---------- events ----------
document.querySelectorAll('.nav-item').forEach(b=>b.addEventListener('click',()=>{
  const k=b.dataset.nav,base={q:'',category:'',saved:false,filter:'all',sort:'featured'};
  change(k==='saved'?{...base,saved:true}:k==='new'?{...base,filter:'new',sort:'new'}:k==='discover'?base:{...base,filter:k},true)
}));
document.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>change({filter:b.dataset.filter})));
$('search').addEventListener('input',e=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>change({q:e.target.value,saved:false}),140)});
$('sort').addEventListener('change',e=>change({sort:e.target.value}));
$('load-more').addEventListener('click',()=>{limit+=PAGE;renderList()});
$('clear-filters').addEventListener('click',()=>change({q:'',category:'',filter:'all',saved:false}));
$('hero').addEventListener('click',()=>{const app=apps.find(a=>a.name===($('hero').dataset.app||'NotchDude'));if(app)showDetail(app)});
document.querySelectorAll('[data-submit]').forEach(b=>b.addEventListener('click',()=>{closeMenu();$('submit-dialog').showModal()}));
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target!==d)return;const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}));
$('about-open').addEventListener('click',()=>$('about-dialog').showModal());
$('menu-toggle').addEventListener('click',()=>{const open=$('sidebar').classList.toggle('open');$('scrim').classList.toggle('open',open);$('menu-toggle').setAttribute('aria-expanded',String(open))});
$('scrim').addEventListener('click',closeMenu);
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu();if(e.key==='/'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement?.tagName)&&!document.querySelector('dialog[open]')){e.preventDefault();$('search').focus()}});
addEventListener('scroll',()=>document.querySelector('.toolbar').classList.toggle('scrolled',scrollY>4),{passive:true});
document.addEventListener('click',e=>{const a=e.target.closest('a[data-track]');if(a)track(a.dataset.track,a.dataset.title)});
$('submit-form').addEventListener('submit',e=>{
  e.preventDefault();const d=new FormData(e.target);
  const body=['## App name',d.get('app'),'','## Official website',d.get('website'),'','## Purpose',d.get('description'),'','## Category',d.get('category'),'','## Pricing model',d.get('pricing'),'','## Affiliation',d.get('affiliation'),'','## Compatibility and installation',d.get('compatibility'),'','## Source code',d.get('source')||'Not provided','','Please include installation instructions and the source-code license (if applicable) before submitting.'].join('\n');
  const url=new URL(REPO+'/issues/new');url.searchParams.set('title','Add: '+d.get('app'));url.searchParams.set('body',body);
  window.open(url.href,'_blank','noopener,noreferrer');toast('Review your details on GitHub before posting.')
});

// ---------- start ----------
async function loadJson(path,fallback){try{const r=await fetch(path);return r.ok?await r.json():fallback}catch{return fallback}}
async function start(){
  $('page-date').textContent=new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'});
  const extras=Promise.all([loadJson('sponsors.json',sponsors),loadJson('site.json',site)]);
  try{
    const r=await fetch('catalog.json');if(!r.ok)throw new Error('Catalog unavailable');
    const catalog=await r.json();if(!Array.isArray(catalog.apps))throw new Error('Invalid catalog');
    apps=catalog.apps.filter(a=>/^https?:\/\//.test(a.url));
    [sponsors,site]=await extras;if(!Array.isArray(sponsors.featured))sponsors.featured=[];
    initAnalytics();favorites=new Set([...favorites].filter(id=>apps.some(a=>a.id===id)));
    initCategories();if(!categories.includes(state.category))state.category='';
    renderSpotlight();renderHome();$('loading').hidden=true;render()
  }catch{
    $('home').hidden=true;$('list').hidden=true;const box=$('loading');box.hidden=false;box.replaceChildren(el('p','','The app collection couldn’t load.'));
    const retry=el('button','pill pill-blue','Try Again');retry.addEventListener('click',()=>{box.textContent='Loading apps…';start()});box.append(retry)
  }
}
start();
