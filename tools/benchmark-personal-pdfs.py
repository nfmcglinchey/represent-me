"""Independent House text-column benchmark; supply locally retrieved official PDFs.
Does not use production extraction routines. No network or artificial filing data."""
import collections,hashlib,json,re,subprocess,sys,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
store=json.loads((ROOT/'tools/personal-staging/personal-reviewed.json').read_text())
records={r['id']:r for rs in store['records'].values() for r in rs}
public={r['id']:r for rs in json.loads((ROOT/'docs/personal-audit.json').read_text())['records'].values() for r in rs}
def pairs(text):
    text=re.split(r'^S +B:',text,flags=re.M)[0]
    values=[]
    for page in text.split('\f'):
        lines=page.splitlines()
        hdr=next((l for l in lines if 'Value of Asset' in l and 'Income Type' in l),None)
        if not hdr:continue
        a,b=hdr.index('Value of Asset'),hdr.index('Income Type')
        for line in lines[lines.index(hdr)+1:]:
            values.extend(int(x.replace(',','')) for x in re.findall(r'\$([\d,]+)',line[a:b+1]))
    assert len(values)%2==0
    return list(zip(values[::2],values[1::2]))
def liabilities(text):
    text=text.replace('\f','\n')
    section=re.split(r'^S +D:',text,flags=re.M)[1]
    section=re.split(r'^S +E:',section,flags=re.M)[0]
    v=[int(x.replace(',','')) for x in re.findall(r'\$([\d,]+)',section)]
    assert len(v)%2==0
    return list(zip(v[::2],v[1::2]))
def main(folder):
    production=runpy.run_path(str(ROOT/'tools/extract-personal.py'))
    for fid in ('10074914','10077133','10078029','10081390','10077615'):
        f=folder/(fid+'.pdf')
        h=hashlib.sha256(f.read_bytes()).hexdigest()
        t=subprocess.check_output(['pdftotext','-layout',str(f),'-'],text=True)
        a=pairs(t)
        try:l=liabilities(t)
        except AssertionError:l=[];print(fid,'liability benchmark unresolved (non-paired categories)')
        parsed,stats=production['parse'](t,False,production['amount'],production['date'],production['clean'])
        revised=collections.Counter(tuple(x['range']) for x in parsed['A'] if x.get('range') and None not in x['range'])
        assert revised==collections.Counter(a),(fid,'parser finite asset mismatch',revised,collections.Counter(a))
        assert collections.Counter(tuple(x['range']) for x in parsed['D'] if x.get('range') and None not in x['range'])==collections.Counter(l),(fid,'parser liability mismatch')
        print(fid,'revised parser matched',sum(revised.values()),'finite asset ranges and',len(l),'liability ranges; complete?',stats['A']['complete'])
        r=records.get(fid)
        if r:
            assert h==r['sha256']
            actual=collections.Counter(tuple(x['range']) for x in r['assets'] if x.get('range') and None not in x['range'])
            expected=collections.Counter(a)
            if fid=='10081390':
                corrected=collections.Counter(tuple(x['range']) for x in public[fid]['assets'] if x.get('range') and None not in x['range'])
                assert corrected==expected
                print(fid,'corrected publication finite ranges match',sum(corrected.values()))
            if fid in ('10074914','10077133'):
                assert actual==expected
                assert collections.Counter(l)==collections.Counter(tuple(x['range']) for x in r['liabilities'])
            print(fid,'source finite assets',len(a),'stored finite assets',sum(actual.values()),'liability rows',len(l),'matches',actual==expected,'sha256',h)
        else:print(fid,'source finite assets',len(a),'liability rows',len(l),'sha256',h)
if __name__=='__main__':main(Path(sys.argv[1]))
