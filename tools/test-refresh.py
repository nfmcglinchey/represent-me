"""Validate the generated bundle and prove failed fetches never replace it."""
import collections,json,os,pathlib,shutil,subprocess,sys,tempfile
p=pathlib.Path('docs/edition.json'); o=json.loads(p.read_text())['official']
assert len(o['house'])==441 and len({r['seat'] for r in o['house']})==441
assert len(o['senate'])==100 and len(collections.Counter(r['seat'] for r in o['senate']))==50
assert all(v==2 for v in collections.Counter(r['seat'] for r in o['senate']).values())
assert {v['chamber'] for v in o['votes']}=={'House','Senate'}
for r in o['votes']:
    assert len({m[0] for m in r['members']})==len(r['members'])
    assert len(r['members']) >= (400 if r['chamber']=='House' else 95)
    if r['totals'] is not None:
        c=collections.Counter(m[4] for m in r['members'])
        assert r['totals']==[c['Yea']+c['Yes'],c['Nay']+c['No'],c['Present'],c['Not Voting']+c['Not voting']]
root=pathlib.Path.cwd()
with tempfile.TemporaryDirectory() as name:
    work=pathlib.Path(name); (work/'docs').mkdir()
    bad=work/'curl'; bad.write_text('#!/bin/sh\nexit 22\n'); bad.chmod(0o755)
    for script,file in [('refresh-official.py','edition.json'),('refresh-finance.py','fec.js')]:
        before=(root/'docs'/file).read_bytes(); target=work/'docs'/file; target.write_bytes(before)
        r=subprocess.run([sys.executable,str(root/'tools'/script)],cwd=work,env={**os.environ,'PATH':name+os.pathsep+os.environ['PATH']},capture_output=True)
        assert r.returncode!=0 and target.read_bytes()==before,script
print('Nationwide coverage, verified roll totals, and failed-fetch retention passed')
