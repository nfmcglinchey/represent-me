const base=self.registration.scope;
const prefix='represent-me:'+base+':';
const current=prefix+'4a76570153abe1e0';
const files=["app.js","ballot.js","data.js","desk.js","dome.svg","edition.json","fec.js","finance.js","health.json","icon-180.png","icon-192.png","icon-512.png","index.html","learn.js","legislation.js","legislation.json","manifest.webmanifest","modern.js","money.js","national.js","officialvotes.js","personal-audit.json","personal-reviewed.json","personal.js","personal.json","policy.js","policy.json","records.js","represent.js","review.js","rollupdate.js","roster.js","senate-personal.json","shell.css","shell.js","transfer.js","us.css"];
const addresses=files.map(name=>new URL(name,base).href);
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const cache=await caches.open(current);
  await cache.addAll(addresses.map(url=>new Request(url,{cache:'reload'})));
})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  for(const key of await caches.keys())if(key.startsWith(prefix)&&key!==current)await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener('message',e=>{if(e.data==='activate')e.waitUntil(self.skipWaiting())});
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const url=new URL(event.request.url);
  url.search='';url.hash='';
  const asset=url.href===base?base+'index.html':url.href;
  if(!addresses.includes(asset))return;
  event.respondWith((async()=>{
    const cache=await caches.open(current);
    // Keep the versioned application bundle coherent. Health is independent
    // metadata; fetch its newest report online, fall back to the saved edition.
    if(asset===base+'health.json'){
      try{
        const response=await fetch(event.request,{cache:'no-store'});
        if(response.ok){
          const report=await response.clone().json();
          if(report.schema===1&&Array.isArray(report.history)){
            await cache.put(asset,response.clone());return response;
          }
        }
      }catch{}
    }
    return await cache.match(asset)||fetch(event.request);
  })());
});
