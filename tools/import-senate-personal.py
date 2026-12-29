"""Import an explicitly human-reviewed official Senate search export; no network."""
import csv, json, pathlib, re, uuid
from datetime import datetime
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(p):return json.loads(p.read_text())
def import_index(store, identities, lines, reviewed):
    byid={v['id']:(k,v) for k,v in identities.items() if v.get('chamber')=='Senate'}
    seen={f['id']:k for k,fs in store['members'].items() for f in fs}
    for bioguide,period,rawdate,docid in csv.reader(lines,delimiter='|'):
        if str(uuid.UUID(docid))!=docid or bioguide not in byid or not re.fullmatch(r'(?:20\d\d|paper)A?',period):raise ValueError('Invalid reviewed index row')
        k,ident=byid[bioguide]
        if docid in seen and seen[docid]!=k:raise ValueError('Conflicting filing identity')
        filed=datetime.strptime(rawdate,'%m/%d/%Y').date().isoformat()
        year=int(period[:4]) if period[:4].isdigit() else None
        kind='A' if period.endswith('A') else 'O'
        label=('Annual amendment' if kind=='A' else 'Annual report')+(f' (CY {year})' if year else ' (paper filing; reporting year unverified)')
        f=dict(id=docid,year=year,filed=filed,type=kind,label=label,url=f'https://efdsearch.senate.gov/search/view/annual/{docid}/' if year else 'https://efdsearch.senate.gov/search/home/',indexReviewed=reviewed)
        store['identities'][k]=ident
        old={x['id']:x for x in store['members'].get(k,[])}
        if docid in old and any(old[docid].get(field)!=f[field] for field in ('year','filed','type')):raise ValueError('Conflicting filing metadata')
        old[docid]=f
        store['members'][k]=sorted(old.values(),key=lambda x:(x['year'] or 0,x['filed']),reverse=True)
        seen[docid]=k
    store.update(status='Manual official index and selected document verification; no unattended Senate collection authorized',attempted=reviewed,indexReviewed=reviewed)
    return store
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('index',type=pathlib.Path);ap.add_argument('reviewed');a=ap.parse_args()
    datetime.strptime(a.reviewed,'%Y-%m-%d')
    target=ROOT/'tools/personal-staging/senate-personal.json'
    data=import_index(load(target),load(ROOT/'tools/personal-staging/personal-reviewed.json')['identities'],a.index.read_text().splitlines(),a.reviewed)
    target.write_text(json.dumps(data,separators=(',',':'))+'\n')
