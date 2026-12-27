const financeSeat=m=>sen(m)?m.st+'-S':seatKey(m)
const financeMember=r=>allSeats.find(m=>m.n===r.member&&financeSeat(m)===r.seat)
let coverageCache
function coverageUS(){
 if(coverageCache)return coverageCache
 const people=allSeats.filter(m=>m.n!=='Vacant')
 const counts=group=>group.filter(m=>reportUS(m)).length+' of '+group.length
 const gaps=people.filter(m=>!reportUS(m))
 return coverageCache='<div class=panel><small>National coverage · Congress</small><h3>'+counts(people)+' officeholders</h3><p>House and delegates · '+counts(people.filter(m=>!sen(m)))+'<br>Senate · '+counts(people.filter(sen))+'</p>'+btn('Find any member','browseUS()')+'<details><summary>Coverage and exceptions</summary><p>Vacant seats are excluded. Each profile covers one identified principal campaign committee. Its registered office may differ from the member’s current seat. Reporting periods vary. Check the dates before comparing.</p>'+gaps.map(m=>btn(displayName(m)+' · '+description(m),'openMoney('+allSeats.indexOf(m)+',true)')).join('')+'<p>We check candidate and committee identifiers, principal committee designations, report dates, contribution categories, refunds and net amounts. We count identical committee reports only once.</p>'+link('https://www.fec.gov/data/browse-data/?tab=bulk-data','FEC source files')+'</details></div>'
}
function reportUS(m){
 const a=financeReports.filter(r=>r.member===m.n&&r.seat===financeSeat(m))
 return a.length===1&&passesFinance(a[0],m)?a[0]:null
}
function passesFinance(r,m){
 const date=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s
 const fits=(parts,n,total)=>Array.isArray(parts)&&parts.length===n&&Number.isSafeInteger(total)&&Array.from(parts).every(v=>Number.isSafeInteger(v))&&parts.reduce((a,b)=>a+b,0)===total
 return !!r&&!!m&&m.n!=="Vacant"&&r.member===m.n&&r.seat===financeSeat(m)&&/^[HS]\d[A-Z]{2}\d{5}$/.test(r.id)&&r.id.slice(2,4)===m.st&&/^C\d{8}$/.test(r.committee)&&!!r.title&&r.net===r.gross-r.refunds&&
 date(r.start)&&date(r.end)&&date(r.checked)&&r.start>='2024-11-01'&&r.end>='2025-01-01'&&r.end>=r.start&&r.end<='2026-12-31'&&r.checked>=r.end&&r.checked<=dayUS()&&
 fits(r.parts,5,r.gross)&&fits(r.returns,3,r.refunds)&&r.parts[0]+r.parts[1]===r.individual
}
function financeCard(m){
 const r=reportUS(m)
 const dollars=c=>(c/100).toLocaleString('en-US',{style:'currency',currency:'USD'})
 const row=(label,n)=>'<div class="receipt row"><span>'+label+'</span><strong>'+dollars(n)+'</strong></div>'
 const search=link(fecCandidate(m),'Search official FEC records')
 if(!r){
  const morrison=m.n==='Morrison, Kelly'&&financeSeat(m)==='MN-03'
  const convertedCommittee={
   'GA-13|Blair, Everton':'H6GA13062',
   'MT-01|Zinke, Ryan':'H4MT01041',
   'NJ-12|Watson Coleman, Bonnie':'H4NJ12149',
   'TX-32|Johnson, Julie':'H4TX32089'
  }[financeSeat(m)+'|'+m.n]
  const explanation=morrison
   ?'The FEC now lists the former House committee as a Senate principal campaign committee. We withheld its prior House figures.'
   :m.n==='Van Drew, Jefferson'&&m.st==='NJ'
    ?'Individual contributions did not reconcile with the reported breakdown.'
    :convertedCommittee
     ?'The FEC reports that the principal campaign committee converted to a political action committee. A verified principal campaign summary is unavailable here.'
     :'We could not confirm a principal campaign report for this member.'
  const designationSource=morrison?'https://www.fec.gov/data/committee/C00856062/?cycle=2026':convertedCommittee?'https://www.fec.gov/data/candidate/'+convertedCommittee+'/?cycle=2026':null
  return '<h3>Awaiting verification</h3><p>'+explanation+' No balance is assumed.</p>'+search+(designationSource?' · '+link(designationSource,'FEC designation record'):'')
 }
 const source='https://www.fec.gov/data/committee/'+r.committee+'/?cycle=2026'
 return '<small>FEC · '+(r.id[0]==='S'?'Senate':'House')+' campaign · '+r.committee+'</small><h3>'+safeUS(r.title)+'</h3>'+
 (r.id[0]!== (sen(m)?'S':'H')?'<p class=hint>The campaign filing covers a different office from the seat held today.</p>':'')+
 '<p>Report covers '+r.start+' through '+r.end+'<br>Checked '+r.checked+'</p>'+
 (Date.parse(r.checked)-Date.parse(r.end)>90*86400000?'<p class=hint>This filing period ended more than 90 days before our review. Check later filings or committee status before comparing.</p>':'')+
 (Date.parse(dayUS())-Date.parse(r.checked)>86400000?'<p class=hint>Review overdue. Check the FEC for newer filings.</p>':'')+
 (r.returns.some(x=>x<0)||r.refunds>r.gross?'<p class=hint>Refunds are shown as filed. They may include adjustments or refunds of earlier contributions.</p>':'')+
 row('Contributions before refunds',r.gross)+row('Contribution refunds',r.refunds)+row('Contributions after refunds',r.gross-r.refunds)+
 '<details><summary>Where contributions came from</summary>'+['Individuals · itemized','Individuals · unitemized','Party committees','Other committees','Candidate'].map((name,i)=>row(name,r.parts[i])).join('')+'</details>'+
 '<details><summary>Refunds by source</summary>'+['Individuals','Party committees','Other committees'].map((name,i)=>row(name,r.returns[i])).join('')+'</details>'+
 '<p>These categories add up to the FEC totals for this period. Contributions exclude loans, transfers and outside spending. The after-refund amount is calculated here.</p>'+link(source,'Check the FEC report')+' · '+link('https://www.fec.gov/data/candidate/'+r.id+'/?cycle=2026','Candidate '+r.id)+
 '<h3>Who donated?</h3><p>A complete donor list is unavailable. The FEC reports some individual gifts as a combined amount. Open the report and select an itemized category to inspect disclosed contributions.</p>'+link('https://www.fec.gov/data/receipts/?committee_id='+r.committee+'&two_year_transaction_period=2026','Explore itemized receipts at the FEC')
}
