"""Ingest official LOC/CRS bill status from GPO bulk ZIPs, without API keys.
Publish a whole congress only after every archive and record validates.
The CRS summary is version-labelled, never interpreted as final law.
"""
import datetime as dt, hashlib, html.parser, json, os, pathlib, re, shutil, subprocess, tempfile, zipfile, xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
TYPES={'hr':'house-bill','s':'senate-bill','hjres':'house-joint-resolution','sjres':'senate-joint-resolution','hconres':'house-concurrent-resolution','sconres':'senate-concurrent-resolution','hres':'house-resolution','sres':'senate-resolution'}
BASE='https://www.govinfo.gov/bulkdata/BILLSTATUS'
DOC=pathlib.Path('docs')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def val(n,k):
    return ' '.join((n.findtext(k) or '').split())
class Plain(html.parser.HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True);self.parts=[]
    def handle_data(self,s):self.parts.append(s)
    def handle_starttag(self,t,a):
        if t in ('p','li','br','div'):self.parts.append(' ')
def plain(s):
    p=Plain();p.feed(s);return ' '.join(''.join(p.parts).split())
class IncompleteRecord(ValueError): pass
def parse(raw,congress,kind,num):
    root=ET.fromstring(raw)
    b=root.find('bill') if root.tag!='bill' else root
    require(b is not None,'No bill element')
    rawtype=(val(b,'type') or val(b,'billType')).lower();rawtype='hr' if rawtype=='h' else rawtype
    require(val(b,'congress')==str(congress) and rawtype==kind and (val(b,'number') or val(b,'billNumber'))==str(num),'Bill identity mismatch')
    title=val(b,'title');latest=b.find('latestAction')
    if not (title and latest is not None and val(latest,'actionDate') and val(latest,'text')):
        raise IncompleteRecord('Missing bill title or latest action')
    def date(s):
        require(re.fullmatch(r'\d{4}-\d{2}-\d{2}',s) is not None,'Invalid date '+s)
        dt.date.fromisoformat(s);return s
    last=date(val(latest,'actionDate'))
    actions=[]
    for a in b.findall('actions/item'):
        d=val(a,'actionDate');t=val(a,'text')
        if d and t:actions.append([date(d),t,val(a,'type')])
    summaries=[]
    for s in b.findall('summaries/billSummaries/item')+b.findall('summaries/item')+b.findall('summaries/summary'):
        d=val(s,'actionDate'); label=val(s,'actionDesc') or val(s,'name'); body=plain(s.findtext('text') or '')
        if d and label and body:summaries.append([date(d),label,val(s,'versionCode'),body])
    versions=[]
    for v in b.findall('textVersions/item'):
        urls=[val(f,'url') for f in v.findall('formats/item')]
        urls=[u for u in urls if re.match(r'https://www\.govinfo\.gov/(content/pkg|app/details)/BILLS-'+str(congress)+kind+str(num)+r'[a-z]+(?:/|$)',u)]
        if urls:versions.append([val(v,'date'),val(v,'type'),urls])
    laws=[]
    for l in b.findall('laws/item'):
        number=val(l,'number');typ=val(l,'type')
        if re.fullmatch(str(congress)+r'-\d+',number) and typ.lower() in ('public law','private law'):
            laws.append([typ,number])
    amendments=[]
    for a in b.findall('amendments/item')+b.findall('amendments/amendment'):
        n=val(a,'number');t=val(a,'type').lower();c=val(a,'congress') or str(congress)
        if c==str(congress) and n.isdigit() and t in ('hamdt','samdt'):amendments.append([t,int(n),val(a,'description') or val(a,'purpose')])
    key=f'{congress}-{kind}-{num}'
    return dict(id=key,congress=congress,type=kind,number=num,title=title,date=last,latest=val(latest,'text'),url=f'https://www.congress.gov/bill/{congress}/{kind}/{num}',source=f'{BASE}/{congress}/{kind}/BILLSTATUS-{congress}{kind}{num}.xml',actions=actions,summaries=summaries,versions=versions,laws=laws,amendments=amendments)
def dump(p,value):
    p.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')
def read_zip(path,congress,kind,withheld=None):
    records={};seen=set()
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():continue
            name=pathlib.PurePosixPath(info.filename).name
            match=re.fullmatch(f'BILLSTATUS-{congress}{kind}(\\d+)\\.xml',name,re.I)
            require(match is not None,'Unexpected archive file '+name)
            num=int(match[1]);require(num>0 and num not in seen,'Duplicate bill number');seen.add(num)
            require(info.file_size<100_000_000,'Oversized bill XML')
            try: records[num]=parse(z.read(info),congress,kind,num)
            except IncompleteRecord as e:
                if withheld is None: raise
                withheld.append({'id':f'{congress}-{kind}-{num}','reason':str(e)})
    return records
def parse_summary(raw,congress,kind,num):
    root=ET.fromstring(raw)
    item=root.find('item')
    require(item is not None and item.get('congress')==str(congress) and item.get('measure-type')==kind and item.get('measure-number')==str(num),'BILLSUM identity mismatch')
    out=[]
    for s in item.findall('summary'):
        identity=s.get('summary-id','');match=re.fullmatch(f'id{congress}{kind}{num}v([0-9]+)',identity,re.I)
        require(match is not None,'BILLSUM version identity mismatch')
        date=val(s,'action-date');label=val(s,'action-desc');body=plain(s.findtext('summary-text') or '')
        require(date and label and body,'Incomplete BILLSUM version')
        dt.date.fromisoformat(date)
        out.append([date,label,match[1],body])
    require(out,'No BILLSUM versions')
    return out
