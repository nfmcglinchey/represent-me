/* Government records only. User ballots remain separate from the bill catalog. */
let rmCatalogRequest=0,rmCatalog=null,rmCatalogMeta=null;
const rmCode=(r)=>r.type.toUpperCase()+' '+r.number;
function rmCatalogLink(url,label){
 return /^https:\/\/(www\.)?(congress\.gov|govinfo\.gov)\//.test(url)?link(url,label):'';
}
async function rmGetJSON(path){
 const r=await fetch(path,{cache:'no-store'});if(!r.ok)throw Error('Record unavailable');return r.json();
}
async function legislationUS(term){
 const request=++rmCatalogRequest;
 show('<h2>Official legislation</h2><p>Loading the official catalog…</p>');
 try{
  const m=await rmGetJSON('./legislation.json');
  if(m.schema!==1||!m.terms)throw Error('Invalid catalog');
  const selected=String(term||m.current);
  if(!/^\d{3}$/.test(selected)||!m.terms[selected])throw Error('Congress unavailable');
  const c=await rmGetJSON('./legislation/'+selected+'/index.json');
  if(c.schema!==1||String(c.congress)!==selected||!Array.isArray(c.records)||c.records.length!==m.terms[selected].count)throw Error('Invalid catalog');
  if(request!==rmCatalogRequest||!$('modal').open)return;
  rmCatalog=c;rmCatalogMeta=m;
  show('<h2>Official legislation</h2><p>Library of Congress bill status and official CRS summaries, distributed by the Government Publishing Office. These records are separate from reviewed ballots.</p><label>Congress<select id="legTerm" onchange="legislationUS(this.value)">'+Object.keys(m.terms).sort().reverse().map(t=>'<option '+(t===selected?'selected ':'')+'value="'+t+'">'+t+'</option>').join('')+'</select></label><p>'+c.records.length.toLocaleString()+' measures · '+(c.withheld?.length||0)+' incomplete records withheld · source checked '+safeUS(m.terms[selected].verified)+'</p><label>Search bills and resolutions<input id="legSearch" type="search" placeholder="Bill number or subject" oninput="rmCatalogResults()"></label><label>Status<select id="legStatus" onchange="rmCatalogResults()"><option value="">All measures</option><option value="law">Law citation assigned</option><option value="summary">Official summary available</option></select></label><div id="legResults"></div>');
  rmCatalogResults();
 }catch{if(request===rmCatalogRequest&&$('modal').open)show('<h2>Official legislation</h2><p>The verified catalog is not available. Connect to the internet and try again; no status is inferred.</p>'+rmCatalogLink('https://www.congress.gov/','Browse Congress.gov'))}
}
function rmCatalogResults(page=0){
 const q=$('legSearch').value.toLowerCase().trim(),status=$('legStatus').value;
 const compact=q.replace(/[^a-z0-9]/g,'');
 const found=rmCatalog.records.filter(r=>(!q||[r.title,r.latest,rmCode(r)].some(x=>x.toLowerCase().includes(q))||rmCode(r).toLowerCase().replace(/[^a-z0-9]/g,'').includes(compact)&&!!compact)&&(!status||(status==='law'?r.laws.length:r.summary)));
 const start=page*30;
 $('legResults').innerHTML='<p>'+found.length.toLocaleString()+' results</p>'+found.slice(start,start+30).map(r=>'<div class="why"><small>'+safeUS(rmCode(r))+' · '+safeUS(r.date)+'</small><h3>'+safeUS(r.title)+'</h3><p>'+safeUS(r.latest)+'</p><button onclick="rmLegDetail(\''+r.id+'\')">Official record →</button></div>').join('')+
 (page?'<button onclick="rmCatalogResults('+(page-1)+')">Previous</button>':'')+(start+30<found.length?'<button onclick="rmCatalogResults('+(page+1)+')">Next</button>':'');
}
async function rmLegDetail(id){
 const row=rmCatalog?.records.find(r=>r.id===id);
 if(!row||!/^([a-z]+)-\d+\.json$/.test(row.file))return;
 const term=rmCatalog.congress,request=++rmCatalogRequest;
 show('<h2>Official legislation</h2><p>Loading '+safeUS(rmCode(row))+'…</p>');
 try{
  const records=await rmGetJSON('./legislation/'+term+'/'+row.file);
  const r=records.find(x=>x.id===id);
  if(!r||r.congress!==term||r.type!==row.type||r.number!==row.number)throw Error('Mismatched record');
  if(request!==rmCatalogRequest||!$('modal').open)return;
  const esc=safeUS;
  show('<button onclick="legislationUS('+term+')">‹ Back to catalog</button><small>'+esc(rmCode(r))+'</small><h2>'+esc(r.title)+'</h2><p>'+esc(r.date)+' · '+esc(r.latest)+'</p>'+
   '<h3>Enactment</h3><p>'+(r.laws.length?r.laws.map(l=>esc(l.join(' '))).join(' · '):'No law citation in this record; enactment is not independently established.')+'</p>'+
   '<h3>Official CRS summaries by version</h3>'+(r.summaries.length?r.summaries.map(s=>'<div class="why"><small>'+esc(s[0])+' · '+esc(s[1])+' · '+esc(s[2])+'</small><p>'+esc(s[3])+'</p></div>').join(''):'<p>No official summary supplied.</p>')+
   '<h3>Legislative actions</h3>'+r.actions.map(a=>'<p><b>'+esc(a[0])+'</b> '+esc(a[1])+'</p>').join('')+
   '<h3>Text versions</h3>'+(r.versions.length?r.versions.map(v=>'<p>'+esc(v[0])+' '+esc(v[1])+' '+v[2].map(u=>rmCatalogLink(u,'Official text')).join(' · ')+'</p>').join(''):'<p>No validated text link in this record.</p>')+
   '<h3>Amendments</h3>'+(r.amendments.length?r.amendments.map(a=>'<p>'+esc(a[0].toUpperCase()+' '+a[1]+' '+a[2])+'</p>').join(''):'<p>No amendment listed in this record.</p>')+
   '<p>'+rmCatalogLink(r.url,'Congress.gov')+' · '+rmCatalogLink(r.source,'GovInfo source XML')+'</p>');
 }catch{if(request===rmCatalogRequest&&$('modal').open)show('<h2>Record unavailable</h2><p>No legislative status inferred.</p><button onclick="legislationUS('+term+')">Return to catalog</button>')}
}
