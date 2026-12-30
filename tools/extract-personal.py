"""Conservative House text-PDF adapter. Unknown layout or identity is withheld.
Fetch only published Clerk URLs from the verified index, never access-gated Senate data.
"""
import argparse, sys, datetime as dt, hashlib, json, pathlib, re, subprocess, tempfile, time, unicodedata
ROOT=pathlib.Path(__file__).resolve().parent.parent
DOC=ROOT/'docs'
sys.path.insert(0,str(ROOT/'tools'))
from personal_pdf import parse
MONEY=r'\$\s*[\d,]+(?:\.\d{2})?'
def amount(s):
    s=' '.join(s.split())
    def number(x):
        n=float(x.replace(',','').replace('$','').strip())
        return int(n) if n.is_integer() else n
    m=re.fullmatch('('+MONEY+r')\s*[-–—]\s*('+MONEY+')',s)
    if m:
        lo,hi=map(number,m.groups())
        return [lo,hi] if lo<=hi else None
    m=re.fullmatch(r'(?:over|more than|greater than)\s+('+MONEY+')',s,re.I)
    if m:return [number(m[1]),None]
    if re.fullmatch(MONEY,s):return [number(s)]*2
    return None
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())
def official_match(surname,given,name):
    name=re.sub(r'[, ]+(?:Jr\.?|Sr\.?|II|III|IV)$','',name)
    return norm(name.split()[0])==norm(given.split()[0]) and norm(' '.join(name.split()[-len(surname.split()):]))==norm(surname)
def identities():
    ed=json.loads((DOC/'edition.json').read_text())['official']
    import runpy
    roster=runpy.run_path(str(ROOT/'tools/refresh-personal.py'))['load_roster']()
    result={}
    for m in roster:
        surname, given=m['n'].split(', ',1)
        seat=m['st']+str(m['d']).zfill(2) if 'd' in m else m['st']
        options=[x for x in ed['house' if 'd' in m else 'senate'] if x['seat']==seat and x['id'] and official_match(surname,given,x['name'])]
        if len(options)==1:result[m['st']+'|'+m['n']]={**{k:options[0][k] for k in ('id','seat','name')},'chamber':'House' if 'd' in m else 'Senate','surname':surname,'given':given}
    return result
def date(s):return dt.datetime.strptime(s,'%m/%d/%Y').date().isoformat()
def field(text,k):
    m=re.search(r'^'+re.escape(k)+r':\s+([^\n]+)',text,re.M)
    return m.group(1).strip() if m else ''
def clean(s):
    # No account identifiers, dependent names or explanatory free text.
    return re.sub(r'(?i)\b(?:xx|ending in|acct\.?\s*#?)\s*\d+\b','[redacted]',s).strip()
def verify_header(text,f,identity):
    name=field(text,'Name').removeprefix('Hon. ').strip()
    expected=identity['name']
    # The official directory may include a middle initial absent from the
    # Clerk filing. Require exact surname + first name (or explicitly quoted
    # nickname), exact current seat, filing ID, and official Member status.
    def names_match():
        if norm(name)==norm(expected):return True
        surname=identity.get('surname')
        given=identity.get('given')
        if not surname or not given:return False
        plain=re.sub(r'[, ]+(?:Jr\.?|Sr\.?|II|III|IV)$','',name)
        if not plain:return False
        return norm(' '.join(plain.split()[-len(surname.split()):]))==norm(surname) and (norm(plain.split()[0])==norm(given.split()[0]) or norm(given.split()[0]) in {norm(q) for q in [a or b for a,b in re.findall(r"\"([^\"]+)\"|'([^']+)'",plain)]})
    if not re.search(r'Filing ID #'+re.escape(f['id'])+r'\b',text) or field(text,'Status')!='Member' or field(text,'State/District')!=identity['seat'] or not names_match():
        raise ValueError('document identity mismatch')
    if f['type'] in ('O','A') and (field(text,'Filing Type')!=('Annual Report' if f['type']=='O' else 'Amendment Report') or field(text,'Filing Year')!=str(f['year']) or date(field(text,'Filing Date'))!=f['filed']):raise ValueError('report period or filing date mismatch')
    if f['type']=='P':
        signed=re.findall(r'^Digitally Signed:.*?(\d{2}/\d{2}/\d{4})\s*$',text,re.M)
        if len(signed)!=1 or date(signed[0])!=f['filed']:raise ValueError('PTR signature and index filing date unresolved')
