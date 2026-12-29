"""Offline acceptance fixture for the 120th Congress handoff. Synthetic source
responses are used exclusively inside a temporary directory; never publish them.
Run from repo root. Expected to fail until term and roster import are repaired.
"""
import datetime as dt, json, os, pathlib, runpy, subprocess, tempfile, unittest
from copy import deepcopy
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT=pathlib.Path(__file__).resolve().parent.parent
CURRENT=json.loads((ROOT/'docs/edition.json').read_text())
BASE=deepcopy(CURRENT['official'])
# Known transition of offices, deliberately synthetic ID for incoming House member.
INCOMING=deepcopy(BASE)
INCOMING['houseDate']='2027-01-03'
for x in INCOMING['house']:
    if x['seat']=='KY06': x.update(name='Zach Dembo',id='FIXTURE-DEMBO',party='D',committees=[])
for x in INCOMING['senate']:
    if x['id']=='M000355': x.update(name='Andy Barr',id='B001282',party='R',committees=[])

def add(parent, tag, value):
    ET.SubElement(parent,tag).text=str(value or '')

def house_xml(official):
    root=ET.Element('MemberData',{'publish-date':dt.date.fromisoformat(official['houseDate']).strftime('%B %d, %Y')})
    members=ET.SubElement(root,'members')
    for row in official['house']:
        member=ET.SubElement(members,'member');add(member,'statedistrict',row['seat'])
        info=ET.SubElement(member,'member-info')
        for fld,key in [('official-name','name'),('bioguideID','id'),('party','party')]:add(info,fld,row[key])
        ET.SubElement(member,'committee-assignments')
    return ET.tostring(root)

def senate_xml(official):
    root=ET.Element('senators')
    for row in official['senate']:
        s=ET.SubElement(root,'senator'); add(s,'state',row['seat']);add(s,'bioguideId',row['id']);add(s,'party',row['party'])
        name=ET.SubElement(s,'name'); n=row['name'].split(' ',1);add(name,'first',n[0]);add(name,'last',n[1] if len(n)>1 else '')
    return ET.tostring(root)

class Rollover(unittest.TestCase):
    def fixture(self, at, official):
        calls=[]
        actual_datetime=dt.datetime
        timestamp=actual_datetime.fromisoformat(at)
        class Clock(actual_datetime):
            @classmethod
            def now(cls,tz=None):return timestamp.astimezone(tz) if tz else timestamp.replace(tzinfo=None)
        def fetch(argv,*_a,**_kw):
            url=argv[-1];calls.append(url)
            if url.endswith('MemberData.xml'):return house_xml(official)
            if url.endswith('cvc_member_data.xml'):return senate_xml(official)
            # New-term roll indexes have no entries; never attempt to invent a roll.
            if 'index.asp' in url:return b'<html>No roll calls yet</html>'
            if 'vote_menu_' in url:return b'<vote_summary><congress>120</congress><session>1</session><votes/></vote_summary>'
            raise subprocess.CalledProcessError(22,argv)
        prior=os.getcwd();error=None
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d);pathlib.Path('docs').mkdir();pathlib.Path('docs/edition.json').write_text(json.dumps(CURRENT))
                with patch('datetime.datetime',Clock),patch('subprocess.check_output',fetch):
                    try:runpy.run_path(str(ROOT/'tools/refresh-official.py'),run_name='__main__')
                    except Exception as e:error=e
                result=json.loads(pathlib.Path('docs/edition.json').read_text())
            finally:os.chdir(prior)
        return calls,result,error
    def test_before_noon_keeps_119th(self):
        calls,result,error=self.fixture('2027-01-03T16:59:00+00:00',BASE)
        self.assertFalse(any('/2027/' in u or 'vote_menu_120_' in u for u in calls),calls)
        self.assertEqual(next(r['name'] for r in result['official']['house'] if r['seat']=='KY06'),'Andy Barr')
    def test_noon_verified_directory_without_votes(self):
        calls,result,error=self.fixture('2027-01-03T17:00:00+00:00',INCOMING)
        self.assertTrue(any(u.endswith('MemberData.xml') for u in calls),f'House directory blocked by empty vote feed: {error!r}; {calls}')
        self.assertTrue(any(u.endswith('cvc_member_data.xml') for u in calls),calls)
        self.assertEqual(next(r['name'] for r in result['official']['house'] if r['seat']=='KY06'),'Zach Dembo')
        self.assertEqual({r['name'] for r in result['official']['senate'] if r['seat']=='KY'},{'Andy Barr','Rand Paul'})
        expected={f"{r['congress']}-{r['session']}-{r['chamber']}-{r['number']}" for r in CURRENT['official']['votes']}
        archived=set(result.get('officialHistory',{}))|{f"{r['congress']}-{r['session']}-{r['chamber']}-{r['number']}" for r in result['official'].get('votes',[])}
        self.assertTrue(expected<=archived,'119th votes must survive rollover')
        self.assertTrue(set(CURRENT.get('officialHistory',{}))<=archived,'Prior archive must survive')

if __name__=='__main__':unittest.main()
