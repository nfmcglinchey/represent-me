const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let elements={};let c=vm.createContext({console,Intl,Number,localStorage:{getItem(){},setItem(){}},window:{scrollTo(){}},document:{addEventListener(){},getElementById:id=>elements[id]??={value:'',innerHTML:'',querySelectorAll(){return[]},querySelector(){return{}},showModal(){},close(){},scrollIntoView(){}}},setInterval(){},fetch:async()=>{throw Error('offline')}});
for(let [,k] of fs.readFileSync('docs/index.html','utf8').matchAll(/<script src="?([a-z]+\.js)/g))vm.runInContext(fs.readFileSync('docs/'+k,'utf8'),c,{filename:k});
let run=s=>vm.runInContext(s,c);
run('pfData='+fs.readFileSync('docs/personal.json','utf8')+';pfReviewed='+fs.readFileSync('docs/personal-reviewed.json','utf8')+';pfSenate='+fs.readFileSync('docs/senate-personal.json','utf8'));
assert.equal(run('pfMoney(174000)'),'$174,000');
assert.equal(run('pfRange(pfNet([100,200],[50,150]))'),'-$50 – $150');
assert.equal(run('pfNet([100,null],[50,150])'),null);
assert.equal(run('pfTotal([{range:[50,10]}])'),null);
assert.equal(run('pfOfficialURL("https://evil.example/")'),false);
assert.equal(run('pfOfficialURL("https://disclosures-clerk.house.gov.evil.example/")'),false);
assert(run('pfSalary(repsUS.find(m=>m.n==="Johnson, Mike")).includes("$223,500")'));
assert(run('pfSalary(sensUS.find(m=>m.n==="Thune, John")).includes("$193,400")'));
run('var m=repsUS.find(m=>m.n==="Barr, Andy"),f=pfFilings(m),r=pfReport(m,f,2025)');
assert.equal(run('r.assets.length'),59);
assert.equal(run('pfRange(pfTotal(r.assets))'),'$956,059 – $2,767,000');
assert.equal(run('pfRange(pfNet(pfTotal(r.assets),pfTotal(r.liabilities)))'),'-$43,941 – $2,266,999');
assert.equal(run('pfReport(m,[...f,{year:2025,type:"A",id:"999999",filed:"2026-12-29"}],2025)'),null);
for(const s of ['Overview','Assets','Income','Liabilities','Trades','History','Family & Employment','Business Interests','Federal Contracts','Legislative Connections']){
 run('pfRender(m,allSeats.indexOf(m),'+JSON.stringify(s)+',2025)');
 assert(elements.desk.innerHTML.includes('Personal finances')&&!elements.desk.innerHTML.includes('NaN'),s);
}
run('pfRender(sensUS[0],allSeats.indexOf(sensUS[0]),"Overview",null)');
assert(elements.desk.innerHTML.includes('Insufficient reviewed disclosure data'));
console.log('Personal wealth ranges, open-ended values, role pay, source validation, amendment withholding, all six sections and missing-state passed.');

run('var g=repsUS.find(m=>m.n==="Gillen, Laura"),gr=pfReport(g,pfFilings(g),2025)');
assert.equal(run('pfRange(pfNet(pfTotal(gr.assets),pfTotal(gr.liabilities)))'),'-$27,989 – $1,194,995');
assert.equal(run('gr.transactions.length'),5);
console.log('Second reviewed annual report and annual transactions passed');

assert.deepEqual(JSON.parse(run('JSON.stringify(pfTotal([],true))')),[0,0]);
assert.equal(run('pfTotal([])'),null);
assert(run('pfHistory(m,f,[2025,2023]).includes("2024")'));
console.log('Historical chart, missing year, explicit none and unknown passed');

assert.equal(run('pfRange(pfNetBounds([100,null],[50,150]))'),'At least -$50');
assert.equal(run('pfRange(pfNetBounds([100,200],[50,null]))'),'At most $150');
run('var sp=sensUS.find(m=>m.n==="Paul, Rand"),sf=pfFilings(sp),sr=pfReport(sp,sf,2025)');
assert.equal(run('sr.assets.length'),50);
run('pfRender(sp,allSeats.indexOf(sp),"Family & Employment",2025)');
assert(elements.desk.innerHTML.includes('X Corp')&&elements.desk.innerHTML.includes('Skyhorse Publishing')&&!elements.desk.innerHTML.includes('NaN'));
console.log('Senate real source, one-sided ranges and family income rendering passed');

assert.deepEqual(JSON.parse(run('JSON.stringify(pfInflation([-100,100],2024))')),[-103,103]);
assert.equal(run('pfInflation([100,null],2024)'),null);
assert.equal(run('pfInflation([100,200],2026)'),null);
assert.equal(run('pfReport(sp,[...sf,{year:null,type:"A",id:"pending",filed:"2026-12-29"}],2025)'),null);
run('var b=sensUS.find(m=>m.n==="Baldwin, Tammy"),br=pfReport(b,pfFilings(b),2025)');
assert.equal(run('br.assets.length'),4);
assert.equal(run('br.assetsComplete'),false);
run('pfRender(b,allSeats.indexOf(b),"Income",2025)');
function incomeSections(html){
 const anchor='<h3>Reported investment income by holding</h3>',outside='<h3>Reported outside income and sources</h3>';
 assert(html.indexOf(outside)>=0&&html.indexOf(anchor)>html.indexOf(outside));
 return [html.slice(html.indexOf(outside),html.indexOf(anchor)),html.slice(html.indexOf(anchor),html.indexOf('<details class="panel">'))];
}
let [outside,investment]=incomeSections(elements.desk.innerHTML);
assert(outside.includes('Wisconsin Retirement System')&&outside.includes('$5,947.16'));
assert(!investment.includes('$5,947.16')&&investment.includes('Summit Credit Union'));
run('pfRender(sp,allSeats.indexOf(sp),"Income",2025)');
[outside,investment]=incomeSections(elements.desk.innerHTML);
assert(outside.includes('Skyhorse Publishing')&&outside.includes('X Corp'));
assert(!investment.includes('X Corp')&&investment.includes('German American Bank'));
run('var p=repsUS.find(m=>m.n==="Pappas, Chris");pfRender(p,allSeats.indexOf(p),"Income",2025)');
[outside,investment]=incomeSections(elements.desk.innerHTML);
assert(outside.includes('Uber Technologies')&&outside.includes('Not verified'));
assert(!investment.includes('<strong>Uber Technologies</strong>')&&!investment.includes('Spouse Salary')&&investment.includes('Bank of America Checking'));
console.log('Outside income and source-only spouse rows are separated from investment income');
console.log('BLS adjusted bounds, unknown-year amendments and real Senate pension income passed');
