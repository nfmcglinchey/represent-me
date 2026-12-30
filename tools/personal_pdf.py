"""Column/block adapter for digitally generated House disclosures.
Every ambiguous block withholds its schedule aggregate; no OCR numeric publication.
"""
import re

FIELDS={'A':['Asset','Owner','Value of Asset','Income Type(s)','Income'],
        'B':['Asset','Owner','Date','Tx.','Amount'],
        'C':['Source','Type','Amount'],
        'D':['Owner','Creditor','Date Incurred','Type','Amount of'],
        'P':['Owner','Asset','Transaction','Date','Notification','Amount']}
OWNER={'SP','JT','DC','SELF','Not designated'}
KINDS={'ST':'Stock','MF':'Mutual fund','ETF':'ETF','BA':'Bank account','RP':'Real estate','OL':'Business interest','PE':'Retirement','DB':'Pension','RS':'Restricted stock','WU':'Life insurance','TR':'Trust','BD':'Bond'}
META=re.compile(r'^\s*(?:[DLS]\s+[A-Z\s]*:|F\s+S\s*:|\*|https?://|I CERTIFY|Digitally Signed)')
def columns(line,fields):
    offsets=[]; start=0
    for k in fields:
        j=line.find(k,start)
        if j<0:return None
        offsets.append(j);start=j+len(k)
    return offsets

def blocks(text,ptr=False):
    mode='P' if ptr else None; header=None; rows={k:[] for k in FIELDS}; seen=set()
    for page,p in enumerate(text.split('\f'),1):
        block=[]; header=None
        def flush():
            if block and mode in rows:rows[mode].append((page,header,block[:]))
            block.clear()
        for line in p.splitlines():
            mark=re.match(r'^S\s+([A-I]):',line)
            if mark:
                flush();mode=mark[1];header=None;seen.add(mode);continue
            if re.match(r'^S\s+A\s+B',line):flush();mode=None;continue
            if mode not in rows:continue
            if line.strip()=='None disclosed.':
                flush();rows[mode].append((page,None,['None disclosed.']));continue
            h=columns(line,FIELDS[mode])
            if h is not None:flush();header=h;seen.add(mode);continue
            if not line.strip():flush();continue
            if not header:continue
            # Header continuation, footnotes and descriptive narrative are not rows.
            if re.fullmatch(r'\s*(?:\$1,000\?|Liability|Type\s+\$200\?|Type\s+Gains >|\$200\?|Gains >|Type\s+Date\s+Gains >|Type\s+Date|Type)\s*',line):continue
            if META.match(line):
                flush();header=None if line.lstrip().startswith(('*','http')) else header
                continue
            block.append(line)
        flush()
    return rows,seen

