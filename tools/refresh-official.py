"""Refresh a source-dated official roll-call feed; never rewrite reviewed ballots."""
import collections, datetime as dt, json, re, subprocess, xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

today=dt.datetime.now(ZoneInfo('America/New_York')).date()
path=Path('docs/edition.json')
edition=json.loads(path.read_text())
previous=edition.get('official',{})
def require(ok, message):
    if not ok: raise ValueError(message)
backfilling=False
def fetch(url):
    return subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--retry','0' if backfilling else '2','--max-time','5' if backfilling else '90',url])
def xml(url): return ET.fromstring(fetch(url))
def val(node,key): return ' '.join((node.findtext(key) or '').split())
house='https://clerk.house.gov'
senate='https://www.senate.gov'
year=today.year if (today.month,today.day)>=(1,3) else today.year-1
congress=(year-1789)//2+1
session=1 if year%2 else 2
# January 1–2 of a new Congress: the preceding session remains the official source.
hbase=f'{house}/evs/{year}/'
sbase=f'{senate}/legislative/LIS/roll_call_lists/'
svbase=f'{senate}/legislative/LIS/roll_call_votes/vote{congress}{session}/'
hi=fetch(f'{house}/evslegacy/{year}/index.asp').decode('latin1')
pages=sorted(set(re.findall(r'ROLL_[0-9]+\.asp',hi,re.I)))
require(pages,'House index unavailable or no roll calls yet')
hi+='\n'+fetch(f'{house}/evslegacy/{year}/'+pages[-1]).decode('latin1')
hnums=sorted(set(map(int,re.findall(r'rollnumber=(\d+)',hi,re.I))))
require(hnums and hnums[-1]>0,'Missing House roll calls')
sindex=xml(f'{sbase}vote_menu_{congress}_{session}.xml')
require(val(sindex,'congress')==str(congress) and val(sindex,'session')==str(session),'Senate session mismatch')
snums=sorted(int(val(x,'vote_number')) for x in sindex.findall('votes/vote'))
require(snums==list(range(1,max(snums,default=0)+1)) and snums,'Incomplete Senate index')

def vote(chamber,num):
    h=chamber=='House'
    url=f'{hbase}roll{num:03}.xml' if h else f'{svbase}vote_{congress}_{session}_{num:05}.xml'
    root=xml(url); m=root.find('vote-metadata') if h else root
    require(val(m,'congress')==str(congress) and int(val(m,'rollcall-num' if h else 'vote_number'))==num and val(m,'session').startswith(str(session)),'Wrong roll call')
    if h:
        date=dt.datetime.strptime(val(m,'action-date'),'%d-%b-%Y').date()
        title=val(m,'vote-desc') or val(m,'vote-question')
        question=val(m,'vote-question'); result=val(m,'vote-result'); measure=val(m,'legis-num')
        totals=m.find('vote-totals/totals-by-vote')
        keys=['yea-total','nay-total','present-total','not-voting-total']
        members=[]
        for x in root.findall('vote-data/recorded-vote'):
            p=x.find('legislator')
            members.append([p.get('name-id'),p.text.strip(),p.get('state'),p.get('party'),val(x,'vote')])
    else:
        date=dt.datetime.strptime(val(m,'vote_date').split(',')[0],'%B %d').replace(year=year).date()
        question=val(m,'vote_question_text'); title=val(m,'vote_title') or question
        result=val(m,'vote_result'); measure=val(m,'document/document_name')
        totals=m.find('count'); keys=['yeas','nays','present','absent']
        members=[[val(x,'lis_member_id'),val(x,'member_full'),val(x,'state'),val(x,'party'),val(x,'vote_cast')] for x in m.findall('members/member')]
    require(date.year==year and date<=today and title and question and result,'Missing vote metadata')
    # Some procedural votes are not yea/nay. Retain the official individual choices
    # and link, but do not manufacture a four-way tally.
    total=None
    if totals is not None:
        total=[int(val(totals,k) or '0') for k in keys]
        c=collections.Counter(x[4] for x in members)
        actual=[c['Yea']+c['Yes'],c['Nay']+c['No'],c['Present'],c['Not Voting']+c['Not voting']]
        # Senate tie-breaks may include a separately listed vice president.
        require(actual==total and sum(total)==len(members),f'{chamber} {num}: counts disagree: {actual} != {total}')
    require(len(members)>=(400 if h else 95) and len({x[0] for x in members})==len(members) and all(all(x) for x in members),f'{chamber} {num}: incomplete member votes')
    return dict(chamber=chamber,number=num,date=str(date),title=title,question=question,result=result,measure=measure,totals=total,members=members,url=url,congress=congress,session=session)

records=[]
for chamber,nums in [('House',hnums),('Senate',snums)]:
    old=[r for r in previous.get('votes',[]) if r['chamber']==chamber and r['congress']==congress and r['session']==session]
    last=max([r['number'] for r in old],default=0)
    require(not last or max(nums)>=last,f'{chamber}: index regressed')
    wanted=set(nums[-5:])
    if last:
        wanted.update(range(last+1,max(nums)+1))
    require(len(wanted)<=200,f'{chamber}: unusually large update; review')
    fresh=[vote(chamber,n) for n in sorted(wanted)]
    merged={r['number']:r for r in old+fresh}
    records.extend(sorted(merged.values(),key=lambda r:r['number'],reverse=True)[:20])
    print(chamber, 'latest',max(nums),'verified',len(fresh),flush=True)

