'use strict';
// Renders sponsorship plans from site.json. A plan without a checkout link falls back to the sponsorship request form.
(async()=>{
const $=id=>document.getElementById(id);
const fallback='https://github.com/balaji-sivasakthi/awesome-mac-apps/issues/new?template=sponsorship.yml';
const get=async path=>{try{const r=await fetch(path);return r.ok?await r.json():null}catch{return null}};
const [site,catalog]=await Promise.all([get('site.json'),get('catalog.json')]);
if(catalog&&Array.isArray(catalog.apps)){$('stat-apps').textContent=catalog.apps.length.toLocaleString();$('stat-cats').textContent=new Set(catalog.apps.map(a=>a.category)).size}
const ad=site?.advertise||{};const contact=/^https:\/\//.test(ad.contact||'')?ad.contact:fallback;$('contact-link').href=contact;
const code=site?.analytics?.goatcounter;
if(code&&/^[a-z0-9-]+$/.test(code)){window.goatcounter={path:()=>location.pathname||'/'};const s=document.createElement('script');s.async=true;s.src='https://gc.zgo.at/count.js';s.dataset.goatcounter='https://'+code+'.goatcounter.com/count';document.head.append(s)}
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
const plans=(Array.isArray(ad.plans)?ad.plans:[]).map(plan=>{
 const card=el('article','ad-plan');card.append(el('h2','',plan.name),el('p','',plan.summary));
 const list=el('ul');for(const item of plan.includes||[])list.append(el('li','',item));card.append(list);
 const price=el('div','ad-price',plan.price||'Ask for pricing');card.append(price);
 const paid=/^https:\/\//.test(plan.checkout||'');
 const url=paid?plan.checkout:contact+(contact.includes('?')?'&':'?')+'plan='+encodeURIComponent(plan.id||'');
 const a=el('a','button '+(paid?'button-dark':''),paid?'Book '+plan.name+' ↗':'Request '+plan.name+' ↗');a.href=url;a.target='_blank';a.rel='noopener noreferrer';
 a.addEventListener('click',()=>{try{window.goatcounter?.count?.({path:'advertise/'+(plan.id||'plan'),title:plan.name,event:true})}catch{}});
 card.append(a);return card});
$('plans').replaceChildren(...plans);
})();
