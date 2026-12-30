"""Fail-closed publication manifest. Extraction alone is not independent review."""
import hashlib,json,re,datetime,copy
from pathlib import Path
from personal_math import total,bounds
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('assets','liabilities','income','transactions','positions','agreements')
def digest(r):
    return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def source_match(r,f):
    return (r.get('id')==f.get('id') and r.get('source')==f.get('url') and r.get('year')==f.get('year')
            and r.get('filed')==f.get('filed') and r.get('reportType','O')==f.get('type'))
def row_reason(row,house):
    if not isinstance(row,dict) or not row.get('name'):return 'missing-row-name'
    if house and not (type(row.get('page')) is int and row['page']>0):return 'missing-page'
    if not house and not re.fullmatch(r'Part [0-9]+[ab]? · row [0-9]+(?:\.[0-9]+)*',row.get('section','')):return 'missing-section-row'
    if row.get('owner') not in {'SELF','SP','JT','DC','Not designated'}:return 'unknown-owner'
    return None
def audit_record(r,identity,files,house,pins,conflicts):
    reasons=[]
    if not identity or r.get('bioguide')!=identity.get('id'):reasons.append('identity-mismatch')
    if r.get('id') in conflicts:reasons.append('duplicate-filing-identity')
    match=next((f for f in files if source_match(r,f)),None)
    if not match:reasons.append('index-mismatch')
    if house and not re.fullmatch(r'[a-f0-9]{64}',r.get('sha256','')):reasons.append('missing-document-hash')
    if any(f['id']!=r['id'] and f['id'] not in r.get('reconciles',[]) and (f['year']==r['year'] or f['year'] is None and f['type']=='A') and (f['type']=='A' or r.get('reportType','O')!='P' and f['type']=='O' and f['filed']>=r['filed']) for f in files):reasons.append('unreconciled-amendment-or-original')
    if any(not any(f['id']==i and f['year']==r['year'] and f['type'] in ('O','A') for f in files) for i in r.get('reconciles',[])):reasons.append('invalid-amendment-reference')
    for field in FIELDS:
        for row in r.get(field,[]):
            reason=row_reason(row,house)
            if reason:reasons.append(field+':'+reason)
    # Exact pinned record includes manual resolution of duplicate-looking redacted
    # holdings. Unpinned rows, even superficially clean, cannot publish.
    pin=pins.get(r['id'])
    if not pin or digest(r) not in (pin.get('digest'),pin.get('correctedDigest')):reasons.append('not-independently-reviewed')
    return sorted(set(reasons))
def build(index,house,senate,pins):
    # Import exact source-reviewed scan seeds into the audit without changing raw staging.
    from personal_manual import merge_scans
    house={**house,'records':{k:list(v) for k,v in house['records'].items()},'queue':{k:dict(v) for k,v in house.get('queue',{}).items()}}
    from house_staging import merge_candidates
    merge_candidates(index,house,pins)
    merge_scans(index,house,house['identities'])
    allfiles={}
    for y in index['years'].values():
        for k,fs in y['members'].items():allfiles.setdefault(k,[]).extend(fs)
    idsets={}
    for store in (house,senate):
        for k,rs in store['records'].items():
            for r in rs:idsets.setdefault(r['id'],set()).add(r.get('bioguide'))
    conflicts={i for i,s in idsets.items() if len(s)>1}
    result={'schema':1,'records':{},'statuses':{},'coverage':{},'exceptions':{},'identities':house['identities'],'senateMembers':senate['members'],'collectedAnnualRecords':sum(r.get('reportType','O')!='P' for store in (house,senate) for rs in store['records'].values() for r in rs)}
    for chamber,store,files_by_key,is_house in [('house',house,allfiles,True),('senate',senate,senate['members'],False)]:
        ids={k:v for k,v in house['identities'].items() if v['chamber'].lower()==chamber and (not is_house or k in index['house'].get('rosterKeys',house['identities']))}
        c={k:0 for k in ('notCollectedProfiles','collectedProfiles','verifiedProfiles','unavailableProfiles','quarantinedRecords','annualProfiles','boundedProfiles','historicalProfiles','transactionProfiles')}
        years=set(); dates=[]
        for k,identity in ids.items():
            files=files_by_key.get(k,[])
            records=store['records'].get(k,[]); verified=[]
            for raw in records:
                r=raw
                pin=pins.get(raw['id'],{})
                correction=pin.get('correction')
                if correction and digest(raw)==pin.get('digest'):
                    r=copy.deepcopy(raw)
                    hits=[row for row in r[correction['field']] if row['name']==correction['name']]
                    if len(hits)==1:
                        hits[0].update({key:correction[key] for key in ('range','investmentIncome','page')})
                    if digest(r)!=pin.get('correctedDigest'):raise ValueError('Review correction digest mismatch')
                reasons=audit_record(r,identity,files,is_house,pins,conflicts)
                if reasons:
                    c['quarantinedRecords']+=1
                    result['exceptions'][r['id']]=reasons
                else:verified.append(r)
            status='verified' if verified else 'collected' if records else 'not collected' if files else 'unavailable'
            c[{'verified':'verifiedProfiles','collected':'collectedProfiles','not collected':'notCollectedProfiles','unavailable':'unavailableProfiles'}[status]]+=1
            result['statuses'][k]=status
            if not verified:continue
            result['records'][k]=verified
            annual=[r for r in verified if r.get('reportType','O')!='P']
            c['annualProfiles']+=bool(annual)
            c['historicalProfiles']+=len({r['year'] for r in annual})>1
            c['transactionProfiles']+=any(r.get('transactions') for r in verified)
            years.update(r['year'] for r in annual);dates.extend(r['reviewed'] for r in verified)
            for r in annual:
                a=total(r['assets'],r.get('schedules',{}).get('A',{}).get('explicitNone')) if r.get('assetsComplete') else None
                l=total(r['liabilities'],r.get('schedules',{}).get('D',{}).get('explicitNone')) if r.get('liabilitiesComplete') else None
                n=bounds(a,l)
                if n and None not in n:c['boundedProfiles']+=1;break
        c['latestReportingYears']=','.join(map(str,sorted(years)))
        c['lastDocumentVerification']=max(dates,default=None)
        c['partialOrUnavailable']=len(ids)-c['boundedProfiles']
        result['coverage'][chamber]=c
    from house_inventory import inventory
    inv=inventory(index,house,result['records'],index['house'].get('rosterKeys'))
    result['houseInventory']={k:v for k,v in inv.items() if k!='filings'}
    return result
def refresh():
    read=lambda x:json.loads((ROOT/x).read_text())
    audit=build(read('docs/personal.json'),read('tools/personal-staging/personal-reviewed.json'),read('tools/personal-staging/senate-personal.json'),read('tools/personal-imports/phase1-pins.json'))
    (ROOT/'docs/personal-audit.json').write_text(json.dumps(audit,separators=(',',':'),ensure_ascii=True)+'\n')
    return audit
if __name__=='__main__':print(json.dumps(refresh()['coverage'],indent=2))
