// Personal financial disclosures: separate from FEC campaign finance.
const PF_HOUSE='https://disclosures-clerk.house.gov/FinancialDisclosure/ViewSearch',PF_SENATE='https://efdsearch.senate.gov/search/home/';
const PF_PAY='https://uscode.house.gov/us/usc/t5/partIII-subpartD-chapter53.html';
const PF_HOUSE_LEAD='https://history.house.gov/Congressional-Overview/Profiles/119th/',PF_SENATE_LEAD='https://www.senate.gov/senators/leadership.htm';
const pfEsc=s=>safeUS(s??'Not available');
const pfMoney=n=>Number.isFinite(n)?new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}).format(n):'Not available';
const pfRange=r=>Array.isArray(r)&&Number.isFinite(r[0])?(r[1]===null?'At least '+pfMoney(r[0]):pfMoney(r[0])+' – '+pfMoney(r[1])):'Not verified';
const pfValidRange=r=>Array.isArray(r)&&r.length===2&&Number.isSafeInteger(r[0])&&r[0]>=0&&(r[1]===null||Number.isSafeInteger(r[1])&&r[1]>=r[0]);
const pfTotal=rows=>!Array.isArray(rows)||!rows.every(r=>pfValidRange(r.range))?null:[rows.reduce((s,r)=>s+r.range[0],0),rows.some(r=>r.range[1]===null)?null:rows.reduce((s,r)=>s+r.range[1],0)];
function pfNet(a,l){return a&&l&&a[1]!==null&&l[1]!==null?[a[0]-l[1],a[1]-l[0]]:null}
const pfOfficialURL=u=>typeof u==='string'&&/^https:\/\/(disclosures-clerk\.house\.gov|efdsearch\.senate\.gov)\/[a-zA-Z0-9._/#?=&%-]*$/.test(u);
const pfSource=(u,l)=>pfOfficialURL(u)?link(pfEsc(u),pfEsc(l)):'Official link unavailable';
const pfOwners={SP:'Spouse',JT:'Joint',DC:'Dependent', 'Not designated':'Not designated in filing'};
const pfLeadership={'LA|Johnson, Mike':[223500,'Speaker'], 'LA|Scalise, Steve':[193400,'House majority leader'],'NY|Jeffries, Hakeem':[193400,'House minority leader'],'IA|Grassley, Chuck':[193400,'Senate president pro tempore'],'SD|Thune, John':[193400,'Senate majority leader'],'NY|Schumer, Charles E.':[193400,'Senate minority leader']};
function pfSalary(m){let x=pfLeadership[memberKey(m)];return '<div class="panel"><small>2026 statutory annual pay rate</small><h3>'+pfMoney(x?.[0]??174000)+'</h3><p>'+pfEsc(x?.[1]??'Standard member rate (not actual take-home income)')+'</p>'+link(PF_PAY,'Official 2026 pay schedule')+' · '+link(sen(m)?PF_SENATE_LEAD:PF_HOUSE_LEAD,'119th Congress leadership')+'</div>'}
let pfData=null,pfReviewed=null,pfView=null,pfToken=0;
async function pfLoad(){
 const read=async file=>{let r=await fetch('./'+file);if(!r.ok)throw Error('Unavailable');let j=await r.json();if(j.schema!==1)throw Error('Unknown schema');return j};
 const [a,b]=await Promise.allSettled([read('personal.json'),read('personal-reviewed.json')]);
 if(a.status==='fulfilled'&&a.value.years&&a.value.house&&a.value.senate)pfData=a.value;
 if(b.status==='fulfilled'&&b.value.records)pfReviewed=b.value;
}
function pfFilings(m){return Object.values(pfData?.years||{}).flatMap(y=>y.members?.[memberKey(m)]||[]).filter(f=>pfOfficialURL(f.url)).sort((a,b)=>b.year-a.year||String(b.filed).localeCompare(a.filed))}
function pfReport(m,files,year){let r=(pfReviewed?.records?.[memberKey(m)]||[]).find(r=>r.year===year);if(!r||!pfOfficialURL(r.source)||!files.some(f=>f.id===r.id))return null;
 // Do not present a stale reviewed annual report as current if any newer amendment
 // or annual report is indexed for that reporting year.
 if(files.some(f=>f.year===year&&['A','O'].includes(f.type)&&f.id!==r.id&&f.filed>=r.filed))return null;
 return r}
function pfRows(rows,source){return rows.map(r=>'<div class="why"><strong>'+pfEsc(r.name)+'</strong><p>'+pfEsc(r.kind)+' · '+pfEsc(pfOwners[r.owner]||r.owner)+(r.date?' · '+pfEsc(r.date):'')+'</p><strong>'+pfRange(r.range)+'</strong><p>'+pfSource(source+'#page='+Number(r.page),'Filing page '+Number(r.page))+'</p></div>').join('')}
function pfCoverageHTML(){let h=pfData?.house,s=pfData?.senate;return '<div class="panel"><h3>Disclosure coverage</h3><p>House filings indexed: '+(h?pfEsc(h.covered)+' of '+pfEsc(h.total):'Not available')+'<br>Senate filings indexed: '+(s?pfEsc(s.covered)+' of '+pfEsc(s.total):'Not available')+'</p><p>Index coverage is not verified asset-value coverage. '+pfEsc(h?.status)+'; '+pfEsc(s?.status)+'.</p><p>Normalized annual reports: '+Object.values(pfReviewed?.records||{}).flat().length+' reviewed record(s). Latest index attempt: '+pfEsc(pfData?.attempted)+'</p>'+pfSource(PF_HOUSE,'House disclosures')+' · '+pfSource(PF_SENATE,'Senate disclosures')+'</div>'}
function personalDirectoryUS(){pfView=null;show('<h2>Personal finances</h2><p>Official congressional financial disclosures, separate from campaign contributions.</p>'+pfCoverageHTML()+btn('Find any member','browseUS()'));if(!pfData)pfLoad().then(()=>{if(pfData&&$('modal').open&&$('bodytext').querySelector('h2')?.textContent==='Personal finances')personalDirectoryUS()})}
async function personalUS(i,section='Overview',year=null){let m=allSeats[i];if(!m||m.n==='Vacant')return;const ticket=++pfToken;
 setupUS(1);pfView={i,section,year};$('desk').innerHTML=btn('← Member record','member('+i+',true)')+'<div class="panel" id="pfLoading"><h2>Personal finances</h2><p>Loading official disclosure records…</p></div>';
 if(!pfData||!pfReviewed)await pfLoad();
 if(ticket!==pfToken||!$('desk').querySelector('#pfLoading'))return;
 pfRender(m,i,section,year);
}
function pfRender(m,i,section,year){
 let files=pfFilings(m),years=[...new Set(files.map(f=>f.year))].sort((a,b)=>b-a);year=year??years.find(y=>files.some(f=>f.year===y&&f.type==='O'))??years[0]??null;
 let report=pfReport(m,files,year),a=report?.assetsComplete?pfTotal(report.assets):null,l=report?.liabilitiesComplete?pfTotal(report.liabilities):null;
 let balance=pfNet(a,l),portal=sen(m)?PF_SENATE:PF_HOUSE;
 const missing='<p class="hint">No normalized, verified '+pfEsc(section.toLowerCase())+' data for this reporting year. Missing data is not zero. Read original official filings below.</p>';
 const tabs=['Overview','Assets','Income','Liabilities','Trades','History'].map(t=>btn(t,"personalUS("+i+",'"+t+"',"+JSON.stringify(year)+")")).join(' ');
 let body='';
 if(section==='Overview')body=pfSalary(m)+'<div class="panel"><small>Estimated disclosed net worth proxy · '+pfEsc(year)+'</small><h3>'+pfRange(balance)+'</h3><p>Calculated as disclosed asset range minus disclosed liability range. This is not actual personal net worth: filings can include spouse/family interests, omit exempt assets, and report debt from different dates.</p>'+(report?pfSource(report.source,'Official annual report'):'<p class="hint">Insufficient reviewed disclosure data.</p>')+'</div><div class="panel"><h3>Reported assets</h3><p>'+pfRange(a)+'</p><h3>Reported liabilities</h3><p>'+pfRange(l)+'</p></div>';
 if(section==='Assets')body=report?'<div class="panel"><h3>Reported holdings</h3><p>'+pfRange(a)+'</p><p>Individual stocks, funds, investment property and business interests where reported. Family names omitted. Ownership left unspecified when the filer did not designate it.</p>'+pfRows([...report.assets].sort((x,y)=>y.range[0]-x.range[0]),report.source)+'</div>':missing;
 if(section==='Income')body=pfSalary(m)+(report?.outsideIncome?'<div class="panel"><h3>Outside earned income</h3><p>'+pfEsc(report.outsideIncome.status)+'</p>'+pfSource(report.source+'#page='+report.outsideIncome.page,'Schedule C')+'<h3>Reported investment income by holding</h3>'+report.assets.map(a=>'<div class="why"><strong>'+pfEsc(a.name)+'</strong><p>'+pfEsc(pfOwners[a.owner]||a.owner)+' · '+(Array.isArray(a.investmentIncome)?pfRange(a.investmentIncome):pfEsc(a.investmentIncome))+'</p>'+pfSource(report.source+'#page='+a.page,'Schedule A page '+a.page)+'</div>').join('')+'</div>':missing);
 if(section==='Liabilities')body=report?'<div class="panel"><h3>Reported liabilities</h3>'+pfRange(l)+pfRows(report.liabilities,report.source)+'</div>':missing;
 if(section==='Trades')body=(report?'<div class="panel"><h3>Annual report transactions</h3>'+pfRows(report.transactions,report.source)+'</div>':missing)+'<div class="panel"><h3>Periodic transaction reports</h3>'+pfList(files.filter(f=>f.type==='P'))+'<p>Report links do not establish current ownership. Transaction values are not portfolio balances.</p></div>';
 if(section==='History')body='<div class="panel"><h3>All indexed filings</h3>'+pfList(files)+'</div>';
 $('desk').innerHTML=btn('← Member record','member('+i+',true)')+'<div class="panel"><small>'+pfEsc(description(m))+'</small><h2>'+pfEsc(displayName(m))+'</h2><h3>Personal finances</h3>'+pfSource(portal,'Search official financial disclosure records')+'<p>Separate from campaign finance.</p>'+btn('Campaign money →','openMoney('+i+',true)')+'</div><div class="panel"><div class="chips">'+tabs+'</div>'+(years.length?'<label for="pfYear">Reporting or index year</label><select id="pfYear" onchange="personalUS('+i+',\''+section+'\',Number(this.value))">'+years.map(y=>'<option '+(y===year?'selected ':'')+'value="'+y+'">'+y+'</option>').join('')+'</select>':'')+'</div>'+body+(section!=='History'?'<details class="panel"><summary>Official filings ('+files.length+')</summary>'+pfList(files)+'</details>':'')+pfCoverageHTML();
}
function pfList(files){return files.length?files.map(f=>'<p><strong>'+pfEsc(f.label)+'</strong><br>'+pfEsc(f.year)+' · Filed '+pfEsc(f.filed)+' · ID '+pfEsc(f.id)+'<br>'+pfSource(f.url,'Official filing')+'</p>').join(''):'<p>No matching indexed reports. This is not evidence that none were filed.</p>'}
