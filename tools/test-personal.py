import datetime as dt, io, json, pathlib, runpy, zipfile
import xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parent.parent
m=runpy.run_path(str(p/'tools/refresh-personal.py'))
roster=m['load_roster']()
row={'Prefix':'Hon.','Last':'Barr','First':'Garland "Andy"','Suffix':'','FilingType':'O','StateDst':'KY06','Year':'2025','FilingDate':'8/10/2026','DocID':'10074914'}
assert m['match'](row,roster)['n']=='Barr, Andy'
assert m['match']({**row,'First':'Callie'},roster) is None
assert m['match']({**row,'StateDst':'KY01'},roster) is None
assert m['match']({**row,'FilingType':'C'},roster) is None
assert m['match']({**row,'Prefix':''},roster) is None
def archive(rows):
 root=ET.Element('FinancialDisclosure')
 for r in rows:
  e=ET.SubElement(root,'Member')
  for k,v in r.items():ET.SubElement(e,k).text=v
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:z.writestr('2025FD.xml',ET.tostring(root))
 return b.getvalue()
rows=[row,row]+[{**row,'DocID':str(20000000+i),'First':'Unmatched'} for i in range(50)]
r=m['parse_archive'](archive(rows),2025,roster)
assert r['matchedFilings']==1 and r['totalIndexRows']==52 and r['unmatchedMemberRows']==50
try:m['parse_archive'](archive(rows+[{**row,'FilingDate':'8/11/2026'}]),2025,roster);raise AssertionError('conflicting duplicate accepted')
except ValueError:pass
data=json.loads((p/'docs/personal.json').read_text())
keys={m['key'](r) for r in roster}
actual={k for y in data['years'].values() for k in y['members']}
assert actual<=keys and data['house']['covered']==len(actual)
assert data['senate']['covered']==0
reviewed=json.loads((p/'tools/personal-staging/personal-reviewed.json').read_text())
for k,records in reviewed['records'].items():
 for r in records:
  assert any(f['id']==r['id'] and f['url']==r['source'] for f in (data['years'][str(r['year'])]['members'].get(k) or data['years'][str(r['year'])].get('historicalMembers',{}).get(k,[])))
  assert all(a['range'] is None or a['range'][1] is None or a['range'][0]<=a['range'][1] for a in r['assets']+r['liabilities'])
  assert r.get('bioguide')==reviewed['identities'][k]['id']
print('Personal filing index, identity mismatch, duplicate handling, source provenance and published coverage passed')
extract=runpy.run_path(str(p/'tools/extract-personal.py'))
assert extract['amount']('$1,001 - $15,000')==[1001,15000]
assert extract['amount']('Over $50,000,000')==[50000000,None]
assert extract['amount']('Undetermined') is None
assert extract['amount']('Exempt') is None
assert extract['amount']('$15,000 - $1,001') is None
assert reviewed['records']['NH|Pappas, Chris'][0]['assets'][0]['range']==[15001,50000]
assert not reviewed['records']['NH|Pappas, Chris'][0]['assetsComplete']
assert reviewed['records']['MO|Alford, Mark'][0]['transactions'][0]['kind']=='Sale'
print('Range parsing, real annual partial extraction and actual PTR classification passed')

# Layout regression: multi-line holding, negative-capable liability and explicit
# none are distinguished from missing schedules. Synthetic text is never published.
sample="""S A: A
Asset                                      Owner Value of Asset      Income Type(s) Income

Portfolio ⇒                                SP    $100,001 -          Interest       $201 - $1,000
Wrapped fund [MF]                                $250,000

S B: T
None disclosed.

S C: E
None disclosed.

S D: L
None disclosed.
"""
parsed,status=extract['parse'](sample,False,extract['amount'],extract['date'],extract['clean'])
assert status['A']['complete'] and parsed['A'][0]['range']==[100001,250000]
assert 'Wrapped fund' in parsed['A'][0]['name'] and parsed['A'][0]['owner']=='SP'
assert status['D']['explicitNone'] and status['D']['complete']
_,missing=extract['parse'](sample.split('S D:')[0],False,extract['amount'],extract['date'],extract['clean'])
assert not missing['D']['complete']
_,ambiguous=extract['parse'](sample.replace('$250,000','Unknown'),False,extract['amount'],extract['date'],extract['clean'])
assert not ambiguous['A']['complete']
assert extract['amount']('$100 - $500 unexplained') is None
from personal_health import coverage,bounded
assert not bounded({'assetsComplete':True,'assets':[{'range':[100,None]}]},'assets','A')
assert bounded({'assetsComplete':True,'assets':[],'schedules':{'A':{'explicitNone':True}}},'assets','A')
assert coverage(data,reviewed)['boundedProfiles']<=coverage(data,reviewed)['annualProfiles']
print('Column wrap, explicit none versus missing, unresolved range and coverage tests passed')

