"""Federal Register metadata catalog; no claims of implementation or effectiveness.
FederalRegister.gov is an informational rendition; link authoritative GPO PDFs.
"""
import datetime as dt,json,pathlib,re,subprocess,urllib.parse
from zoneinfo import ZoneInfo
PATH=pathlib.Path('docs/policy.json')
API='https://www.federalregister.gov/api/v1/documents.json'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def fetch(url):
    return json.loads(subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','40',url]))
def record(r,start,end):
    n=r.get('document_number','');d=r.get('publication_date','');title=r.get('title','');typ=r.get('type','');pdf=r.get('pdf_url','')
    require(re.fullmatch(r'\d{4}-\d+',n) and start<=d<=end and title and typ,'Unconfirmed FR metadata')
    expected=f'https://www.govinfo.gov/content/pkg/FR-{d}/pdf/{n}.pdf'
    require(pdf==expected,'Official GPO PDF link mismatch')
    return {'id':n,'date':d,'title':title,'type':typ,'abstract':r.get('abstract') or '', 'agencies':[a['name'] for a in (r.get('agencies') or []) if a.get('name')],'pdf':pdf}
def main():
    today=dt.datetime.now(ZoneInfo('America/New_York')).date()
    end=str(today);start=str(today-dt.timedelta(days=7))
    params={'conditions[publication_date][gte]':start,'conditions[publication_date][lte]':end,'per_page':100,'order':'newest'}
    rows={};page=1
    while True:
        data=fetch(API+'?'+urllib.parse.urlencode(params|{'page':page}))
        total=data['count'];pages=data.get('total_pages',1)
        require(isinstance(total,int) and isinstance(pages,int) and 0<=pages<=50,'Unexpected FR pagination')
        for raw in data['results']:
            r=record(raw,start,end);require(r['id'] not in rows,'Duplicate FR document');rows[r['id']]=r
        if page>=pages:break
        page+=1
    require(len(rows)==total and total>0,'Incomplete or empty Federal Register window')
    old=json.loads(PATH.read_text())
    for r in old.get('records',[]):
        if r['date']<start:rows[r['id']]=r
    # Preserve 90 days of dated monitoring records; longer history remains in Git.
    lower=str(today-dt.timedelta(days=90))
    values=sorted([r for r in rows.values() if r['date']>=lower],key=lambda r:(r['date'],r['id']),reverse=True)
    out={'schema':1,'checked':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'windowStart':start,'windowEnd':end,'verifiedCount':total,'records':values}
    temp=PATH.with_suffix('.tmp');temp.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n');temp.replace(PATH)
    print('Federal Register metadata verified:',total,'recent records',flush=True)
if __name__=='__main__':main()
