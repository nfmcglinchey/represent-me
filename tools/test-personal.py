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
  assert all(a['range'][0]<=a['range'][1] for a in r['assets']+r['liabilities'])
print('Personal filing index, identity mismatch, duplicate handling, source provenance and published coverage passed')
