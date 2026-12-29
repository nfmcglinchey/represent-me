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
reviewed=json.loads((p/'docs/personal-reviewed.json').read_text())
for k,records in reviewed['records'].items():
 for r in records:
  assert any(f['id']==r['id'] and f['url']==r['source'] for f in data['years'][str(r['year'])]['members'][k])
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
