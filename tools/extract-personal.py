"""Conservative House text-PDF adapter. Unknown layout or identity is withheld.
Fetch only published Clerk URLs from the verified index, never access-gated Senate data.
"""
import datetime as dt, hashlib, json, pathlib, re, subprocess, tempfile, time, unicodedata
ROOT=pathlib.Path(__file__).resolve().parent.parent
DOC=ROOT/'docs'
MONEY=r'\$\s*[\d,]+(?:\.\d{2})?'
def amount(s):
    s=' '.join(s.split())
    nums=[float(x.replace(',','').replace('$','').strip()) for x in re.findall(MONEY,s)]
    if len(nums)==2 and re.search(r'[-–—]',s) and nums[0]<=nums[1]:return nums
    if len(nums)==1:
        if re.search(r'over|more than|greater than',s,re.I):return [nums[0],None]
        if re.fullmatch(MONEY,s):return nums*2
    return None
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())
def identities():
    ed=json.loads((DOC/'edition.json').read_text())['official']
    import runpy
    roster=runpy.run_path(str(ROOT/'tools/refresh-personal.py'))['load_roster']()
    result={}
    for m in roster:
        surname, given=m['n'].split(', ',1)
        seat=m['st']+str(m['d']).zfill(2) if 'd' in m else m['st']
        options=[x for x in ed['house' if 'd' in m else 'senate'] if x['seat']==seat and x['id'] and norm(surname) in norm(x['name']) and norm(given.split()[0]) in norm(x['name'])]
        if len(options)==1:result[m['st']+'|'+m['n']]={**{k:options[0][k] for k in ('id','seat','name')},'chamber':'House' if 'd' in m else 'Senate'}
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
    if not re.search(r'Filing ID #'+re.escape(f['id'])+r'\b',text) or field(text,'Status')!='Member' or field(text,'State/District')!=identity['seat'] or (norm(name)!=norm(expected) and not any(norm(q+' '+name.split()[-1])==norm(expected) for q in re.findall(r'"([^"]+)"',name))):
        raise ValueError('document identity mismatch')
    if f['type']=='O' and (field(text,'Filing Type')!='Annual Report' or field(text,'Filing Year')!=str(f['year']) or date(field(text,'Filing Date'))!=f['filed']):raise ValueError('report period or filing date mismatch')
def extract(text,f,identity):
    verify_header(text,f,identity)
    sections={k:[] for k in 'ABCDP'}; mode='P' if f['type']=='P' else None; header=None
    for pn,page in enumerate(text.split('\f'),1):
        lines=page.splitlines()
        for i,line in enumerate(lines):
            mark=re.match(r'^S\s+([A-I]):',line)
            if mark:mode=mark[1];header=None;continue
            if mode not in sections:continue
            fields={'A':['Asset','Owner','Value of Asset','Income Type(s)','Income'], 'B':['Asset','Owner','Date','Tx.','Amount'], 'C':['Source','Type','Amount'], 'D':['Owner','Creditor','Date Incurred','Type','Amount of'], 'P':['Owner','Asset','Transaction','Date','Notification','Amount']}[mode]
            if all(k in line for k in fields):
                offsets=[];start=0
                for k in fields:
                    j=line.find(k,start); offsets.append(j);start=j+len(k)
                if min(offsets)>=0:header=offsets
                continue
            if line.strip()=='None disclosed.':sections[mode].append(('none',pn));continue
            if not header or not line.strip():continue
            # Extract each row using fixed header columns, permitting alignment drift of 2 chars.
            if mode=='A':
                o,v,t,inc=header[1:]
                if not re.search(MONEY+r'|Undetermined|None|Over',line[max(0,v-2):t+2],re.I):continue
                if not line[:o-2].strip():continue
                continuation=lines[i+1] if i+1<len(lines) else ''
                # Wrapped second amount or holding name.
                val=line[v-2:t-2].strip()
                if val.endswith('-'):val+=' '+continuation[v-2:t-2].strip()
                name=line[:o-2].strip()
                if i and re.search(MONEY+r'\s*-\s*$',lines[i-1][v-2:t-2].strip()):continue
                if '[' not in name and continuation[:o-2].strip() and not continuation.lstrip().startswith(('D ','L ')):name+=' '+continuation[:o-2].strip()
                # Never publish dependent names or account numbers.
                owner=line[o-2:v-2].strip() or 'Not designated'
                code=re.search(r'\[([A-Z]{2})\]',name)
                if owner not in {'SP','JT','DC','Not designated','SELF'} or not code: sections[mode].append(('unknown',pn));continue
                income=line[inc-2:].strip()
                if income.endswith('-'):income+=' '+continuation[inc-2:].strip()
                if not re.search(r'[-–—]|over|more than',val,re.I) or not amount(val):continue
                kind={'ST':'Stock','MF':'Mutual fund','ETF':'ETF','BA':'Bank account','RP':'Real estate','OL':'Business interest','PE':'Retirement','DB':'Pension','RS':'Restricted stock','WU':'Life insurance','TR':'Trust','BD':'Bond'}.get(code[1],code[1])
                sections[mode].append(dict(name='Dependent holding ('+kind+')' if owner=='DC' else clean(name),owner=owner,kind=kind,range=amount(val),investmentIncome=amount(income) or 'None or not quantified',page=pn))
            elif mode=='D':
                o,c,d,t,v=header
                val=line[v-2:].strip()
                if not re.search(MONEY+r'|Undetermined|Over',val,re.I) or not line[c-2:d-2].strip():continue
                if val.endswith('-') and i+1<len(lines):val+=' '+lines[i+1][v-2:].strip()
                if not re.search(r'[-–—]|over|more than',val,re.I) or not amount(val):continue
                owner=line[:c-2].strip() or 'Not designated'
                if owner not in {'SP','JT','DC','Not designated','SELF'}:sections[mode].append(('unknown',pn));continue
                sections[mode].append(dict(name='Dependent liability' if owner=='DC' else clean(line[c-2:d-2]),owner=owner,kind=clean(line[t-2:v-2]),range=amount(val),page=pn))
            elif mode=='C':
                _,t,v=header
                val=line[v-2:].strip()
                if not val or not line[:t-2].strip():continue
                if not re.fullmatch(r'N/A|'+MONEY,val):continue
                kind=clean(line[t-2:v-2]);sections[mode].append(dict(name=clean(line[:t-2]),kind=kind,owner='SP' if 'spouse' in kind.lower() else 'Not designated',range=amount(val),page=pn))
    if f['type']=='P':
        trades=[]
        for pn,page in enumerate(text.split('\f'),1):
            for line in page.splitlines():
                match=re.match(r'^\s*(.*?)\s{2,}([PSE](?:\s*\((?:partial|full)\))?)\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})\s+('+MONEY+r'\s*[-–]\s*'+MONEY+r')\s*$',line)
                if not match:continue
                name,typ,when,notice,val=match.groups()
                if not name.strip():continue
                parts=re.split(r'\s{2,}',name.strip()); owner=parts[0] if parts[0] in ('SP','JT','DC') else 'Not designated'
                label=parts[-1]
                trades.append(dict(name='Dependent transaction' if owner=='DC' else clean(label),owner=owner,kind={'P':'Purchase','S':'Sale','E':'Exchange'}[typ[0]],date=date(when),notified=date(notice),range=amount(val),page=pn,correction='See original filing; amendment relationship not verified'))
        if not trades:raise ValueError('no supported transaction rows')
        return dict(id=f['id'],bioguide=identity['id'],year=f['year'],filed=f['filed'],source=f['url'],reviewed=dt.date.today().isoformat(),method='partial deterministic PTR extraction',transactions=trades,reportType='P',assets=[],liabilities=[])
    assets=[r for r in sections['A'] if isinstance(r,dict)]
    debts=[r for r in sections['D'] if isinstance(r,dict)]
    # Automatic extraction is partial: layout alone cannot prove omitted/duplicate underlying holdings.
    if f['type']!='O' or not assets:raise ValueError('unsupported or no confidently extracted rows')
    return dict(id=f['id'],bioguide=identity['id'],year=f['year'],filed=f['filed'],source=f['url'],reviewed=dt.date.today().isoformat(),method='partial deterministic text extraction; totals withheld',assetsComplete=False,liabilitiesComplete=False,assets=assets,liabilities=debts,outsideIncome={'status':'Partial extracted Schedule C; see original filing','page':next((r['page'] for r in sections['C'] if isinstance(r,dict)),1)},income=[r for r in sections['C'] if isinstance(r,dict)],transactions=[])
