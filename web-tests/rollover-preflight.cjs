// Synthetic, offline 120th Congress acceptance fixture. Never publish fixture data.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fixture=JSON.parse(fs.readFileSync('docs/edition.json','utf8'));
fixture.official.houseDate='2027-01-03';fixture.official.checked='2027-01-03';fixture.official.votes=[];
fixture.official.house.find(r=>r.seat==='KY06').name='Zach Dembo';
fixture.official.house.find(r=>r.seat==='KY06').id='FIXTURE-DEMBO';
Object.assign(fixture.official.senate.find(r=>r.id==='M000355'),{name:'Andy Barr',id:'B001282',committees:[]});
fixture.revision='synthetic-test-only';
const e={},v={rmDistrict119:'KY-06'};
const RealDate=Date;class TestDate extends RealDate{constructor(...a){super(...(a.length?a:['2027-01-03T17:00:01Z']))}static now(){return +new RealDate('2027-01-03T17:00:01Z')}}
const c=vm.createContext({Date:TestDate,window:{scrollTo(){}},setInterval(){},fetch:async()=>({ok:true,json:async()=>fixture}),console,document:{addEventListener(){},getElementById:id=>e[id]??={value:'',innerHTML:'',querySelectorAll(){return[]},querySelector(){return{}},showModal(){},close(){},scrollIntoView(){}}},localStorage:{getItem:k=>v[k]??null,setItem:(k,t)=>v[k]=t,removeItem:k=>delete v[k]}});
for(const [,k] of fs.readFileSync('docs/index.html','utf8').matchAll(/<script src="?([a-z]+\.js)/g))vm.runInContext(fs.readFileSync('docs/'+k,'utf8'),c,{filename:k});
const run=x=>vm.runInContext(x,c);
(async()=>{
 run('decide(orderUS[0],"Yes")');const saved=run('mine(issues[orderUS[0]])');
 await run('checkUS()');
 run('congress()');
 const expected=['Zach Dembo','Andy Barr','Rand Paul'];for(const n of expected)assert(e.desk.innerHTML.includes(n),`My Reps missing ${n}`);
 assert(!e.desk.innerHTML.includes('Mitch McConnell'),'Prior officeholder cannot appear as current senator');
 run('browseUS()');e.lookUS.value='KY';run('searchUS()');for(const n of expected)assert(e.matchesUS.innerHTML.includes(n),`Browse all missing ${n}`);
 assert(!e.matchesUS.innerHTML.includes('Mitch McConnell'));
 assert.equal(run('districtCode()'),'KY-06');assert.equal(run('mine(issues[orderUS[0]])'),saved);
 assert.equal(run('ledger[364].votes["KY|Barr, Andy"]'),'Yes','119th House vote must remain archived with its actual chamber/person');
 console.log('Post-noon official roster, browse, private votes and historical roll fixture passed');
})().catch(e=>{console.error(e);process.exitCode=1});