# The House Clerk XML contains publication date and all voting and nonvoting districts.
# This is a source-dated directory, not an assertion that its membership is current today.
hu=f'{house}/xml/lists/MemberData.xml'
su=f'{senate}/legislative/LIS_MEMBER/cvc_member_data.xml'
hr=xml(hu); sr=xml(su)
states=set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
territories=set('AS DC GU MP PR VI'.split())
# Currently apportioned seat counts, including at-large seats, 2020 census.
# Build the exact expected seat set from apportionment using state-specific counts.
counts=dict(zip('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split(),[7,1,9,4,52,8,5,1,28,14,2,2,17,9,4,4,6,6,2,8,9,13,8,4,8,2,3,4,2,12,3,26,14,1,15,5,6,17,2,7,1,9,38,4,1,11,10,2,8,1]))
require(sum(counts.values())==435,'Apportionment mismatch')
expected={s+f'{i:02}' for s,n in counts.items() for i in ([0] if n==1 else range(1,n+1))}|{s+'00' for s in territories}
housemembers=[]
for x in hr.findall('members/member'):
    m=x.find('member-info')
    housemembers.append(dict(seat=val(x,'statedistrict').replace('AQ','AS'),name=val(m,'official-name') or val(m,'namelist') or 'Vacant',id=val(m,'bioguideID'),party=val(m,'party'),committees=[a.get('comcode') for a in x.findall('committee-assignments/committee')]))
require(len(housemembers)==441 and {r['seat'] for r in housemembers}==expected,'House district coverage incomplete')
require(len({r['id'] for r in housemembers if r['id']})==sum(bool(r['id']) for r in housemembers),'Duplicate House identity')
house_date=dt.datetime.strptime(hr.get('publish-date'),'%B %d, %Y').date()
require(house_date<=today and str(house_date)>=previous.get('houseDate','0000'),'House publication date regressed')
senators=[dict(seat=val(x,'state'),name=' '.join([val(x,'name/first'),val(x,'name/last')]),id=val(x,'bioguideId'),party=val(x,'party'),committees=[a.text.strip() for a in x.findall('committees/committee')]) for x in sr.findall('senator')]
require(collections.Counter(x['seat'] for x in senators)==dict.fromkeys(states,2) and len({r['id'] for r in senators})==100 and all(r['id'] for r in senators),'Senate coverage incomplete')
archive=edition.get('officialHistory',{})
for r in previous.get('votes',[]):
    if not any((v['congress'],v['session'],v['chamber'],v['number'])==(r['congress'],r['session'],r['chamber'],r['number']) for v in records):
        archive[f"{r['congress']}-{r['session']}-{r['chamber']}-{r['number']}"]=r
# Backfill earlier roll calls at a bounded pace without erasing previously validated
# records or allowing an isolated historic-source failure to block the current feed.
# All roll IDs are scoped by Congress, session and chamber.
backfilling=True
attempts=edition.get('officialBackfillAttempts',{})
coverage={}
for chamber,nums in [('House',hnums),('Senate',snums)]:
    scope=f'{congress}-{session}-{chamber}-'
    known={r['number'] for r in records if r['chamber']==chamber}
    known.update(r['number'] for k,r in archive.items() if k.startswith(scope))
    candidates=sorted(set(range(1,max(nums)+1))-known,key=lambda n:(attempts.get(scope+str(n),0),n))[:10]
    failures=[]
    for n in candidates:
        key=scope+str(n)
        try:
            archive[key]=vote(chamber,n)
            attempts.pop(key,None);known.add(n)
        except (ValueError,subprocess.CalledProcessError,ET.ParseError,AttributeError,TypeError) as e:
            attempts[key]=attempts.get(key,0)+1
            failures.append(n)
            print('Historic roll withheld',key,type(e).__name__,str(e),flush=True)
    coverage[chamber]={'congress':congress,'session':session,'verified':len(known),'latest':max(nums),'unverified':max(nums)-len(known),'failedThisRun':failures}
edition['officialBackfillAttempts']=attempts
edition['officialCoverage']=coverage
if archive: edition['officialHistory']=archive
# Preserve dated prior directories as each source changes, with content-addressed keys.
import hashlib
rosters=edition.get('rosterHistory',{})
if previous.get('house') and previous.get('senate'):
    old={k:previous[k] for k in ('houseDate','house','senate')};digest=hashlib.sha256(json.dumps(old,sort_keys=True).encode()).hexdigest()[:16]
    current={'houseDate':str(house_date),'house':housemembers,'senate':senators}
    if old!=current: rosters[digest]=old
if rosters: edition['rosterHistory']=rosters
edition['official']=dict(checked=str(today),houseDate=str(house_date),senateSource=su,houseSource=hu,house=housemembers,senate=senators,votes=records)
# A new bundle is identified by the source data, not editorial review date.
import hashlib
edition['revision']=edition['checked']+'-'+hashlib.sha256(json.dumps({k:edition.get(k) for k in ('official','officialHistory','rosterHistory')},sort_keys=True).encode()).hexdigest()[:12]
path.write_text(json.dumps(edition,ensure_ascii=False,separators=(',',':'))+'\n')
print('Verified 441 House districts and 100 Senate seats; official House directory dated',house_date)
