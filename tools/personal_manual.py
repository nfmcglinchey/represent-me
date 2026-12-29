"""Merge reviewed scanned filings only after exact official index/identity validation."""
import json,re,pathlib
def merge_scans(data,previous,ids,seed=None):
    seed=seed if seed is not None else json.loads((pathlib.Path(__file__).parent/'personal-imports/house-scans.json').read_text())
    queue=previous.setdefault('queue',{})
    for key,rs in seed.items():
        for r in rs:
            fs=[f for y in data['years'].values() for f in y['members'].get(key,[])]
            if ids.get(key,{}).get('id')!=r['bioguide'] or not any((f['id'],f['year'],f['filed'],f['type'],f['url'])==(r['id'],r['year'],r['filed'],r['reportType'],r['source']) for f in fs) or not re.fullmatch(r'[a-f0-9]{64}',r['sha256']):
                continue
            if any(x['id']==r['id'] for k,items in previous['records'].items() for x in items if k!=key):
                continue
            records=previous['records'].setdefault(key,[])
            if not any(x['id']==r['id'] for x in records):
                records.append(r)
            q=queue.setdefault(r['id'],{'attempts':0})
            q.update(state='verified',sha256=r['sha256'],verified=r['reviewed']);q.pop('reason',None)
    return previous
