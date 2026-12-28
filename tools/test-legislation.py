"""Parser contracts: no claimed law from enrollment, identity mismatch rejected."""
import importlib.util, pathlib, tempfile, zipfile
spec=importlib.util.spec_from_file_location('legislation',pathlib.Path(__file__).with_name('refresh-legislation.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
sample=b'''<billStatus><bill><congress>119</congress><type>HR</type><number>123</number><title>Example bill</title><latestAction><actionDate>2026-01-01</actionDate><text>Presented to President</text></latestAction><actions><item><actionDate>2026-01-01</actionDate><text>Enrolled</text></item></actions><summaries><billSummaries><item><actionDate>2025-01-04</actionDate><actionDesc>Introduced in House</actionDesc><versionCode>00</versionCode><text><![CDATA[<p>Official summary &amp; details</p>]]></text></item></billSummaries></summaries><textVersions><item><date>2026-01-01</date><type>Enrolled Bill</type><formats><item><url>https://www.govinfo.gov/content/pkg/BILLS-119hr123enr/xml/BILLS-119hr123enr.xml</url></item><item><url>https://www.govinfo.gov/content/pkg/BILLS-119hr999enr/xml/BILLS-119hr999enr.xml</url></item></formats></item></textVersions></bill></billStatus>'''
r=m.parse(sample,119,'hr',123)
assert not r['laws'] and r['summaries'][0][1]=='Introduced in House'
assert r['summaries'][0][-1]=='Official summary & details'
assert len(r['versions'][0][2])==1
r=m.parse(sample.replace(b'</bill>',b'<laws><item><number>119-1</number><type>Public Law</type></item></laws></bill>'),119,'hr',123)
assert r['laws']==[['Public Law','119-1']]
try:m.parse(sample,119,'hr',124)
except ValueError:pass
else:raise AssertionError('Wrong bill number accepted')
with tempfile.TemporaryDirectory() as d:
    z=pathlib.Path(d)/'archive.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('BILLSTATUS-119hr123.xml',sample)
    assert m.read_zip(z,119,'hr')[123]['id']=='119-hr-123'
    with zipfile.ZipFile(z,'a') as f:f.writestr('BILLSTATUS-119hr124.xml',sample)
    try:m.read_zip(z,119,'hr')
    except ValueError:pass
    else:raise AssertionError('Invalid archive published')
print('Legislation identity, version, enactment and ZIP validation passed')
with tempfile.TemporaryDirectory() as d:
    z=pathlib.Path(d)/'archive.zip'
    with zipfile.ZipFile(z,'w') as f:
        f.writestr('BILLSTATUS-119hr123.xml',sample)
        f.writestr('BILLSTATUS-119hr124.xml',sample.replace(b'<number>123</number>',b'<number>124</number>').replace(b'<title>Example bill</title>',b''))
    withheld=[];records=m.read_zip(z,119,'hr',withheld)
    assert list(records)==[123] and withheld[0]['id']=='119-hr-124'
print('Incomplete official records are withheld, not invented')
summary=b'''<BillSummaries><item congress="119" measure-type="hr" measure-number="123"><summary summary-id="id119hr123v00"><action-date>2025-01-04</action-date><action-desc>Introduced in House</action-desc><summary-text><![CDATA[<p>Actual official summary</p>]]></summary-text></summary></item></BillSummaries>'''
assert m.parse_summary(summary,119,'hr',123)==[['2025-01-04','Introduced in House','00','Actual official summary']]
try:m.parse_summary(summary.replace(b'id119hr123v00',b'id119hr124v00'),119,'hr',123)
except ValueError:pass
else:raise AssertionError('Mismatched CRS version accepted')
print('Separate BILLSUM record and version identity validated')
