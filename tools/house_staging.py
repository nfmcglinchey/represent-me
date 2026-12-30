"""Import source-backed extraction candidates; never pin or publish them."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def merge_candidates(index,store,pins,seed=None):
    seed=seed if seed is not None else json.loads((ROOT/'tools/personal-imports/house-phase2-collected.json').read_text())
    known={f['id']:(k,f) for y in index['years'].values() for k,fs in y['members'].items() for f in fs}
    queue=store.setdefault('queue',{})
    for k,rs in seed['records'].items():
        for r in rs:
            fid=r['id']; item=known.get(fid)
            if fid in pins or not item or item[0]!=k or r['bioguide']!=store['identities'].get(k,{}).get('id'):continue
            f=item[1]
            if (r['source'],r['year'],r['filed'],r.get('reportType','O'))!=(f['url'],f['year'],f['filed'],f['type']) or not re.fullmatch('[a-f0-9]{64}',r.get('sha256','')):continue
            if any(x['id']==fid for key,items in store['records'].items() if key!=k for x in items):continue
            current=store['records'].setdefault(k,[]); previous=next((x for x in current if x['id']==fid),None)
            if previous:
                if previous.get('sha256')!=r['sha256'] or previous.get('reviewed','')>r.get('reviewed',''):continue
                if previous.get('rowParserRevision',0)>4:continue
                current.remove(previous)
            current.append({**r,'rowParserRevision':4})
            q=queue.setdefault(fid,{'attempts':0})
            q.update(state='collected',sha256=r['sha256'],parserRevision=4)
            q.pop('reason',None)
    for fid,q in seed.get('queue',{}).items():
        if fid in known and fid not in pins and (fid not in queue or queue[fid].get('lastAttempt','')<=q.get('lastAttempt','')):queue[fid]=dict(q)
    return store
