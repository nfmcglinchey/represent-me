const assert=require('node:assert/strict'),http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const {chromium,webkit,devices}=require('playwright');
const root=path.resolve(__dirname,'../docs'),old=process.env.OLD_DOCS;
const out=path.resolve('review-screenshots');fs.mkdirSync(out,{recursive:true});
let assets=root,networkDown=false;
const types={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.webmanifest':'application/manifest+json'};
const server=http.createServer((q,r)=>{if(networkDown){q.socket.destroy();return;}const u=new URL(q.url,'http://localhost');if(!u.pathname.startsWith('/review/')){r.writeHead(404).end();return;}const n=u.pathname.slice(8)||'index.html';if(n.includes('..')||(n.includes('/')&&!/^legislation\/\d{3}\/(index|[a-z]+-\d+)\.json$/.test(n))){r.writeHead(404).end();return;}try{r.setHeader('Content-Type',types[path.extname(n)]||'application/octet-stream');r.end(fs.readFileSync(path.join(assets,n)));}catch{r.writeHead(404).end();}});
(async()=>{await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const url='http://127.0.0.1:'+server.address().port+'/review/';
for(const [name,engine] of [['chromium',chromium],['webkit',webkit]]){const browser=await engine.launch({headless:true});try{
  const options={...devices['iPhone 13']};delete options.defaultBrowserType;
  const ctx=await browser.newContext(options);const p=await ctx.newPage();const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto(url);
  await p.locator('.libertyLead').waitFor();assert.deepEqual(await p.locator('#dock button').allTextContents(),['Bills','My Reps','My Votes','More']);assert.equal(await p.locator('#tabVote').getAttribute('aria-current'),'page');
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'horizontal overflow');
  await p.screenshot({path:path.join(out,name+'-bills.png')});
  await p.locator('#loc').click();await p.locator('#regionPick').selectOption('KY');await p.locator('#seatPick').selectOption('KY-06');await p.locator('#savePlace').click();assert.equal(await p.evaluate(()=>localStorage.getItem('rmDistrict119')),'KY-06');
  await p.locator('.libertyLead button').click();await p.locator('#voteArea').getByRole('button',{name:'Yes',exact:true}).click();
  await p.locator('#voteArea').getByText('You voted yes').waitFor();const saved=await p.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')]));
  await p.screenshot({path:path.join(out,name+'-vote.png')});await p.reload();await p.locator('#tabSaved').click();assert(await p.locator('#desk .ballots .panel').count()>0);
  await p.locator('#tabCongress').click();await p.locator('#desk').getByText(/Andy Barr/).first().waitFor();await p.screenshot({path:path.join(out,name+'-reps.png')});
  await p.locator('#tabMore').click();await p.getByRole('button',{name:'Back up or restore my history'}).click();await p.getByRole('button',{name:'Create backup'}).click();const backup=await p.getByRole('textbox',{name:'Private backup text'}).inputValue();assert(backup.includes('KY-06'));await p.locator('#close').click();
  const restore=await browser.newContext(options);const q=await restore.newPage();await q.goto(url);await q.locator('#tabMore').click();await q.getByRole('button',{name:'Back up or restore my history'}).click();await q.getByRole('textbox',{name:'Private backup text'}).fill(backup);q.on('dialog',d=>d.accept());await q.getByRole('button',{name:'Review and merge'}).click();await q.waitForFunction(()=>localStorage.getItem('rmDistrict119')==='KY-06');assert.equal(await q.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')])),saved);await restore.close();
  await p.locator('#tabMore').click();await p.getByRole('button',{name:'Campaign finance'}).click();await p.locator('#desk').getByText(/Campaign/).first().waitFor();await p.locator('#tabMore').click();await p.getByRole('button',{name:'Civic education'}).click();await p.getByRole('heading',{name:'Learn',exact:true}).waitFor();
  await p.locator('#tabMore').click();await p.getByRole('button',{name:'Official legislation'}).click();
  const meta=JSON.parse(fs.readFileSync(path.join(root,'legislation.json')));
  if(meta.terms[String(meta.current)]){
    await p.locator('#legSearch').waitFor({timeout:30000});
    const catalog=JSON.parse(fs.readFileSync(path.join(root,'legislation',String(meta.current),'index.json')));
    assert(catalog.records.length===meta.terms[String(meta.current)].count);
    const first=catalog.records[0];
    await p.locator('#legSearch').fill(first.type+' '+first.number);
    await p.locator('#legResults').getByRole('button',{name:'Official record →'}).first().click();
    await p.getByRole('heading',{name:'Official CRS summaries by version'}).waitFor();
    assert(await p.getByRole('heading',{name:'Enactment'}).isVisible());
  }else await p.getByText('The verified catalog is not available.',{exact:false}).waitFor();
  await p.locator('#close').click();
  await p.locator('#tabMore').click();await p.getByRole('button',{name:'Official roll-call comparisons'}).click();
  await p.getByRole('heading',{name:'Official roll-call comparisons'}).waitFor();
  await p.getByRole('button',{name:'View official question →'}).first().click();
  await p.getByRole('heading',{name:'Official result'}).waitFor();
  await p.locator('#close').click();
  await p.waitForFunction(()=>navigator.serviceWorker.controller!==null);if(name==='webkit')networkDown=true;else await ctx.setOffline(true);await p.goto(url+'?offline-review=1',{waitUntil:'domcontentloaded'});await p.locator('.libertyLead').waitFor();assert.equal(await p.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')])),saved);networkDown=false;await ctx.setOffline(false);await ctx.close();
  if(old){assets=path.resolve(old);const upgrade=await browser.newContext(options);const u=await upgrade.newPage();await u.goto(url);await u.waitForFunction(()=>navigator.serviceWorker.controller!==null);await u.evaluate(([votes,district])=>{if(votes)localStorage.setItem('rcChoices3',votes);localStorage.setItem('rmDistrict119',district);},JSON.parse(saved));assets=root;await u.evaluate(async()=>{const reg=await navigator.serviceWorker.getRegistration();await reg.update()});await u.waitForFunction(async()=>!!(await navigator.serviceWorker.getRegistration()).waiting,{},{timeout:30000});await u.locator('#refresh').click();await u.locator('#dock button').last().waitFor();await u.waitForFunction(()=>document.querySelector('#dock button:last-child').textContent==='More');assert.equal(await u.evaluate(()=>JSON.stringify([localStorage.getItem('rcChoices3'),localStorage.getItem('rmDistrict119')])),saved);await upgrade.close();}
  assert.deepEqual(errors,[]);console.log(name+': navigation, KY-06 comparison, backup/restore, cached navigation with unavailable origin, update passed');
}finally{networkDown=false;assets=root;await browser.close()}}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close());
