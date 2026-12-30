"""House Clerk public bulk XML index; never scrape Senate access-gated reports.
Only exact seat + verified name matches to existing member roster are published.
PDF values are a separate, reviewed, source-linked data layer.
"""
import argparse, base64, gzip, datetime as dt, hashlib, io, json, pathlib, re, subprocess, tempfile, unicodedata, zipfile
import xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent.parent
DOC=ROOT/'docs'
HOUSE='https://disclosures-clerk.house.gov/FinancialDisclosure/'
SENATE='https://efdsearch.senate.gov/search/home/'
BASE='https://disclosures-clerk.house.gov/public_disc/'
TYPES={'O':'Annual report','A':'Amendment (check underlying report)','P':'Periodic transaction report','X':'Extension','T':'Termination report','D':'Other disclosure'}
def day(): return dt.datetime.now(dt.timezone.utc).date().isoformat()
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s or '').casefold() if c.isalnum())
def given(s):
    quoted=[a or b for a,b in re.findall(r"\"([^\"]+)\"|'([^']+)'",s or '')]
    return {norm(s.split()[0]) if s else '',*(norm(q) for q in quoted)}-{''}
def load_roster():
    raw=(DOC/'roster.js').read_text()
    decoder=json.JSONDecoder()
    result=[]
    for name in ('repsUS','sensUS'):
        data,_=decoder.raw_decode(raw.split(name+'=',1)[1])
        result.extend(data)
    return [m for m in result if m['n']!='Vacant']
def key(m): return m['st']+'|'+m['n']
def seat(m): return m['st']+str(m['d']).zfill(2) if 'd' in m else m['st']
def match(row,roster):
    # Never associate candidates, and never assign using a district alone.
    if norm(row.get('Prefix')) not in {'hon','honorable'} or row.get('FilingType') not in TYPES: return None
    def same(m):
        parts=m['n'].split(', ')
        return 'd' in m and seat(m)==row['StateDst'] and len(parts)>1 and norm(parts[0])==norm(row['Last']) and bool(given(parts[1])&given(row['First']))
    matches=[m for m in roster if same(m)]
    return matches[0] if len(matches)==1 else None
def parse_archive(blob,year,roster):
    if len(blob)>15_000_000: raise ValueError('oversize ZIP')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        filename=f'{year}FD.xml'
        if z.getinfo(filename).file_size>50_000_000: raise ValueError('oversize XML')
        xml=z.read(filename)
    if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper(): raise ValueError('unsafe XML')
    root=ET.fromstring(xml)
    if root.tag!='FinancialDisclosure' or len(root)<50: raise ValueError('unexpected/incomplete index')
    records={}; identity_review={}
    seen={}; raw_seen={}; unmatched=0
    for element in root:
        row={c.tag:c.text or '' for c in element}
        if set(('Last','First','StateDst','FilingType','Year','FilingDate','DocID','Prefix'))-row.keys(): raise ValueError('invalid row')
        if row['Year']!=str(year) or not re.fullmatch(r'\d{3,10}',row['DocID']): raise ValueError('invalid filing identity')
        if row['DocID'] in raw_seen and raw_seen[row['DocID']]!=row: raise ValueError('conflicting duplicate filing')
        raw_seen[row['DocID']]=row
        m=match(row,roster)
        if not m:
            if norm(row['Prefix']) in {'hon','honorable'} and row['FilingType'] in TYPES: unmatched+=1
            # Candidate identity evidence is NOT a matched filing. No name-only linking.
            if row['FilingType'] in ('O','A','P'):
                possible=[m for m in roster if 'd' in m and seat(m)==row['StateDst'] and norm(m['n'].split(',')[0])==norm(row['Last'])]
                if len(possible)==1:
                    identity_review.setdefault(key(possible[0]),[]).append({'id':row['DocID'],'type':row['FilingType'],'reason':'same surname and seat; given name or member prefix unresolved'})

            continue
        try: filed=dt.datetime.strptime(row['FilingDate'],'%m/%d/%Y').date().isoformat()
        except ValueError: unmatched+=1; continue
        id=row['DocID']; typ=row['FilingType']
        if id in seen:
            if seen[id]!=row: raise ValueError('conflicting duplicate filing')
            continue
        seen[id]=row
        # Only verified URL patterns: annual, amendment, transaction. Other types use search page.
        url=BASE+('ptr-pdfs' if typ=='P' else 'financial-pdfs')+f'/{year}/{id}.pdf' if typ in {'O','P','A'} else HOUSE
        records.setdefault(key(m),[]).append({'id':id,'year':year,'filed':filed,'type':typ,'label':TYPES[typ],'url':url})
    return {'checked':day(),'archive':BASE+f'financial-pdfs/{year}FD.zip','sha256':hashlib.sha256(blob).hexdigest(),'totalIndexRows':len(root),'matchedFilings':len(seen),'unmatchedMemberRows':unmatched,'members':records,'identityReview':identity_review}
