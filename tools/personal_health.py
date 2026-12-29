"""Shared coverage accounting; do not count incomplete/open ranges as bounded."""
def bounded(r,k,letter):
    rows=r.get(k,[])
    return r.get(k+'Complete') and (
        bool(rows) and all(isinstance(x.get('range'),list) and len(x['range'])==2 and all(isinstance(v,(int,float)) for v in x['range']) for x in rows)
        or not rows and r.get('schedules',{}).get(letter,{}).get('explicitNone'))
def coverage(personal,reviewed):
    current={k for y in personal['years'].values() for k in y['members']}
    available={k:{f['id']:f for y in personal['years'].values() for f in y['members'].get(k,[])} for k in current}
    valid={}
    for k,rs in reviewed['records'].items():
        if k not in available:continue
        fs=available[k]
        valid[k]=[r for r in rs if r['id'] in fs and r.get('bioguide')==reviewed.get('identities',{}).get(k,{}).get('id') and not any(f['year']==r['year'] and f['id']!=r['id'] and f['id'] not in r.get('reconciles',[]) and (f['type']=='A' or r.get('reportType')!='P' and f['type']=='O' and f['filed']>=r['filed']) for f in fs.values())]
    annual=sum(any(r.get('reportType')!='P' for r in rs) for rs in valid.values())
    finite=sum(any(bounded(r,'assets','A') and bounded(r,'liabilities','D') for r in rs) for rs in valid.values())
    queue=reviewed.get('queue',{})
    return dict(annualProfiles=annual,boundedProfiles=finite,partialOrUnavailable=personal['house']['total']-finite,historicalProfiles=sum(len({r['year'] for r in rs if r.get('reportType')!='P'})>1 for rs in valid.values()),transactionProfiles=sum(any(r.get('transactions') for r in rs) for rs in valid.values()),latestReportingYears=','.join(map(str,sorted({r['year'] for rs in valid.values() for r in rs if r.get('reportType')!='P'}))),lastAttempt=reviewed.get('attempted'),lastDocumentVerification=max((r['reviewed'] for rs in valid.values() for r in rs),default=None),parseFailures=len(reviewed.get('failedIds',[])),manualScanReview=sum(q['state']=='manual-review' for q in queue.values()),pendingDocuments=sum(q['state']=='pending' for q in queue.values()),retryDocuments=sum(q['state']=='retry' for q in queue.values()),identityConflicts=sum('identity' in q.get('reason','') for q in queue.values()),amendmentsAwaitingReconciliation=len(reviewed.get('amendmentsPending',[])),errors=reviewed.get('lastErrors',[]))


def senate_coverage(store, identities, total):
    current={k:v for k,v in identities.items() if v.get('chamber')=='Senate'}
    indexed={k:fs for k,fs in store['members'].items() if k in current and current[k]['id']==store['identities'].get(k,{}).get('id')}
    valid={}
    for k,fs in indexed.items():
        valid[k]=[r for r in store['records'].get(k,[]) if r.get('bioguide')==current[k]['id'] and any(f['id']==r['id'] for f in fs) and not any(f['id']!=r['id'] and f['id'] not in r.get('reconciles',[]) and (f['year']==r['year'] or f['year'] is None and f['type']=='A') and (f['type']=='A' or f['type']=='O' and f['filed']>=r['filed']) for f in fs)]
    annual=sum(any(r.get('reportType')!='P' for r in rs) for rs in valid.values())
    finite=sum(any(bounded(r,'assets','A') and bounded(r,'liabilities','D') for r in rs) for rs in valid.values())
    return len(indexed),dict(annualProfiles=annual,boundedProfiles=finite,partialOrUnavailable=total-finite,
        transactionProfiles=sum(any(r.get('transactions') for r in rs) for rs in valid.values()),
        historicalProfiles=sum(len({r['year'] for r in rs if r.get('reportType')!='P'})>1 for rs in valid.values()),
        latestReportingYears=','.join(map(str,sorted({r['year'] for rs in valid.values() for r in rs if r.get('reportType')!='P'}))),
        lastDocumentVerification=max((r['reviewed'] for rs in valid.values() for r in rs),default=None),
        lastAttempt=store['attempted'],amendmentsAwaitingReconciliation=sum(f['type']=='A' and not any(f['id']==r['id'] or f['id'] in r.get('reconciles',[]) for r in valid[k]) for k,fs in indexed.items() for f in fs),
        pendingDocuments=sum(not any(f['id']==r['id'] or f['id'] in r.get('reconciles',[]) for r in valid[k]) for k,fs in indexed.items() for f in fs),
        status=store['status'])
