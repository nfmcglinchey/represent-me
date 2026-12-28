let rmPolicy=null;
async function rmPolicyUS(){
 show('<h2>Regulatory and policy monitoring</h2><p>Loading Federal Register data…</p>');
 try{
  const r=await rmGetJSON('./policy.json');if(r.schema!==1||!r.checked||!Array.isArray(r.records))throw Error('No verified data');
  if(!$('modal').open)return;rmPolicy=r;
  show('<h2>Regulatory and policy monitoring</h2><p>Federal Register metadata, including rules, proposals and notices. These records document agency actions, not proof that a law was implemented or achieved its goals. The GPO PDF is the official legal edition.</p><p>Source checked '+safeUS(r.checked)+'</p><label>Search regulatory records<input id="rmPolicySearch" type="search" oninput="rmPolicyResults()"></label><div id="rmPolicyResults"></div>');
  rmPolicyResults();
 }catch{if($('modal').open)show('<h2>Regulatory and policy monitoring</h2><p>No verified maintenance report currently available.</p>'+link('https://www.federalregister.gov/','Federal Register')+' · '+link('https://www.gao.gov/','Government Accountability Office'))}
}
function rmPolicyResults(page=0){
 const q=$('rmPolicySearch').value.toLowerCase().trim(),rows=rmPolicy.records.filter(r=>[r.title,r.type,...r.agencies].some(s=>s.toLowerCase().includes(q)));
 $('rmPolicyResults').innerHTML='<p>'+rows.length+' records in retained window</p>'+rows.slice(page*25,page*25+25).map(r=>'<div class="why"><small>'+safeUS(r.date+' · '+r.type)+'</small><h3>'+safeUS(r.title)+'</h3><p>'+safeUS(r.agencies.join(', '))+'</p><p>'+safeUS(r.abstract)+'</p>'+rmCatalogLink(r.pdf,'Official GovInfo publication')+'</div>').join('')+(page?'<button onclick="rmPolicyResults('+(page-1)+')">Previous</button>':'')+((page+1)*25<rows.length?'<button onclick="rmPolicyResults('+(page+1)+')">Next</button>':'')+'<p>'+link('https://www.gao.gov/','Independent GAO oversight reports')+'</p>';
}