def extract(text,f,identity):
    verify_header(text,f,identity)
    sections,status=parse(text,f['type']=='P',amount,date,clean)
    base=dict(id=f['id'],bioguide=identity['id'],year=f['year'],filed=f['filed'],source=f['url'],reviewed=dt.date.today().isoformat(),schedules=status)
    if f['type']=='P':
        if not sections['P']:raise ValueError('no supported transaction rows')
        return dict(base,method='deterministic PTR extraction; see schedule status',transactions=sections['P'],reportType='P',assets=[],liabilities=[])
    if f['type'] not in ('O','A') or not (sections['A'] or status['A']['explicitNone']):raise ValueError('unsupported or no confidently extracted rows')
    return dict(base,reportType=f['type'],method='deterministic electronic PDF extraction; disclosed schedules only',assetsComplete=status['A']['complete'],liabilitiesComplete=status['D']['complete'],assets=sections['A'],liabilities=sections['D'],**({'amendmentStatus':'Unreconciled; requires source-level comparison with original'} if f['type']=='A' else {}),outsideIncome={'status':'Schedule C: '+('no reported items' if status['C']['explicitNone'] else 'extracted rows; check original filing'),'page':next((r['page'] for r in sections['C']),1)},income=sections['C'],transactions=sections['B'])
