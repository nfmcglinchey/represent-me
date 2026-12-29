/* Standalone web interface. All personal state stays on the device. */
(() => {
'use strict';
const paths={
 Today:'M3 10 12 3l9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1Z',
 Vote:'M5 4h14a2 2 0 0 1 2 2v14H3V6a2 2 0 0 1 2-2ZM8 12l3 3 5-6',
 Congress:'M2 9 12 3l10 6H2Zm3 3v6m5-6v6m4-6v6m5-6v6M2 21h20',
 Money:'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM5 12h.3M19 12h-.3',
 Learn:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1Zm0 0v14',
 Saved:'M5 4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17l-7-5-7 5Z',
 More:'M5 12h.1m6.9 0h.1m6.9 0h.1',
 Pin:'M20 10q0 5-8 12-8-7-8-12a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 Next:'m9 5 7 7-7 7', Down:'m6 9 6 6 6-6', News:'M4 4h16v16H4zM8 8h8m-8 4h8m-8 4h4'
};
const icon=name=>'<svg viewBox="0 0 24 24" aria-hidden="true" class="glyph" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+(name==='More'?3.6:1.8)+'"><path d="'+paths[name]+'"/></svg>';
const header=document.querySelector('header'),desk=$('desk'),modal=$('modal');
const links=header.querySelector('.toplinks');
links.innerHTML='<button aria-label="Followed bills" onclick="watchUS()">'+icon('Saved')+'</button><button aria-label="More options" id="more">'+icon('More')+'</button>';
header.querySelector('strong').innerHTML='<img width="34" height="34" src="icon-180.png" alt="">Represent<span>Me</span>';
header.insertAdjacentHTML('afterend','<div id="utility"><button id="loc"></button><span id="connection" role="status"></span><button id="refresh" hidden>Update ready</button></div>');
$('switch').hidden=true;
document.body.insertAdjacentHTML('beforeend','<nav id="dock" aria-label="Main">'+['Vote','Congress','Saved','More'].map(n=>'<button id="tab'+n+'">'+icon(n)+({Vote:'Bills',Congress:'My Reps',Saved:'My Votes',More:'More'}[n])+'</button>').join('')+'</nav>');
const footer=document.querySelector('#local footer');
footer.innerHTML='Your choices stay on this device. No votes are sent to Congress.';
footer.before($('statusUS'));
 footer.insertAdjacentHTML('beforebegin','<div class="meta"><button onclick="dataHealthUS()">Data Health · maintenance history ↗</button></div>');

const row=(s,f)=>'<button class="menuRow" onclick="'+f+'"><span>'+s+'</span>'+icon('Next')+'</button>';
const oldSetup=setupUS,oldHome=home,oldDetail=detail,oldMember=member;
let current='Vote',ready=false,back=null,ballotScroll=0,search='';
const installed=()=>navigator.standalone||matchMedia('(display-mode: standalone)').matches;
function select(name){
 current=name;
 $('loc').hidden=!localSeat&&name==='Today';
 for(const el of $('dock').children){
   if(el.id==='tab'+({Today:'Vote',Money:'Congress',Learn:'More'}[name]||name))el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
 }
 $('loc').innerHTML=icon('Pin')+(localSeat?safeUS(USA[region])+' · '+districtCode():'Choose district')+icon('Down');
 $('loc').setAttribute('aria-label','Choose district'+(localSeat?', '+districtCode():''));
 if(desk.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches)
   desk.animate([{opacity:.55,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:160,easing:'ease-out'});
}
setupUS=function(t){
 delete desk.dataset.person;oldSetup(t);
 $('locationbar').hidden=true;
 select(['Vote','Congress','Money','Congress'][t]);
};
function openDistrict(){
 show('<small>My Congress</small><h2>Choose your district</h2><p>See how your representatives voted. Your selection stays on this device.</p><label>State or territory<select id="regionPick"><option value="">Choose a state</option>'+districts.map(([n,c])=>'<option value="'+c+'">'+n+'</option>').join('')+'</select></label><label id="seatWrap">Congressional district<select id="seatPick"></select></label><button class="solid" id="savePlace">Save district</button><p>'+link(finder,'Find my district by address')+'</p>');
 const a=$('regionPick'),b=$('seatPick');
 a.value=region;
 a.onchange=()=>{
   const members=membersOf(a.value);
   $('seatWrap').hidden=!members.length;
   b.innerHTML=(members.length===1?'':'<option value="">Choose a district</option>')+members.map(m=>'<option value="'+seatKey(m)+'">'+(m.d?seatKey(m):'At large')+' · '+safeUS(displayName(m))+'</option>').join('');
   if(localSeat&&region===a.value)b.value=districtCode();
   b.onchange=()=>{$('savePlace').disabled=!b.value};b.onchange();
 };
 a.onchange();
 $('savePlace').onclick=()=>{
   const seat=membersOf(a.value).find(m=>seatKey(m)===b.value);
   if(!seat)return;
   region=a.value;localSeat=seat;remember();modal.close();
   if(current==='Vote'&&$('voteArea'))detail(active);
   else if(current==='Congress'&&tab===3)account();
   else gotoTab(current);
 };
}
$('loc').onclick=openDistrict;
const banner=()=>'<div class="cover"><small>119th Congress</small><h1>Who represents you?</h1><p>See how your votes compare with Congress.</p><button class="start" onclick="document.getElementById(\'loc\').click()">Choose district '+icon('Next')+'</button></div>';
choosePrompt=banner;
function today(){
 setupUS(0);select('Today');filterTab=0;
 const answered=orderUS.filter(i=>mine(issues[i])).length;
 const focus=orderUS.find(i=>!mine(issues[i]))??orderUS[0],bill=issues[focus];
 const qi=dailyIndex();
 const lead=localSeat?'<div class="cover"><small>'+districtCode()+' &nbsp; / &nbsp; 119th Congress</small><h1>Your Congress</h1><p>'+answered+' of '+orderUS.length+' ballots answered</p><progress value="'+answered+'" max="'+orderUS.length+'"></progress><button class="start" onclick="congress()">View my delegation '+icon('Next')+'</button></div>':banner();
 desk.innerHTML='<div class="todayGrid"><div>'+lead+notice()+
 '<div class="appRow"><h2>On the ballot</h2><button onclick="home()">See all '+icon('Next')+'</button></div>'+
 '<button class="feature" onclick="detail('+focus+')"><span class="eyebrow">'+bill.topic+' <i>·</i> '+bill.code+'</span><span class="ask">'+bill.q+'</span><span class="action">'+(mine(bill)?'Review your vote':'Read & vote')+icon('Next')+'</span></button></div>'+
 '<div><div class="appRow"><h2>In Congress</h2><button onclick="updatesUS()">All updates '+icon('Next')+'</button></div>'+
 '<div class="news" id="newsFeed"></div><button class="feature quiz" onclick="quizUS('+qi+')"><span class="eyebrow">'+icon('Learn')+' Daily question</span><span class="ask">'+libraryUS[qi][1]+'</span><span class="action">'+(seenUS[qi]?'View answer':'Take the quiz')+icon('Next')+'</span></button></div></div>';
 renderNews();
}
function renderNews(){
 const node=$('newsFeed');if(!node)return;
 node.innerHTML=edition?edition.items.slice(0,2).map((x,i)=>'<button class="newsRow" data-news="'+i+'"><span>'+safeUS(x.day)+'</span><b>'+safeUS(x.title)+'</b>'+icon('Next')+'</button>').join(''):'<button class="newsRow" onclick="updatesUS()">Check congressional records</button>';
 for(const el of node.querySelectorAll('[data-news]'))el.onclick=()=>{updatesUS();const item=modal.querySelectorAll('.why')[+el.dataset.news];if(item)modal.scrollTop=Math.max(0,item.offsetTop-65)};
}
new MutationObserver(renderNews).observe($('statusUS'),{childList:true});
home=function(f=0){
 oldHome(f);if(f===2)select('Saved');const title=desk.querySelector('.row');
 while(title&&desk.firstChild!==title)desk.firstChild.remove();
 if(f===0){const next=orderUS.find(i=>!mine(issues[i]));if(next!=null){const b=issues[next];title.before(Object.assign(document.createElement('div'),{className:'libertyLead',innerHTML:'<small>Your legislative ballot · '+(orderUS.filter(i=>mine(issues[i])).length)+' of '+orderUS.length+' answered</small><h2>'+safeUS(b.q)+'</h2><p>'+safeUS(b.desc)+'</p><button class="solid" onclick="detail('+next+')">Read &amp; vote →</button>'}));}}if(!localSeat&&f===0)title.after(Object.assign(document.createElement('p'),{className:'hint',textContent:'Choose a district above to compare votes with your representatives.'}));
 const input=desk.querySelector('input');if(input&&search){input.value=search;findBallots(input)}
 if(input)input.addEventListener('input',()=>search=input.value);
};
detail=function(j){
 if(!$('voteArea')){
   if((current==='Vote'||current==='Saved')&&desk.querySelector('.ballots')){
     ballotScroll=window.scrollY;const f=filterTab;back=()=>{home(f);scrollTo(0,ballotScroll)};
   }else if(current==='Today') back=today;
   else if(current==='Congress'&&desk.dataset.person) {
     const args=JSON.parse(desk.dataset.person);back=()=>member(...args);
   }else back=()=>home(filterTab);
 }
 oldDetail(j);
 const b=desk.firstElementChild;b.textContent='‹  Back';b.className='return';b.onclick=back||(()=>home());
};
member=function(...args){oldMember(...args);desk.dataset.person=JSON.stringify(args)};

const learn=()=>{
 setupUS(0);select('Learn');
 desk.innerHTML='<h2>Learn</h2><p class="muted">Explore political traditions and test your knowledge of government.</p><div class="news">'+row('Daily civics question','quizUS('+dailyIndex()+')')+row('Compare political traditions','exploreUS()')+row('How scores work','recordGuide()')+'</div><h3 class="pad">Civics questions</h3><div class="news">'+libraryUS.map((x,i)=>row((seenUS[i]?'✓ ':'')+x[1],'quizUS('+i+')')).join('')+'</div>';
};
function gotoTab(n){
 if(modal.open)modal.close();
 search='';filterTab=0;
 ({Today:today,Vote:home,Congress:congress,Money:openMoney,Learn:learn,Saved:()=>home(2),More:()=>$('more').click()})[n]();
}
for(const el of $('dock').children) el.onclick=()=>gotoTab(el.id.slice(3));
$('tabMore').addEventListener('learn',learn);
$('more').onclick=()=>{
 show('<h2>More</h2><div class="news">'+(!installed()?row('Install on iPhone','installHelp()'):'')+row('My votes','this.closest(\'dialog\').close();home(2)')+row('Followed bills','watchUS()')+row('Civic education','this.closest(\'dialog\').close();document.getElementById(\'tabMore\').dispatchEvent(new CustomEvent(\'learn\'))')+row('Campaign finance','this.closest(\'dialog\').close();openMoney()')+row('Personal finances','personalDirectoryUS()')+row('Data Health','dataHealthUS()')+row('Official legislation','legislationUS()')+row('Official roll-call comparisons','rmOfficialHistoryUS()')+row('Regulatory and policy monitoring','rmPolicyUS()')+row('Congressional updates','updatesUS()')+row('Accountability','this.closest(\'dialog\').close();account()')+row('Find a member','browseUS()')+row('Back up or restore my history','openBackup()')+row('How it works','guide()')+row('Clear my votes','this.closest(\'dialog\').close();wipe()')+'</div><p class="meta">'+(ready?'Saved for offline use.':'Offline copy not confirmed.')+' '+safeUS(stampUS())+'</p>');
};
window.openBackup=()=>{modal.close();links.querySelector('button:last-child').click()};
window.installHelp=()=>show('<h2>Install on iPhone</h2><p>Open this page in Safari. Tap <b>Share</b>, then <b>Add to Home Screen</b>. Turn on <b>Open as Web App</b> and tap <b>Add</b>.</p><p>Launch Represent Me from its star icon. Open it online once so the app can save an offline copy.</p><p>Already voted in Safari? Use More → Back up or restore my history to move your choices to the installed app.</p>');
modal.addEventListener('click',e=>{if(e.target!==modal)return;const b=modal.getBoundingClientRect();if(e.clientY<b.top||e.clientY>b.bottom||e.clientX<b.left||e.clientX>b.right)modal.close()});
modal.addEventListener('close',()=>{if(current==='Learn'&&!modal.open)learn()});
function status(){
 $('connection').textContent=navigator.onLine?'':(ready?'Offline · Saved edition':'Offline');
}
addEventListener('online',status);addEventListener('offline',status);status();
if('serviceWorker' in navigator){
 const sw=navigator.serviceWorker;
 sw.register('./sw.js',{updateViaCache:'none'}).then(reg=>{
   function update(){
     if(reg.waiting&&sw.controller){
       $('refresh').hidden=false;
       $('refresh').onclick=()=>{sw.addEventListener('controllerchange',()=>location.reload(),{once:true});reg.waiting?.postMessage('activate')};
     }
   }
   update();
   reg.addEventListener('updatefound',()=>reg.installing?.addEventListener('statechange',update));
   const check=()=>reg.update().catch(()=>{});
   check();
   document.addEventListener('visibilitychange',()=>{if(!document.hidden&&navigator.onLine)check()});
   addEventListener('online',check);
   setInterval(()=>{if(!document.hidden&&navigator.onLine)check()},900000);
   sw.ready.then(()=>{ready=true;status()});
 }).catch(()=>{$('connection').textContent='Online only'});
}
home();
})();