def merge_summaries(path,congress,kind,records,withheld):
    seen=set()
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():continue
            name=pathlib.PurePosixPath(info.filename).name
            match=re.fullmatch(rf'BILLSUM-{congress}{kind}(\d+)\.xml',name,re.I)
            require(match is not None,'Unexpected BILLSUM archive file '+name)
            num=int(match[1]);require(num>0 and num not in seen,'Duplicate BILLSUM number');seen.add(num)
            require(info.file_size<100_000_000,'Oversized summary XML')
            try: summaries=parse_summary(z.read(info),congress,kind,num)
            except (ValueError,ET.ParseError) as e:
                withheld.append({'id':f'{congress}-{kind}-{num}','reason':'BILLSUM '+str(e)});continue
            if num not in records:
                withheld.append({'id':f'{congress}-{kind}-{num}','reason':'Summary has no confirmed matching bill status'});continue
            # Prefer the separate official versioned summary record; preserve
            # other official versions, never conflate conflicting text.
            versions={(v[0],v[1],v[2]):v for v in records[num]['summaries']}
            versions.update({(v[0],v[1],v[2]):v for v in summaries})
            records[num]['summaries']=sorted(versions.values(),reverse=True)
    print(f'GPO CRS {congress} {kind}: {len(seen)} summary files',flush=True)
def fetch(url,path):
    subprocess.run(['curl','-fsSL','--retry','2','--max-time','180',url,'-o',str(path)],check=True)
def main():
    today=dt.datetime.now(ZoneInfo('America/New_York')).date()
    congress=((today.year-(1 if (today.month,today.day)<(1,3) and today.year%2 else 0))-1789)//2+1
    root=DOC/'legislation';root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DOC.parent) as tmp:
        stage=pathlib.Path(tmp)/str(congress);stage.mkdir()
        index=[]; counts={}; withheld=[]; previous=root/str(congress)/'index.json'
        old=json.loads(previous.read_text()) if previous.exists() else {}
        for kind in TYPES:
            url=f'{BASE}/{congress}/{kind}/BILLSTATUS-{congress}-{kind}.zip'
            z=pathlib.Path(tmp)/f'{kind}.zip'
            fetch(url,z); records=read_zip(z,congress,kind,withheld)
            oldids={r['number'] for r in old.get('records',[]) if r['type']==kind}
            require(oldids<=records.keys(),f'{kind}: archive lost previously confirmed bills')
            require(records or not oldids,f'{kind}: empty archive')
            counts[kind]=len(records)
            sumurl=f'https://www.govinfo.gov/bulkdata/BILLSUM/{congress}/{kind}/BILLSUM-{congress}-{kind}.zip'
            summaryzip=pathlib.Path(tmp)/f'{kind}-summary.zip'
            fetch(sumurl,summaryzip)
            merge_summaries(summaryzip,congress,kind,records,withheld)
            for number,r in sorted(records.items()):
                require(r['date']<=str(today),'Future legislative action')
                bucket=f'{kind}-{number//100:04d}.json'
                index.append({k:r[k] for k in ('id','type','number','title','date','latest','laws') }|{'file':bucket,'summary':bool(r['summaries'])})
            for bucket in sorted({n//100 for n in records}):
                dump(stage/f'{kind}-{bucket:04d}.json',[r for n,r in sorted(records.items()) if n//100==bucket])
            print(f'GPO/LOC {congress} {kind}: {len(records)} records',flush=True)
        require(index,'No legislative records')
        require(any(r['summary'] for r in index),'No official CRS summaries parsed')
        require({r['id'] for r in old.get('records',[]) if r.get('summary')}<={r['id'] for r in index if r.get('summary')},'Previously verified summaries disappeared')
        index.sort(key=lambda x:(x['date'],x['id']),reverse=True)
        dump(stage/'index.json',{'schema':1,'congress':congress,'records':index,'counts':counts,'withheld':withheld})
        digest=hashlib.sha256()
        for f in sorted(stage.iterdir()):digest.update(f.name.encode());digest.update(f.read_bytes())
        target=root/str(congress)
        backup=pathlib.Path(tmp)/'previous'
        if target.exists():target.rename(backup)
        try:stage.rename(target)
        except BaseException:
            if backup.exists():backup.rename(target)
            raise
        metadata=DOC/'legislation.json'
        oldmeta=json.loads(metadata.read_text()) if metadata.exists() else {'terms':{}}
        terms=oldmeta.get('terms',{})
        terms[str(congress)]={'count':len(index),'counts':counts,'revision':digest.hexdigest(),'verified':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'summaries':sum(r['summary'] for r in index),'laws':sum(bool(r['laws']) for r in index),'withheld':len(withheld)}
        dest=metadata.with_suffix('.tmp')
        dump(dest,{'schema':1,'current':congress,'terms':terms});dest.replace(metadata)
        print('Legislative catalog published:',len(index),'records;',len(withheld),'withheld:',withheld[:100],flush=True)
if __name__=='__main__':main()
