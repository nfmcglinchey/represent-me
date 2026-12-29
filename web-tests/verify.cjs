const fs=require("fs"),vm=require("vm"),a=require("assert")
let e={},v={}
const c=vm.createContext({window:{scrollTo(){}},setInterval(){},fetch:async()=>({ok:true,json:()=>JSON.parse(fs.readFileSync("docs/edition.json"))}),console,document:{addEventListener(){},getElementById:id=>e[id]??={value:'',querySelectorAll(){return []},querySelector(){return {outerHTML:this.innerHTML}},showModal(){},close(){},scrollIntoView(){}}},localStorage:{getItem:k=>v[k],setItem:(k,x)=>v[k]=x}})
for(let [,k] of fs.readFileSync('docs/index.html','utf8').matchAll(/<script src="?([a-z]+\.js)/g))vm.runInContext(fs.readFileSync('docs/'+k,'utf8'),c,{filename:k})
const run=x=>vm.runInContext(x,c)
a(run('allSeats.filter(m=>m.n!=="Vacant").every(m=>{const html=traditionRecord(m);return html.includes("Political traditions")&&!/undefined|NaN/.test(html)})'))
a(run('allSeats.some(m=>traditionRecord(m).includes("Closest overlap in this sample:"))'))
a(run('traditionRecord(repsUS.find(m=>m.st==="DC")).includes("Too few comparable votes")'))
a(run('traditionRecord(sensUS[0]).includes("Official roll call")&&traditionRecord(sensUS[0]).includes("This sample lacks enough evidence")'))
a(run('!localSeat'));a(run('new Set(repsUS.map(seatKey)).size')===441)
a(run('sensUS.length===100 && orderUS.length===14 && new Set(orderUS).size===14'))
a(run('orderUS.every(i=>issues[i].open||issues[i].rolls.length)'))
a(run('issues.find(b=>b.key==="s4668").version==="119-s4668-house-amendments"'))
a(run('issues.find(b=>b.key==="s6088").version==="119-s6088-senate-engrossed"'))
a(run('ledger[382].total.join(",")==="331,0,0,101" && ledger[382].party.R.join(",")==="166,0" && ledger[382].party.D.join(",")==="165,0" && ledger[382].party.I.join(",")==="0,0"'))
a(run('ledger[382].votes["KY|Guthrie, Brett"]==="Yes" && ledger[382].votes["KY|Barr, Andy"]==="Not voting"'))
a(run('ledger[364].total.join(",")==="218,205,0,9" && ledger[333].total.join(",")==="71,27,0,2"'))
a(run('ledger[364].party.R.join(",")==="191,21" && ledger[364].party.D.join(",")==="26,184" && ledger[364].party.I.join(",")==="1,0"'))
a(run('ledger[333].party.R.join(",")==="46,5" && ledger[333].party.D.join(",")==="24,21" && ledger[333].party.I.join(",")==="1,1"'))
a(run('ledger[364].votes["KY|Barr, Andy"]==="Yes" && ledger[333].votes["KY|Paul, Rand"]==="No" && ledger[333].votes["KY|McConnell, Mitch"]==="Not voting"'))
a(run('allSeats.every(m=>voteUS(m,issues[0])===null)'))
a(run('ledger[190].votes["GA|Scott, Austin"]==="Yes"'))
a(run('new Set(allSeats.filter(m=>m.n!=="Vacant").map(memberKey)).size===allSeats.filter(m=>m.n!=="Vacant").length'))
run('positions.hr1520="Yes";positions.hr2347="No";home(4);recordGuide()')
a(!e.bodytext.innerHTML.includes('undefined'))
for(let i of [12,13]){
 a(run('mine(issues['+i+'])===null'))
 run('detail('+i+')');a(e.desk.innerHTML.includes('excluded from agreement'))
 run('decide('+i+',"No")');a(run('mine(issues['+i+'])==="No"'))
 run('decide('+i+',null)');a(run('mine(issues['+i+'])===null'))
}
run('detail(19)');a(e.desk.innerHTML.includes('S. 6088'))
run('decide(19,"No")');a(run('mine(issues[19])==="No"'));a(e.desk.innerHTML.includes('331 yes · 0 no · 101 not voting'));run('decide(19,null)')
for(const [k,r] of Object.entries(run('ledger'))){
 const missing=({190:10,1372:2,270:2,305:1,332:1})[k]||0
 const values=Object.values(r.votes)
 a.strictEqual(values.length+missing,r.total.reduce((a,b)=>a+b),k)
 for(let [i,vote] of ['Yes','No','Present','Not voting'].entries()){
  a(values.filter(v=>v===vote).length<=r.total[i],k)
  if(i<2)a.strictEqual(Object.values(r.party).reduce((n,p)=>n+p[i],0),r.total[i],k)
 }
 a(run('Object.keys(ledger['+k+'].votes).every(key=>allSeats.some(m=>memberKey(m)===key && (sen(m)?"Senate":"House")===ledger['+k+'].chamber) || (key==="CO|Boebert, Lauren" && ledger['+k+'].chamber==="House"))'))
}
run('decide(orderUS[0],null)')
a(run('ballotItemsUS(0).includes(orderUS[0])&&!ballotItemsUS(2).includes(orderUS[0])'))
run('decide(orderUS[0],"Yes");home()')
a(run('!ballotItemsUS(0).includes(orderUS[0])&&ballotItemsUS(2).includes(orderUS[0])'))
a(!e.desk.innerHTML.includes('data-ballot='+run('orderUS[0]')+'>'))
run('decide(orderUS[0],"No");home(2)')
a(run('mine(issues[orderUS[0]])==="No"&&ballotItemsUS(2).includes(orderUS[0])'))
run('decide(orderUS[0],null);home()')
a(run('ballotItemsUS(0).includes(orderUS[0])&&!ballotItemsUS(2).includes(orderUS[0])'))
run('historic().forEach(j=>decide(j,"No"));home();orderUS.forEach(j=>decide(j,"No"))')
a(run('ballotItemsUS(0).length===0&&historic().every(j=>ballotItemsUS(2).includes(j))'))
run('home()');a(e.desk.innerHTML.includes('all caught up'))
a(run('allSeats.every(m=>scoreUS(m)[0]===orderUS.filter(i=>voteUS(m,issues[i])==="No").length)'))
run('orderUS.forEach(j=>decide(j,"Yes"))')
for(let i=0;i<441;i++){
run('localSeat=repsUS['+i+'];region=localSeat.st;remember();home();congress();account();team().forEach((m,i)=>{member(i);openMoney(i)});')
a(run("titles[region]?team().length===1:team().length===3"))
for(let j of run('orderUS')){run('detail('+j+')');if(/undefined|NaN|\[object Object\]/.test(e.desk.innerHTML)||!e.desk.innerHTML.includes('What could happen next'))throw Error(i+' '+j)}
}
run('libraryUS.forEach((x,i)=>{quizUS(i);quizUS(i,x[3]);if($("bodytext").innerHTML.includes("undefined"))throw Error(i)});ideasUS.forEach((x,i)=>ideasUS.forEach((y,j)=>ideaUS(i,j)));exploreUS();home()')
a(e.desk.innerHTML.includes('Today’s question'))
setImmediate(()=>{run('updatesUS()');a(e.bodytext.innerHTML.includes('What changed'));if(run('edition?.official')){a(e.bodytext.innerHTML.includes('Official roll calls'));run('showOfficialUS(0)');a(e.bodytext.innerHTML.includes('Official XML'));run('directoryOfficialUS()');a(e.bodytext.innerHTML.includes('House districts'))}console.log('All locations, quiz items, comparison pairs and feed passed')})
// The FEC reclassified Morrison’s committee from House to Senate. Maintain the
// Colorado 4 became vacant December 21, reducing current House coverage by one.
a(run('financeReports.length>=531 && new Set(financeReports.map(r=>r.committee)).size===financeReports.length'))
a(run('sensUS.every(m=>reportUS(m)) && repsUS.filter(m=>financeSeat(m)!=="MN-03"&&reportUS(m)).length>=431'))
a(run('repsUS.find(m=>seatKey(m)==="CO-04").n==="Vacant" && !financeReports.some(r=>r.seat==="CO-04")'))
a(run('!financeReports.some(r=>r.id==="H4MN03118"&&r.committee==="C00856062")'))
a(run('financeCard(repsUS.find(m=>financeSeat(m)==="MN-03")).includes("Senate principal campaign committee")'))
a(run('evidence(issues.find(b=>b.key==="hr11270")).includes("congressional-bill-h-r-11270-signed-into-law")'))
a(run('financeReports.every(r=>passesFinance(r,financeMember(r)))'))
a(run('financeReports.every(r=>{const m=financeMember(r);return [{gross:r.gross+1},{refunds:r.refunds+1},{individual:null},{parts:[null,...r.parts.slice(1)]},{end:"invalid"},{member:"Other"}].every(change=>!passesFinance({...r,...change},m))})'))
for(let i=0;i<541;i++){
 run('openMoney('+i+',true)')
 const html=e.desk.innerHTML
 a(!/undefined|NaN|VoteDash|DEMO_KEY/.test(html))
 if(html.includes('Awaiting verification'))a(!html.includes('$'))
 else a(html.includes('No current officeholder')||html.includes('Check the FEC report'))
}
console.log('Finance summaries, withheld states and reconciliation checks passed')
// Data Health must show only recorded values and escape source errors.
const healthSample={schema:1,history:[{runId:'123',tests:'passed',result:'partial',finance:{withheld:[{member:'<script>',seat:'KY-06',reason:'unmatched'}]},congress:{status:'verified'}}],sources:{'House Clerk':'verified'},unresolved:['Pending legislation']}
const health=run('healthHTMLUS('+JSON.stringify(healthSample)+')')
a(health.includes('Data Health')&&health.includes('Not recorded')&&health.includes('&lt;script&gt;')&&!health.includes('<script>'))
a(health.includes('actions/runs/123')&&health.includes('Pending legislation'))
console.log('Maintenance health rendering and missing timestamp checks passed')
const officialRoll={congress:119,session:2,chamber:'House',number:1,date:'2026-01-01',question:'On passage',title:'Example',measure:'HR 1',totals:[1,1,0,1],members:[['A1','Member A','KY','R','Yea'],['B2','Member B','KY','D','Nay'],['C3','Member C','KY','I','Not Voting']]};
const expr=JSON.stringify(officialRoll);
a(run('(()=>{const r='+expr+',key=rmVoteKey(r),scores=rmOfficialScores([r],{[key]:"Yes"});return scores.length===2&&scores.find(s=>s.id==="A1").matched===1&&scores.find(s=>s.id==="B2").matched===0&&rmVoteKey({...r,question:"On amendment"})!==key})()'));
a(run('(()=>{const r='+expr+';return rmOfficialScores([r],{}).length===0&&!rmCanVote({...r,totals:null})})()'));
console.log('Official roll comparisons use exact questions, stable IDs and exclude absent votes')

// Personal disclosures never substitute campaign totals or missing values for wealth.
for(let i=0;i<541;i++){run('member('+i+',true)');a(e.desk.innerHTML.includes('Personal finances →')===run('allSeats['+i+'].n!=="Vacant"'))}
a(run('pfNet(null,[0,0])===null && pfOfficialURL(PF_SENATE) && pfOfficialURL(PF_HOUSE)'))
console.log('Personal disclosure links and unverified wealth states passed')
