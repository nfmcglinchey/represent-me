/* Local-only portable history. Never sends choices, district, or tallies over a network. */
(function(root){
'use strict';
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.getPrototypeOf(o)===Object.prototype;
const id=k=>/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,150}$/.test(k)&&!['__proto__','constructor','prototype'].includes(k);
const map=(o,valid)=>plain(o)&&Object.keys(o).length<=10000&&Object.entries(o).every(([k,v])=>id(k)&&valid(v));
const ballot=v=>v===null||v==='Yes'||v==='No';
const kind=k=>k==='rcChoices3'||k==='rmLessons'||k==='rmWatchUS'?'map':k==='rollcheck-ky22'?'legacy':k==='rmDistrict119'||/^rmDistrict\d+$/.test(k)?'district':/^rmPoll3-[A-Za-z0-9_.:-]{1,200}$/.test(k)?'poll':null;
function validate(k,v){
 if(typeof v!=='string'||v.length>1000000||!kind(k))return false;
 if(kind(k)==='district')return /^[A-Z]{2}-\d{2}$/.test(v);
 try{const p=JSON.parse(v);
 if(k==='rcChoices3')return map(p,ballot);
 if(k==='rmLessons')return map(p,x=>x===1);
 if(k==='rmWatchUS')return map(p,x=>typeof x==='string'&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(x));
 if(kind(k)==='legacy')return plain(p)&&Object.keys(p).every(x=>['d','v'].includes(x))&&Number.isInteger(p.d)&&p.d>=0&&p.d<6&&Array.isArray(p.v)&&p.v.length===2&&p.v.every(ballot);
 if(kind(k)==='poll')return Array.isArray(p)&&p.length===2&&p.every(x=>Number.isInteger(x)&&x>=0&&x<=1e7);
 }catch{}
 return false;
}
function snapshot(s){const records={};for(let i=0;i<s.length;i++){const k=s.key(i);if(!kind(k))continue;const v=s.getItem(k);if(!validate(k,v))throw Error('Unsupported saved record: '+k+'. Nothing was exported.');records[k]=v;}return JSON.stringify({format:'represent-me-private-history',version:1,records});}
function plan(s,raw,replace=false){
 if(typeof raw!=='string'||raw.length>5000000)throw Error('Backup too large.');
 const b=JSON.parse(raw);if(!plain(b)||b.format!=='represent-me-private-history'||b.version!==1||!plain(b.records)||Object.keys(b.records).length>10000)throw Error('Not a Represent Me history backup.');
 const writes={},conflicts=[];
 for(const [k,v] of Object.entries(b.records)){
  if(!validate(k,v))throw Error('Invalid or unknown record: '+k);
  const old=s.getItem(k);
  if(old===null){writes[k]=v;continue;}
  if(!validate(k,old))throw Error('Unsupported existing record: '+k+'. No changes applied.');
  if(old===v)continue;
  if(kind(k)==='map'||kind(k)==='legacy'){
   const a=JSON.parse(old),b=JSON.parse(v);
   if(kind(k)==='legacy'){
    const merged={d:a.d,v:a.v.slice()};if(a.d!==b.d){conflicts.push(k+' district');if(replace)merged.d=b.d;}
    b.v.forEach((x,i)=>{if(x===null)return;if(merged.v[i]!==null&&merged.v[i]!==x){conflicts.push(k+' vote '+(i+1));if(!replace)return;}merged.v[i]=x;});writes[k]=JSON.stringify(merged);
   }else{
    const merged={...a};for(const [key,x] of Object.entries(b)){if(Object.hasOwn(a,key)&&a[key]!==x){conflicts.push(k+' '+key);if(!replace)continue;}merged[key]=x;}writes[k]=JSON.stringify(merged);
   }
  }else{conflicts.push(k);if(replace)writes[k]=v;}
 }
 return {writes,conflicts};
}
function apply(s,p){const originals=Object.entries(p.writes).map(([k])=>[k,s.getItem(k)]);try{for(const [k,v] of Object.entries(p.writes))s.setItem(k,v);}catch(e){for(const [k,v] of originals){try{if(v===null)s.removeItem(k);else s.setItem(k,v);}catch{}}throw Error('Storage error. Reopen your previous backup before retrying.');}}
const api={snapshot,plan,apply,validate};
if(typeof module==='object'&&module.exports){module.exports=api;return;}
root.rmTransfer=api;
document.addEventListener('DOMContentLoaded',()=>{
 const header=document.querySelector('header .toplinks');if(!header)return;
 const b=document.createElement('button');b.textContent='History';b.type='button';header.append(b);
 b.addEventListener('click',()=>{
  const body=document.getElementById('bodytext');body.replaceChildren();
  const title=document.createElement('h2');title.textContent='Private history transfer';body.append(title);
  const desc=document.createElement('p');desc.textContent='Move votes, district, followed bills, lessons and saved comparison tallies between your browser and app. The backup contains private choices. Keep it on your own device and do not share it.';body.append(desc);
  const area=document.createElement('textarea');area.rows=7;area.style.width='100%';area.setAttribute('aria-label','Private backup text');body.append(area);
  const status=document.createElement('p');status.setAttribute('role','status');
  const button=(label,fn)=>{const el=document.createElement('button');el.type='button';el.textContent=label;el.style.margin='6px';el.onclick=()=>{try{fn()}catch(e){status.textContent=e.message;}};body.append(el);};
  button('Create backup',()=>{area.value=snapshot(localStorage);area.select();status.textContent='Copy this text to your own device, or save a private file.';});
  button('Save backup file',()=>{const raw=snapshot(localStorage);const url=URL.createObjectURL(new Blob([raw],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='represent-me-private-history.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  const file=document.createElement('input');file.type='file';file.accept='.json,application/json';file.setAttribute('aria-label','Open private history file');file.onchange=async()=>{try{if(file.files[0].size>5000000)throw Error('Backup too large.');area.value=await file.files[0].text();status.textContent='Backup loaded. Review and merge.';}catch(e){status.textContent=e.message;}};body.append(file);
  button('Review and merge',()=>{const p=plan(localStorage,area.value);let replace=false;if(p.conflicts.length){replace=confirm(p.conflicts.length+' conflicting saved values. OK replaces conflicts with backup choices; Cancel keeps this device’s choices and merges non-conflicting records.');}const final=plan(localStorage,area.value,replace);if(confirm('Apply '+Object.keys(final.writes).length+' saved records and reload?')){apply(localStorage,final);location.reload();}});
  body.append(status);document.getElementById('modal').showModal();
 });
});
})(typeof window==='object'?window:globalThis);
