'use strict';
// Renders sponsorship plans from site.json. A plan without a checkout link opens an email to advertise.email, or the GitHub sponsorship form when no email is set.
(async()=>{
const $=id=>document.getElementById(id);
const fallback='https://github.com/balaji-sivasakthi/curated-mac-apps/issues/new?template=sponsorship.yml';
const get=async path=>{try{const r=await fetch(path);return r.ok?await r.json():null}catch{return null}};
const [site,catalog]=await Promise.all([get('site.json'),get('catalog.json')]);
if(catalog&&Array.isArray(catalog.apps)){$('stat-apps').textContent=catalog.apps.length.toLocaleString();$('stat-cats').textContent=new Set(catalog.apps.map(a=>a.category)).size}
const ad=site?.advertise||{};const email=/^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(ad.email||'')?ad.email:'';
const contact=/^https:\/\//.test(ad.contact||'')?ad.contact:fallback;
// With an email set, requests open the visitor's mail app with the plan prefilled; otherwise they use the GitHub form.
const mail=plan=>'mailto:'+email+'?subject='+encodeURIComponent('Sponsorship: '+(plan?plan.name:'Curated Mac Apps'))+'&body='+encodeURIComponent((plan?'Option: '+plan.name+'\n':'')+'App name:\nOfficial website:\nPreferred start date:\nTagline (under 60 characters):\n');
const request=plan=>email?mail(plan):contact+(contact.includes('?')?'&':'?')+(plan?'plan='+encodeURIComponent(plan.id||''):'');
$('contact-link').href=request(null);if(email){$('contact-link').textContent='Email '+email;$('contact-link').removeAttribute('target')}
const code=site?.analytics?.goatcounter;
if(code&&/^[a-z0-9-]+$/.test(code)){window.goatcounter={path:()=>location.pathname||'/'};const s=document.createElement('script');s.async=true;s.src='https://gc.zgo.at/count.v4.js';s.integrity='sha384-nRw6qfbWyJha9LhsOtSb2YJDyZdKvvCFh0fJYlkquSFjUxp9FVNugbfy8q1jdxI+';s.crossOrigin='anonymous';s.dataset.goatcounter='https://'+code+'.goatcounter.com/count';document.head.append(s)}
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
const plans=(Array.isArray(ad.plans)?ad.plans:[]).map(plan=>{
 const card=el('article','ad-plan');card.append(el('h2','',plan.name),el('p','',plan.summary));
 const list=el('ul');for(const item of plan.includes||[])list.append(el('li','',item));card.append(list);
 const price=el('div','ad-price',plan.price||'Ask for pricing');card.append(price);
 const paid=/^https:\/\//.test(plan.checkout||'');
 const url=paid?plan.checkout:request(plan);
 const a=el('a','button '+(paid?'button-dark':''),paid?'Book '+plan.name+' ↗':'Request '+plan.name+' ↗');a.href=url;if(!url.startsWith('mailto:')){a.target='_blank';a.rel='noopener noreferrer'}
 a.addEventListener('click',()=>{try{window.goatcounter?.count?.({path:'advertise/'+(plan.id||'plan'),title:plan.name,event:true})}catch{}});
 card.append(a);return card});
$('plans').replaceChildren(...plans);
})();
