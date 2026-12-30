"""House coverage and fail-closed Phase 2 regression checks."""
import json,runpy,copy
from pathlib import Path
from collections import Counter
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from house_inventory import inventory
from house_staging import merge_candidates
from personal_audit import build
from personal_manual import merge_scans
read=lambda p:json.loads((ROOT/p).read_text())
i,h,s,p=map(read,['docs/personal.json','tools/personal-staging/personal-reviewed.json','tools/personal-staging/senate-personal.json','tools/personal-imports/phase1-pins.json'])
audit=build(i,h,s,p)
assert audit==read('docs/personal-audit.json')
assert {str(x) for x in range(2008,2027)}<=set(i['years'])
merge_candidates(i,h,p)
merge_scans(i,h,h['identities'])
inv=inventory(i,h,audit['records'],i['house']['rosterKeys'])
assert inv['profileTotal']==i['house']['total']==len(i['house']['rosterKeys'])
assert inv['profilesWithIndex']+inv['profilesWithoutIndex']==inv['profileTotal']
assert inv['filingTotal']==sum(inv['states'].values())==len(inv['filings'])
assert all(x['status'] and x['reason'] for x in inv['filings'].values())
assert any(x['status']=='identity review pending' for x in inv['profiles'].values())
assert inv['states']['collected']>0 and inv['states']['pending']>0
assert '10077615' not in {r['id'] for rs in audit['records'].values() for r in rs}
assert len([x for x in next(r for r in h['records']['NH|Pappas, Chris'] if r['id']=='10077615')['assets'] if x['range'] and x['range'][1] is not None])==31
r=next(r for r in audit['records']['TX|Self, Keith'] if r['id']=='9116197')
assert len(r['transactions'])==4 and r['schedules']['P']['unresolved']==1 and not r['schedules']['P']['complete']
assert {x['page'] for x in r['transactions']}=={1,2}
assert all(x['date']=='2025-01-10' and x['range']==[1001,15000] for x in r['transactions'])
# Actual new source candidate import is idempotent and cannot override pins.
n=sum(map(len,h['records'].values()));merge_candidates(i,h,p);assert sum(map(len,h['records'].values()))==n
seed=read('tools/personal-imports/house-phase2-collected.json')
k=next(iter(seed['records']));bad=copy.deepcopy(seed);bad['records'][k][0]['bioguide']='WRONG'
x={'records':{},'identities':h['identities']};merge_candidates(i,x,p,bad)
assert not any(z['id']==bad['records'][k][0]['id'] for rs in x['records'].values() for z in rs)
# Page-break regression independent of actual filing fixtures.
m=runpy.run_path(str(ROOT/'tools/extract-personal.py'))
sample='''S A: A
Asset                                    Owner Value of Asset      Income Type(s) Income

Retirement account ⇒                          $1,001 - $15,000    Tax-Deferred
\fAsset                                    Owner Value of Asset      Income Type(s) Income
Wrapped holding [5F]

S D: L
None disclosed.
'''
rows,st=m['parse'](sample,False,m['amount'],m['date'],m['clean'])
assert rows['A'][0]['range']==[1001,15000] and rows['A'][0]['pageEnd']==2 and 'Wrapped holding' in rows['A'][0]['name']
assert st['A']['complete']
print('All indexed House filings accounted, scan partial verification, parser page-span, seed idempotence, identity and pin safeguards passed')