# Independent endpoint enumeration over signed, open and finite cases.
from personal_math import total,bounds,midpoint
from itertools import product
for a0,a1,l0,l1 in product(range(5),repeat=4):
 if a1<a0 or l1<l0:continue
 values=[a-l for a in range(a0,a1+1) for l in range(l0,l1+1)]
 assert bounds([a0,a1],[l0,l1])==[min(values),max(values)]
assert bounds([100,None],[50,150])==[-50,None]
assert bounds([100,200],[50,None])==[None,150]
assert bounds([100,None],[50,None]) is None
assert total([],False) is None and total([],True)==[0,0]
assert midpoint([-50,150])==50 and midpoint([None,150]) is None
senate=json.loads((p/'tools/personal-staging/senate-personal.json').read_text())
sr=senate['records']['KY|Paul, Rand'][0]
assert sr['bioguide']=='P000603' and sr['source']==senate['members']['KY|Paul, Rand'][0]['url']
assert sr['year']==2025 and sr['filed']=='2026-08-13'
assert len(sr['assets'])==50 and sum(r['container'] for r in sr['assets'])==3
assert len(sr['transactions'])==30 and sr['liabilities'][0]['range']==[50001,100000]
assert len([r for r in sr['income'] if r['owner']=='SP'])==2 and not sr['assetsComplete']
assert len({r['rowId'] for r in sr['assets']})==50
assert all(r['range'] is None or r['range'][1] is None or r['range'][0]<=r['range'][1] for r in sr['assets']+sr['income']+sr['transactions'])
print('Independent exhaustive finite range benchmark, open bounds and official Senate filing integrity passed')

from personal_math import inflation
from personal_health import senate_coverage
from personal_privacy import minimize
assert inflation([-100,100],313689)==[-103,103]
assert inflation([-100,-50],313689)==[-103,-51]
assert inflation([100,200],321943)==[100,200]
assert inflation([None,200],321943) is None
count,sc=senate_coverage(senate,reviewed['identities'],data['senate']['total'])
assert count>=90 and sc['annualProfiles']==3 and sc['boundedProfiles']==0
assert sc['pendingDocuments']>90 and sc['amendmentsAwaitingReconciliation']>0
assert minimize({'owner':'DC','name':'Private child name','kind':'Stock','range':[1,10]},'assets')['name']=='Dependent holding'
assert '[address withheld]' in minimize({'name':'Rental 123 Maple Road','kind':'Property'},'assets')['name']
assert minimize({'name':'caregiver','kind':'disabled son'},'income')['kind']=='Private detail withheld'
print('Senate nationwide index, coverage, inflation arithmetic and publication privacy passed')

from personal_manual import merge_scans
import copy
seed=json.loads((p/'tools/personal-imports/house-scans.json').read_text())
a={'records':{},'queue':{}}
merge_scans(data,a,reviewed['identities'],seed)
merge_scans(data,a,reviewed['identities'],seed)
rr=a['records']['WI|Moore, Gwen'][0]
assert len(a['records']['WI|Moore, Gwen'])==1 and rr['income'][0]['range']==[18907,18907] and rr['liabilities'][0]['range']==[50001,100000] and not rr['assetsComplete']
bad={'WI|Moore, Gwen':copy.deepcopy(seed['WI|Moore, Gwen'])};bad['WI|Moore, Gwen'][0]['bioguide']='WRONG'
assert not merge_scans(data,{'records':{}},reviewed['identities'],bad)['records']
print('Actual five-page scan, indefinite value, verified liability checkbox, idempotent import and identity quarantine passed')
