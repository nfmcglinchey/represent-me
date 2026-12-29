const assert=require('node:assert/strict'),http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const {chromium,webkit,devices}=require('playwright');
const root=path.resolve(__dirname,'../docs');
let offline=false;
const mime={'.html':'text/html','.js':'application/javascript','.json':'application/json','.css':'text/css','.png':'image/png','.svg':'image/svg+xml','.webmanifest':'application/manifest+json'};
const server=http.createServer((q,r)=>{if(offline){q.socket.destroy();return}const u=new URL(q.url,'http://localhost'),f=u.pathname.slice('/review/'.length)||'index.html';if(!u.pathname.startsWith('/review/')||f.includes('..')||f.includes('/'))return r.writeHead(404).end();try{r.setHeader('Content-Type',mime[path.extname(f)]||'application/octet-stream');r.end(fs.readFileSync(path.join(root,f)))}catch{r.writeHead(404).end()}});
(async()=>{await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const url='http://127.0.0.1:'+server.address().port+'/review/';
for(const [name,engine] of process.env.LOCAL_CHROMIUM?[['chromium',chromium]]:[['chromium',chromium],['webkit',webkit]]){
 const browser=await engine.launch({headless:true,...(process.env.LOCAL_CHROMIUM?{executablePath:process.env.LOCAL_CHROMIUM,args:['--no-sandbox']}: {})});
 try{
 const ctx=await browser.newContext({...devices['iPhone 13']});const page=await ctx.newPage();let errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto(url);await page.locator('.libertyLead').waitFor();
 await page.locator('#loc').click();await page.locator('#regionPick').selectOption('KY');await page.locator('#seatPick').selectOption('KY-06');await page.locator('#savePlace').click();
 await page.locator('.libertyLead button').click();await page.locator('#voteArea').getByRole('button',{name:'Yes',exact:true}).click();await page.locator('#voteArea').getByText('You voted yes').waitFor();
 const saved=await page.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')]));
 const find=async name=>{await page.locator('#tabMore').click();await page.getByRole('button',{name:'Find a member',exact:true}).click();await page.getByRole('textbox',{name:'Search members'}).fill(name);await page.getByRole('button',{name,exact:true}).click();await page.getByRole('button',{name:'Personal finances →'}).click();await page.getByRole('heading',{name:'Personal finances',exact:true}).waitFor();};
 await find('Andy Barr');await page.getByText('$956,059 – $2,767,000',{exact:true}).waitFor();
 assert(await page.getByText('-$43,941 – $2,266,999',{exact:true}).isVisible());
 for(const tab of ['Assets','Income','Liabilities','Trades','History']){await page.getByRole('button',{name:tab,exact:true}).click();await page.getByRole('heading',{name:{Assets:'Reported holdings',Income:'Reported outside income and sources',Liabilities:'Reported liabilities',Trades:'Annual report transactions',History:'All indexed filings'}[tab],exact:true}).waitFor();}
 assert(await page.locator('[role=img][aria-label^=Range]').count()>0);
 await page.getByRole('button',{name:'Overview',exact:true}).click();assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 if(process.env.PF_SCREENSHOT){await page.screenshot({path:process.env.PF_SCREENSHOT,fullPage:true})}
 await page.getByRole('button',{name:'Campaign money →',exact:true}).click();await page.getByRole('heading',{name:'Campaign contributions',exact:true}).waitFor();
 await find('Rand Paul');await page.getByRole('button',{name:'Family & Employment',exact:true}).click();await page.getByText('X Corp',{exact:true}).waitFor();await page.getByRole('button',{name:'Business Interests',exact:true}).click();assert(await page.getByText('Alchemy, LLC',{exact:true}).count()>0);await page.getByRole('button',{name:'Federal Contracts',exact:true}).click();await page.getByText(/No independently verified entity-to-award matches/).waitFor();await page.getByRole('button',{name:'Legislative Connections',exact:true}).click();await page.getByText(/No independently documented link/).waitFor();assert(await page.getByRole('link',{name:/Search official financial disclosure records/}).getAttribute('href')==='https://efdsearch.senate.gov/search/home/');
 await page.locator('#tabMore').click();await page.getByRole('button',{name:'Personal finances',exact:true}).click();await page.locator('#bodytext').getByRole('heading',{name:'Disclosure coverage'}).waitFor();await page.locator('#close').click();
 await page.waitForFunction(()=>navigator.serviceWorker.controller!==null);offline=true;await page.goto(url+'?offline=1',{waitUntil:'domcontentloaded'});await page.locator('.libertyLead').waitFor();await find('Andy Barr');await page.getByText('$956,059 – $2,767,000',{exact:true}).waitFor();offline=false;
 assert.equal(await page.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')])),saved);
 assert.deepEqual(errors,[]);await ctx.close();console.log(name+': real profile, all finance sections, source links, campaign separation, Senate missing state, offline profile and private history passed.');
 }finally{offline=false;await browser.close()}
}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close());