def fetch(year):
    url=BASE+f'financial-pdfs/{year}FD.zip'
    return subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--proto','=https','--max-time','45','--max-filesize','15000000',url],timeout=50)
def main():
    p=argparse.ArgumentParser();p.add_argument('--local',action='append',default=[],help='YEAR=official ZIP downloaded manually');p.add_argument('--year',action='append',type=int);p.add_argument('--backfill',action='store_true');p.add_argument('--seed-only',action='store_true');a=p.parse_args()
    roster=load_roster(); output=DOC/'personal.json'
    old=json.loads(output.read_text()) if output.exists() else {'schema':1,'years':{}}
    years=old['years']; seed=ROOT/'tools/personal-imports/house-index-2008-2019.json.gz.b64'
    if seed.exists():
        for y,v in json.loads(gzip.decompress(base64.b64decode(seed.read_bytes()))).items():years.setdefault(y,v)
    today=dt.date.today().year
    local={int(k):pathlib.Path(v) for k,v in (arg.split('=',1) for arg in a.local)}
    # Check current indexes twice daily and rotate one missing historical year.
    # Failure backoff prevents an unavailable archive blocking the rest.
    backlog=old.get('indexBackfill',{})
    due=[y for y in range(today-2,2007,-1) if str(y) not in years and backlog.get(str(y),{}).get('retryAfter','')<=day()]
    wanted=[] if a.seed_only else sorted(local) if local else a.year or (list(range(2008,today+1)) if a.backfill else [today-1,today]+due[:2])
    errors=[]
    for year in wanted:
        try:
            if not 2008<=year<=today: raise ValueError('invalid year')
            new=parse_archive(local[year].read_bytes() if year in local else fetch(year),year,roster)
            # Do not replace an unexpectedly truncated previously verified index.
            if str(year) in years and new['totalIndexRows']<years[str(year)]['totalIndexRows']*.8: raise ValueError('unexpected index shrink')
            if str(year) in years:
                new['historicalMembers']={**years[str(year)].get('historicalMembers',{}),**{k:v for k,v in years[str(year)]['members'].items() if k not in new['members']}}
            years[str(year)]=new
            backlog.pop(str(year),None)
        except (OSError,ValueError,KeyError,zipfile.BadZipFile,ET.ParseError,subprocess.SubprocessError) as e:
            errors.append({'year':year,'reason':type(e).__name__})
            backlog[str(year)]={'retryAfter':(dt.date.today()+dt.timedelta(days=7)).isoformat(),'reason':type(e).__name__}
    # Remove obsolete profile keys on current roster changes; never reassign old filings by seat.
    allowed={key(m) for m in roster}
    for y in years.values():
        for k,v in y['members'].items():
            if k not in allowed: y.setdefault('historicalMembers',{})[k]=v
        y['members']={k:v for k,v in y['members'].items() if k in allowed}
    covered={k for y in years.values() for k in y['members']}
    annual={k for y in years.values() for k,v in y['members'].items() if any(f['type']=='O' for f in v)}
    house=sum('d'in m for m in roster); senate=len(roster)-house
    report={'schema':1,'years':years,'indexBackfill':backlog,'attempted':old.get('attempted') if a.seed_only else day(),'house':{'status':'partial; index only, reviewed values separate' if not errors else 'partial; one or more indexes unavailable; retained last valid','covered':len(covered),'annualIndexed':len(annual),'total':house,'rosterKeys':sorted(key(m) for m in roster if 'd' in m),'errors':errors,'indexYearsAvailable':list(range(2008,today+1)),'indexYearsCollected':sorted(map(int,years)),'indexYearsMissing':[y for y in range(2008,today+1) if str(y) not in years]},'senate':{'status':'not automated; official acknowledgment required; no authorized bulk interface verified','covered':0,'total':senate,'source':SENATE}}
    temp=output.with_suffix('.tmp');temp.write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n');temp.replace(output)
    print(json.dumps({k:report[k] for k in ('house','senate')}))
if __name__=='__main__': main()