def parse(text,ptr,amount,date,clean):
    raw,seen=blocks(text,ptr)
    result={};status={}
    for mode,items in raw.items():
        output=[];unknown=0;none=0
        assembled=[]
        for page,h,lines in items:
            if h is None:
                assembled.append((page,page,[],lines));continue
            cuts=[max(0,x-2) for x in h[1:]]
            cells=[' '.join(s for s in (line[a:b].strip() for line in lines) if s) for a,b in zip([0]+cuts,cuts+[None])]
            if mode=='A' and assembled and cells[0] and not any(cells[1:4]) and re.search(r'\[[A-Z0-9]{2,4}\]',cells[0]):
                prev,end,previous,oldlines=assembled[-1]
                if previous and page==end+1 and not re.search(r'\[[A-Z0-9]{2,4}\]',previous[0]) and previous[2]:
                    previous[0]+=' '+cells[0]
                    if cells[4]:previous[4]+=' '+cells[4]
                    assembled[-1]=(prev,page,previous,oldlines)
                    continue
            assembled.append((page,page,cells,lines))
        for page,end_page,cells,lines in assembled:
            if not cells:
                none+=1;continue
            # The PDF's columns drift by a couple of characters. Boundaries start
            # two spaces before the heading; wrapped content joins inside its column.
            first=lines[0]
            try:
                if mode=='A':
                    name,owner,val,typ,inc=cells
                    # Ignore the separate transaction flag to the right of income.
                    inc=re.sub(r'\s+[Xx]$','',inc)
                    code=re.search(r'\[([A-Z0-9]{2,4})\]',name)
                    if not code:raise ValueError()
                    owner=owner or 'Not designated'
                    if owner not in OWNER:raise ValueError()
                    # Some fonts place the next column's first letters just
                    # inside the value boundary. Accept only a recognized
                    # reconstructed income label, not arbitrary trailing text.
                    if amount(val) is None:
                        split=re.fullmatch(r'(.*?)\s+([A-Za-z, -]+)',val)
                        if split and (split[2]+typ).split('$')[0].lower().replace(' ','').rstrip(',') in {'dividends','interest','rent','distribution','tax-deferred','none','capitalgains','royalties','llcincome','dividends,interest'}:
                            val,typ=split[1],split[2]+typ
                    value=amount(val)
                    kind=KINDS.get(code[1],code[1])
                    if value is None:unknown+=1
                    output.append(dict(name='Dependent holding ('+kind+')' if owner=='DC' else clean(name),owner=owner,kind=kind,range=value,investmentIncome=amount(inc) if amount(inc) is not None else ('Not quantified' if inc else typ or 'Not quantified'),page=page,**({'pageEnd':end_page} if end_page!=page else {}),**({'rangeNote':val} if value is None and val in ('None','Exempt','Undetermined','Unascertainable') else {})))
                elif mode=='D':
                    owner,name,incurred,kind,val=cells;owner=owner or 'Not designated'
                    if owner not in OWNER or not name or not incurred or not kind:raise ValueError()
                    value=amount(val)
                    if value is None:unknown+=1
                    output.append(dict(name='Dependent liability' if owner=='DC' else clean(name),owner=owner,kind=clean(kind),incurred=clean(incurred),range=value,page=page))
                elif mode=='C':
                    name,kind,val=cells
                    if not name or not kind or not (amount(val) or val=='N/A'):raise ValueError()
                    output.append(dict(name=clean(name),kind=clean(kind),owner='SP' if 'spouse' in kind.lower() else 'Not designated',range=amount(val),page=page))
                elif mode=='B':
                    name,owner,when,typ,val=cells;owner=owner or 'Not designated'
                    val=re.sub(r'\s+[Xx]$','',val)
                    if owner not in OWNER or not name or typ[:1] not in {'P','S','E'} or not amount(val):raise ValueError()
                    output.append(dict(name='Dependent transaction' if owner=='DC' else clean(name),owner=owner,kind={'P':'Purchase','S':'Sale','E':'Exchange'}[typ[0]],date=date(when),range=amount(val),page=page))
                elif mode=='P':
                    # ID, owner, and asset precede type/date/notice/value. Preserve
                    # the entire asset label rather than the first line alone.
                    h=next((hdr for pg,hdr,ls in items if pg==page and ls==lines),None)
                    if h is None:raise ValueError()
                    match=re.search(r'\s+([PSE](?:\s*\((?:partial|full)\))?)\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})\s+(\$.*)$',first)
                    if not match or abs(match.start(1)-h[2])>16:raise ValueError()
                    typ,when,notice,val=match.groups()
                    prefix=first[:match.start()]; owner=prefix[max(0,h[0]-2):h[1]-2].strip() or 'Not designated'
                    if owner not in OWNER:raise ValueError()
                    name=' '.join([prefix[h[1]-2:].strip()]+[x[h[1]-2:h[2]-2].strip() for x in lines[1:] if not META.match(x)])
                    val=' '.join([val]+[x[max(0,h[5]-2):].strip() for x in lines[1:] if x[max(0,h[5]-2):].strip()])
                    value=amount(val)
                    if not name or not value:raise ValueError()
                    output.append(dict(name='Dependent transaction' if owner=='DC' else clean(name),owner=owner,kind={'P':'Purchase','S':'Sale','E':'Exchange'}[typ[0]],date=date(when),notified=date(notice),range=value,page=page,correction='Amendment relationship not verified'))
                if output:output[-1]['schedule']=mode;output[-1]['rowLocator']=f'{mode}:p{page}:block{len(output)}'
            except (ValueError,IndexError):unknown+=1
        # Identical rows can be legitimate (e.g. same debt amount). Do not silently
        # deduplicate or aggregate when the reported identity is ambiguous.
        signatures=[(r['name'],r['owner'],str(r['range']),r.get('incurred'),r.get('date'),r.get('kind')) for r in output]
        duplicates=len(signatures)-len(set(signatures))
        # A parent account and its child investments must not both be counted.
        if mode=='A':
            names={r['name'].split(' [')[0].strip() for r in output if '⇒' not in r['name']}
            duplicates+=sum(r['name'].split('⇒')[0].strip() in names for r in output if '⇒' in r['name'])
        complete=mode in seen and unknown==0 and duplicates==0 and ((bool(output) and not none) or (none==1 and not output))
        status[mode]={'complete':complete,'explicitNone':none==1 and not output,'rows':len(output),'unresolved':unknown,'duplicateRisks':duplicates}
        result[mode]=output
    return result,status
