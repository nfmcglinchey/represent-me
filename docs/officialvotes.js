/* Exact official roll-call questions, stored in the existing private choice map.
   Separate from curated policy ballots; a motion is not a vote for a bill. */
function rmVoteKey(r){
 const s=[r.question,r.measure,r.title].join('|');let h=2166136261;
 for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);
 return 'official-'+r.congress+'-'+r.session+'-'+r.chamber+'-'+r.number+'-'+(h>>>0).toString(16);
}
function rmRolls(){
 const votes=[...Object.values(edition?.officialHistory||{}),...(edition?.official?.votes||[])];
 const unique=new Map(votes.map(r=>[r.congress+'-'+r.session+'-'+r.chamber+'-'+r.number,r]));
 return [...unique.values()].sort((a,b)=>b.date.localeCompare(a.date)||b.number-a.number);
}
function rmBinary(v){return ['Yea','Yes'].includes(v)?'Yes':['Nay','No'].includes(v)?'No':null}
function rmCanVote(r){return Array.isArray(r.totals)&&r.totals[0]+r.totals[1]>0&&r.members.every(m=>rmBinary(m[4])||['Present','Not Voting','Not voting'].includes(m[4]))}
function rmOfficialScores(records,choices){
 const results=new Map();
 for(const r of records){
  const chosen=choices[rmVoteKey(r)];if(!rmCanVote(r)||!['Yes','No'].includes(chosen))continue;
  for(const m of r.members){
   const vote=rmBinary(m[4]);if(!vote)continue;
   const key=r.chamber+':'+m[0],s=results.get(key)||{id:m[0],name:m[1],state:m[2],chamber:r.chamber,matched:0,total:0};
   s.total++;if(vote===chosen)s.matched++;results.set(key,s);
  }
 }
 return [...results.values()].sort((a,b)=>a.state.localeCompare(b.state)||a.name.localeCompare(b.name)||a.id.localeCompare(b.id));
}
function rmOfficialHistoryUS(page=0,onlyMine=false){
 const coverage=edition?.officialCoverage||{};const rows=rmRolls().filter(r=>!onlyMine||['Yes','No'].includes(positions[rmVoteKey(r)]));
 const offset=page*25;
 show('<h2>Official roll-call comparisons</h2><p>Vote on the exact recorded congressional question, including procedural motions. This is separate from reviewed ballots; choices stay on your device. '+rows.length+' archived roll calls are available, not necessarily every historical roll call.</p>'+Object.entries(coverage).map(([k,c])=>'<p>'+safeUS(k)+' session '+c.session+' · '+c.verified+' verified of '+c.latest+' numbered rolls; '+c.unverified+' not yet verified.</p>').join('')+'<button onclick="rmOfficialHistoryUS(0,true)">My official choices</button> <button onclick="rmOfficialHistoryUS()">All recorded rolls</button> <button onclick="rmScoresUS()">My agreement scores</button>'+rows.slice(offset,offset+25).map(r=>'<div class="why"><small>'+safeUS(r.chamber+' · '+r.date+' · Roll '+r.number)+'</small><h3>'+safeUS(r.question)+'</h3><p>'+safeUS(r.measure||r.title)+'</p><button onclick="rmOfficialDetail(\''+rmVoteKey(r)+'\')">'+(positions[rmVoteKey(r)]?'Review my choice':'View official question')+' →</button></div>').join('')+(page?'<button onclick="rmOfficialHistoryUS('+(page-1)+','+onlyMine+')">Previous</button>':'')+(offset+25<rows.length?'<button onclick="rmOfficialHistoryUS('+(page+1)+','+onlyMine+')">Next</button>':''));
}
function rmOfficialDetail(key){
 const r=rmRolls().find(r=>rmVoteKey(r)===key);if(!r)return;
 const chosen=positions[key],counts={};
 for(const m of r.members){const p=counts[m[3]]||(counts[m[3]]={Yes:0,No:0,Other:0});p[rmBinary(m[4])||'Other']++}
 show('<button onclick="rmOfficialHistoryUS()">‹ Back to rolls</button><small>'+safeUS(r.chamber+' · Congress '+r.congress+' · Session '+r.session+' · Roll '+r.number+' · '+r.date)+'</small><h2>'+safeUS(r.question)+'</h2><p>'+safeUS(r.title)+'</p><p>'+safeUS(r.measure||'')+'</p>'+
 (rmCanVote(r)?'<p>How would you vote on this exact question?</p><button onclick="rmRecordOfficial(\''+key+'\',\'Yes\')">Yes</button> <button onclick="rmRecordOfficial(\''+key+'\',\'No\')">No</button>'+(chosen?'<p>Your choice: '+safeUS(chosen)+'</p><button onclick="rmRecordOfficial(\''+key+'\',null)">Remove my choice</button>':''):'<p>This roll is not a binary yea/nay question and is excluded from agreement scores.</p>')+
 '<h3>Official result</h3><p>'+safeUS(r.result)+'</p><h3>By party</h3>'+Object.entries(counts).map(([p,c])=>'<p>'+safeUS(p)+' · '+c.Yes+' yea · '+c.No+' nay · '+c.Other+' other/absent</p>').join('')+'<h3>Individual votes</h3>'+r.members.map(m=>'<p>'+safeUS(m[1]+' · '+m[2]+' · '+m[3]+' · '+m[4])+'</p>').join('')+
 link(/^https:\/\/(clerk\.house\.gov|www\.senate\.gov)\/[a-zA-Z0-9_/.-]+$/.test(r.url)?r.url:'#','Official roll-call XML'));
}
function rmRecordOfficial(key,v){
 const r=rmRolls().find(r=>rmVoteKey(r)===key);
 if(!r||!rmCanVote(r)||![null,'Yes','No'].includes(v))return;
 positions[key]=v;persist();rmOfficialDetail(key);
}
function rmScoresUS(){
 const scores=rmOfficialScores(rmRolls(),positions);
 show('<h2>My official agreement scores</h2><p>Calculated only from your answered official roll calls and a member’s recorded yes/no vote on the same question. Absences and nonbinary votes are excluded. Each score includes its denominator; this is not an ideology rating. Members may be former officeholders.</p><label>Filter by state<input id="rmScoreState" type="search" maxlength="2" placeholder="KY" oninput="rmScoresFilter()"></label><div id="rmScores"></div>');
 $('rmScores').dataset.scores=JSON.stringify(scores);rmScoresFilter();
}
function rmScoresFilter(){
 const state=$('rmScoreState').value.toUpperCase().trim();
 const scores=JSON.parse($('rmScores').dataset.scores).filter(s=>!state||s.state===state);
 $('rmScores').innerHTML=(scores.length?scores.map(s=>'<p><b>'+safeUS(s.name)+'</b> · '+safeUS(s.state+' · '+s.chamber)+'<br>'+s.matched+' of '+s.total+' · '+Math.round(100*s.matched/s.total)+'% agreement</p>').join(''):'<p>No comparable answered votes for this filter.</p>');
}
