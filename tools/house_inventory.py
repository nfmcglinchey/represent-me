"""Account for every current House profile and indexed filing without treating collection as verification."""
from collections import Counter
from datetime import date
def inventory(index, staging, published, roster=None):
    identities=staging['identities']
    current={k:v for k,v in identities.items() if v.get('chamber')=='House'}
    if roster is not None:
        current={k:current.get(k) for k in roster}
    records={r['id']:(k,r) for k,rs in staging['records'].items() for r in rs}
    verified={r['id'] for rs in published.values() for r in rs}
    files={}; profiles={}; collisions=set()
    for y in index['years'].values():
        for k,fs in y['members'].items():
            if k not in current:continue
            for f in fs:
                if f['id'] in files and files[f['id']][0]!=k:collisions.add(f['id'])
                files[f['id']]=(k,f)
    counts=Counter(); filings={}; candidates=Counter()
    for year in index['years'].values():
        for k,rs in year.get('identityReview',{}).items():candidates[k]+=len(rs)
    for k in current:profiles[k]={'identity':'matched' if current[k] else 'unresolved','indexed':0,'annualIndexed':0,'counts':{}}
    for fid,(k,f) in files.items():
        record=records.get(fid); q=staging.get('queue',{}).get(fid,{})
        if fid in collisions or current[k] is None or record and record[0]!=k:
            state,reason='identity-review','Filing identity conflict'
        elif f['type'] not in ('O','P','A'):
            state,reason='metadata-only','Non-financial schedule filing; original portal link'
        elif fid in verified:
            state,reason='verified','Source-reviewed exact snapshot'
        elif record:
            state,reason='collected','Extracted; independent field review outstanding'
        elif q.get('state')=='manual-review':
            state,reason='manual-review',q.get('reason','Scan requires review')
        elif q.get('state') in ('retry','ambiguous'):
            state,reason='retry',q.get('reason','Collection unresolved')
        else:state,reason='pending','Indexed; document retrieval pending'
        counts[state]+=1
        filings[fid]={'profile':k,'type':f['type'],'year':f['year'],'status':state,'reason':reason}
        row=profiles[k];row['indexed']+=1;row['annualIndexed']+=f['type']=='O'
        row['counts'][state]=row['counts'].get(state,0)+1
    for k,row in profiles.items():
        row['identityReviewCandidates']=candidates[k]
        row['status']='indexed' if row['indexed'] else 'identity review pending' if candidates[k] else 'no matching index record; identity or filing availability unresolved'
    return {'profileTotal':len(profiles),'profilesWithIndex':sum(bool(x['indexed']) for x in profiles.values()),'profilesWithoutIndex':sum(not x['indexed'] for x in profiles.values()),'identityUnresolved':sum(x['identity']=='unresolved' for x in profiles.values()),'filingTotal':len(files),'states':dict(sorted(counts.items())),'indexYears':sorted(map(int,index['years'])),'profiles':profiles,'filings':filings}