def main():
    cli=argparse.ArgumentParser();cli.add_argument('--annual-limit',type=int,default=30);cli.add_argument('--ptr-limit',type=int,default=12);cli.add_argument('--scan-limit',type=int,default=2);cli.add_argument('--budget',type=int,default=450);cli.add_argument('--backfill',action='store_true');cli.add_argument('--target',type=pathlib.Path);a=cli.parse_args()
    if a.backfill:a.annual_limit=180;a.ptr_limit=30;a.scan_limit=12;a.budget=850
    data=json.loads((DOC/'personal.json').read_text()); target=a.target or DOC.parent/'tools/personal-staging/personal-reviewed.json'
    previous=json.loads(target.read_text()); ids=identities(); records=previous['records']; errors=[]; attempts=0
    from personal_manual import merge_scans
    from house_staging import merge_candidates
    pins=json.loads((ROOT/'tools/personal-imports/phase1-pins.json').read_text())
    previous['identities']={**previous.get('identities',{}),**ids}
    merge_candidates(data,previous,pins)
    merge_scans(data,previous,ids)
    existing={r['id'] for rs in records.values() for r in rs}; queue=previous.get('queue',{})
    now=dt.datetime.now(dt.timezone.utc); today=now.date().isoformat(); deadline=time.monotonic()+a.budget
    jobs=[]; amendments=[]
    for y in data['years'].values():
        for key,fs in y['members'].items():
            if key not in ids:continue
            for f in fs:
                if f['type']=='A' and not any(r['id']==f['id'] and r.get('reconciles') for r in records.get(key,[])):amendments.append(f['id'])
                if f['type'] not in ('O','P','A') or f['id'] in existing:continue
                q=queue.setdefault(f['id'],{'state':'pending','attempts':0})
                if q.get('reason') in ('document identity mismatch','no supported transaction rows') and q.get('parserRevision')!=4:
                    q.pop('retryAfter',None);q['parserRevision']=4
                if q['state'] in ('manual-review','ambiguous') or q.get('retryAfter','')>today:continue
                jobs.append((key,f))
    # Breadth first: unrepresented members, oldest attempt, then latest report;
    # scanned legacy IDs are handled in a separate small queue.
    def priority(item):
        key,f=item
        represented=any(r.get('reportType','O')==f['type'] and r['year']>=f['year'] for r in records.get(key,[]))
        return (represented,queue[f['id']]['attempts'], -f['year'],-int(f['id']))
    jobs.sort(key=priority)
    electronic=[x for x in jobs if int(x[1]['id'])>=10000000]
    scans=[x for x in jobs if int(x[1]['id'])<10000000]
    # Existing failures are inspected first, rather than cycling forever.
    scans.sort(key=lambda x:(x[1]['id'] not in previous.get('failedIds',[]),priority(x)))
    annuals=[x for x in electronic if x[1]['type']=='O']
    amendment_jobs=[x for x in electronic if x[1]['type']=='A']
    amendment_slots=min(len(amendment_jobs),max(1,a.annual_limit//5)) if a.annual_limit else 0
    a.annual_limit-=amendment_slots
    # Reserve some slots for dated historical continuity even while new
    # members are still waiting for their first annual report.
    historical=[x for x in annuals if any(r.get('reportType')!='P' and r['year']>x[1]['year'] for r in records.get(x[0],[]))]
    first=[]; seen_members=set()
    for item in annuals:
        if item[0] not in seen_members:first.append(item);seen_members.add(item[0])
    reserved=historical[:a.annual_limit//5] if not a.backfill else []
    annuals=first+[x for x in annuals if x not in first]
    selected=amendment_jobs[:amendment_slots]+reserved+[x for x in annuals if x not in reserved][:a.annual_limit-len(reserved)]+[x for x in electronic if x[1]['type']=='P'][:a.ptr_limit]+scans[:a.scan_limit]
    for key,f in selected:
        if time.monotonic()>deadline:break
        attempts+=1; q=queue[f['id']];q.update(attempts=q['attempts']+1,lastAttempt=today)
        try:
            if not re.fullmatch(r'https://disclosures-clerk\.house\.gov/public_disc/(?:financial|ptr)-pdfs/\d{4}/\d+\.pdf',f['url']):raise ValueError('unapproved source')
            with tempfile.TemporaryDirectory() as d:
                pdf=pathlib.Path(d)/'source.pdf'
                subprocess.run(['curl','-fsSL','--proto','=https','--max-time','18','--max-filesize','12000000','-o',str(pdf),f['url']],check=True,timeout=22)
                txt=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],timeout=15).decode()
                raw=pdf.read_bytes()
                if not raw.startswith(b'%PDF-'):raise ValueError('source did not return a PDF')
                digest=hashlib.sha256(raw).hexdigest()
                if len(txt.strip())<80:
                    # OCR detects document type only; handwritten values and
                    # checkboxes cannot safely establish amounts/identity.
                    q.update(state='manual-review',reason='Scanned PDF; image values require independent human verification',sha256=digest)
                    try:
                        image=pathlib.Path(d)/'page'
                        subprocess.run(['pdftoppm','-f','1','-l','1','-r','160','-png','-singlefile',str(pdf),str(image)],check=True,timeout=15)
                        ocr=subprocess.check_output(['tesseract',str(image)+'.png','stdout'],stderr=subprocess.DEVNULL,timeout=25).decode()
                        q['ocrTextDetected']=len(ocr.strip())>80
                        # Render additional pages for review triage, never publish unchecked OCR.
                        count=0
                        info=subprocess.check_output(['pdfinfo',str(pdf)],timeout=10).decode()
                        pages=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1]);q['pageCount']=pages
                        for page in range(2,min(pages,20)+1):
                            if time.monotonic()>deadline:break
                            subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-r','180','-png','-singlefile',str(pdf),str(image)],check=True,timeout=15,stderr=subprocess.DEVNULL)
                            more=subprocess.check_output(['tesseract',str(image)+'.png','stdout'],stderr=subprocess.DEVNULL,timeout=25).decode()
                            count+=bool(more.strip())
                        q['ocrAdditionalPagesDetected']=count
                    except (OSError,subprocess.SubprocessError,UnicodeError,TypeError,ValueError):q['ocrTextDetected']=False
                    errors.append({'id':f['id'],'reason':q['reason']});continue
                r=extract(txt,f,ids[key]);r['sha256']=digest
                if r['bioguide']!=ids[key]['id']:raise ValueError('identity conflict')
                records.setdefault(key,[]).append(r);existing.add(f['id']);q.update(state='collected',sha256=digest,collected=today,parserRevision=4);q.pop('reason',None)
        except (ValueError, OSError, subprocess.SubprocessError, UnicodeError) as e:
            q.update(state='retry',reason=str(e)[:150],retryAfter=(now.date()+dt.timedelta(days=min(30,2**min(q['attempts'],5)))).isoformat())
            errors.append({'id':f['id'],'reason':q['reason']})
        finally:time.sleep(0.8)
    previous.update(identities={**previous.get('identities',{}),**ids},queue=queue,amendmentsPending=sorted(set(amendments)),failedIds=sorted({k for k,v in queue.items() if v['state'] in ('retry','manual-review','ambiguous')}| (set(previous.get('failedIds',[]))-existing-{k for k,v in queue.items() if v['state'] in ('verified','collected')})),attempted=now.isoformat(),lastErrors=errors,attempts=attempts)
    from personal_privacy import minimize_store
    minimize_store(previous)
    temp=target.with_suffix('.tmp');temp.write_text(json.dumps(previous,separators=(',',':'),ensure_ascii=False)+'\n');temp.replace(target)
    print('Personal document extraction:',attempts,'attempted;',len(existing),'source records;',len(errors),'exceptions')
if __name__=='__main__':main()
