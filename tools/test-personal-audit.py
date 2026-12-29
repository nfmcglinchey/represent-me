"""Audit gate acceptance tests; source snapshots are not synthetic production data."""
import copy,json,sys
from pathlib import Path
from personal_audit import build,digest,ROOT
from personal_math import total,bounds,inflation,MAX
read=lambda p:json.loads((ROOT/p).read_text())
i,h,s,p=(read(x) for x in ('docs/personal.json','tools/personal-staging/personal-reviewed.json','tools/personal-staging/senate-personal.json','tools/personal-imports/phase1-pins.json'))
assert not (ROOT/'docs/personal-reviewed.json').exists() and not (ROOT/'docs/senate-personal.json').exists()
a=build(i,h,s,p)
assert a==read('docs/personal-audit.json')
for chamber in ('house','senate'):
 c=a['coverage'][chamber]
 assert sum(c[x] for x in ('notCollectedProfiles','collectedProfiles','verifiedProfiles','unavailableProfiles'))==sum(v['chamber'].lower()==chamber for v in h['identities'].values())
 assert c['boundedProfiles']<=c['verifiedProfiles']
assert a['coverage']['house']['quarantinedRecords']>0
assert len(a['records']['KY|Barr, Andy'][0]['assets'])==59
assert bounds(total(a['records']['KY|Barr, Andy'][0]['assets']),total(a['records']['KY|Barr, Andy'][0]['liabilities']))==[-43941,2266999]
assert bounds(total(a['records']['NY|Gillen, Laura'][0]['assets']),total(a['records']['NY|Gillen, Laura'][0]['liabilities']))==[-27989,1194995]
assert a['records']['WI|Baldwin, Tammy'][0]['income'][0]['range']==[5947.16,5947.16]
assert not a['records']['WI|Moore, Gwen'][0]['assetsComplete']
assert a['records']['CA|Barragan, Nanette'][0]['reconciles']
for key,mutation in [('amount',lambda r:r['assets'][0].update(range=[1,2])),('identity',lambda r:r.update(bioguide='WRONG')),('page',lambda r:r['assets'][0].pop('page')),('date',lambda r:r.update(filed='1900-01-01'))]:
 x=copy.deepcopy(h);mutation(x['records']['KY|Barr, Andy'][0])
 assert 'KY|Barr, Andy' not in build(i,x,s,p)['records'],key
x=copy.deepcopy(i)
x['years']['2026']['members'].setdefault('KY|Barr, Andy',[]).append({'id':'unknown','year':None,'type':'A','filed':'2026-12-29'})
assert 'KY|Barr, Andy' not in build(x,h,s,p)['records']
assert total([{'range':[MAX,MAX]},{'range':[1,1]}]) is None
assert total([{'range':[1.0,2.0]}])==[1,2]
assert total([{'range':[True,2]}]) is None
assert total([{'range':[1.5,2]}]) is None
assert total([{'range':[1,None]}])==[1,None]
assert inflation([-MAX,MAX],214537) is None
print('Audit manifest, tamper/identity/locator/amendment quarantine, roster coverage, source snapshots, overflow and range acceptance passed')