def main():
    data=json.loads((DOC/'personal.json').read_text()); target=DOC/'personal-reviewed.json'
    previous=json.loads(target.read_text()); ids=identities(); records=previous['records']; errors=[]; attempts=0
    existing={r['id'] for rs in records.values() for r in rs}; seen=set(existing)
    # Bounded incremental queue: newest annuals first, no repeated successful download.
    jobs=[]
    for y in data['years'].values():
        for key,fs in y['members'].items():
            if key not in ids:continue
            for f in fs:
                if f['type'] in ('O','P') and f['id'] not in seen and not any(x['type']=='A' and x['year']==f['year'] for x in fs):jobs.append((key,f))
    jobs.sort(key=lambda x:(x[1]['year'],x[1]['id']),reverse=True)
    # Retry transient failures on next maintenance; rotate prior failed IDs to back.
    failed=set(previous.get('failedIds',[]))
    jobs.sort(key=lambda x:x[1]['id'] in failed)
    for key,f in ([x for x in jobs if x[1]['type']=='O'][:8]+[x for x in jobs if x[1]['type']=='P'][:4]):
        attempts+=1
        try:
            if not re.fullmatch(r'https://disclosures-clerk\.house\.gov/public_disc/(?:financial|ptr)-pdfs/\d{4}/\d+\.pdf',f['url']):raise ValueError('unapproved source')
            with tempfile.TemporaryDirectory() as d:
                pdf=pathlib.Path(d)/'source.pdf'
                subprocess.run(['curl','-fsSL','--proto','=https','--max-time','25','--max-filesize','12000000','-o',str(pdf),f['url']],check=True,timeout=30)
                txt=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],timeout=20).decode()
                r=extract(txt,f,ids[key]);r['sha256']=hashlib.sha256(pdf.read_bytes()).hexdigest()
                records.setdefault(key,[]).append(r);seen.add(f['id']);failed.discard(f['id'])
        except (ValueError, OSError, subprocess.SubprocessError, UnicodeError) as e:errors.append({'id':f['id'],'reason':str(e)[:150]});failed.add(f['id'])
        time.sleep(1)
    previous.update(identities={**previous.get('identities',{}),**ids},failedIds=sorted(failed),attempted=dt.datetime.now(dt.timezone.utc).isoformat(),lastErrors=errors,attempts=attempts)
    temp=target.with_suffix('.tmp');temp.write_text(json.dumps(previous,separators=(',',':'),ensure_ascii=False)+'\n');temp.replace(target)
if __name__=='__main__':main()
