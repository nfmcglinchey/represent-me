"""From project root run python3 tools/refresh-finance.py. Review exceptions before deployment.
The reviewed identity map only proposes matches. Never infer campaign identity from a district.
New members need a reviewed candidate and committee mapping before any amount appears.
"""
import os, csv, json, sys, tempfile, subprocess, zipfile, datetime as dt, collections
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo
today=dt.datetime.now(ZoneInfo('America/New_York')).date().isoformat()
root='https://www.fec.gov/files/bulk-downloads/2026/'
tmp=tempfile.TemporaryDirectory()
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp.name)
if len(sys.argv)==1:
 for name in ['cn26.zip','cm26.zip','ccl26.zip','committee_summary_2026.csv']:
  f=base/name
  subprocess.run(['curl','-fsSL','--retry','2','--max-time','100',root+name,'-o',str(f)],check=True)
  if name.endswith('.zip'):
   with zipfile.ZipFile(f) as z:z.extract(name[:-6]+'.txt',base)
def data(name):
 return list(csv.reader((base/(name+'.txt')).open(encoding='latin1'),delimiter='|'))
def unique(rows,j):
 counts=collections.Counter(x[j] for x in rows)
 return {r[j]:r for r in rows if counts[r[j]]==1}
cn=unique(data('cn'),0);cm=unique(data('cm'),0)
links={(x[0],x[3],x[4]) for x in data('ccl') if x[5]=='P' and x[2]=='2026'}
with (base/'committee_summary_2026.csv').open(encoding='latin1') as f:
 reader=csv.reader(f);header=next(reader);reports=collections.defaultdict(list)
 for line in reader:reports[line[1]].append(line)
if header[1]!='CMTE_ID' or len(reports)<1000 or len(links)<1000:raise ValueError('Incomplete FEC files')
def need(ok,why):
 if not ok:raise ValueError(why)
def convert(row):
 i,k=row['id'],row['committee']
 c=cn[i]
 need(c[1]==row['fecName'] and c[4]==row['seat'][:2] and c[5]==i[0],'Candidate identity requires review')
 need(k and c[9]==k and (i,k,i[0]) in links and cm[k][8:10]==['P',i[0]] and cm[k][14]==i,'No confirmed principal committee link')
 rows=reports[k]
 need(len({tuple(x[:12]+x[13:]) for x in rows})==1,'Missing or conflicting reports')
 chosen=[a for a in rows if a[12]==i]
 need(len(chosen)==1 or (len(rows)==1 and not rows[0][12]) or (k,i,rows[0][12]) in reviewedAliases,'Review alternate filing identity')
 r=dict(zip(header,(chosen or rows)[0]))
 need(r['FEC_ELECTION_YR']=='2026' and r['CMTE_DSGN']=='P' and r['CMTE_TP']==i[0] and r['CMTE_NM']==cm[k][1],'Committee changed')
 # Some summary rows omit a candidate or use an earlier ID for the same committee.
 # Require the exact previously reviewed alternate ID, plus current master and linkage agreement.
 if r['CAND_ID'] not in ('',i):
  need((k,i,r['CAND_ID']) in reviewedAliases,'Review additional candidate ID')
 def cents(key):
  v=Decimal(r[key])*100
  need(v.is_finite() and v==int(v),'Missing or fractional cents')
  return int(v)
 def date(key):return dt.datetime.strptime(r[key],'%Y%m%d').date().isoformat()
 start,end=date('CVG_START_DT'),date('CVG_END_DT')
 need('2024-11-01'<=start<=end<=today and '2025-01-01'<=end<='2026-12-31','Invalid coverage')
 parts=list(map(cents,['INDV_ITEM_CONTB','INDV_UNITEM_CONTB','PTY_CMTE_CONTB','OTH_CMTE_CONTB','CAND_CNTB']))
 returns=list(map(cents,['INDV_REF','POL_PTY_CMTE_REF','OTH_CMTE_REF']))
 gross,individual,refunds,net=map(cents,['TTL_CONTB','INDV_CONTB','TTL_CONTB_REF','NET_CONTB'])
 need(sum(parts[:2])==individual and sum(parts)==gross and sum(returns)==refunds and gross-refunds==net,'FEC subtotals do not reconcile')
 return dict(**row,title=r['CMTE_NM'],start=start,end=end,checked=today,parts=parts,individual=individual,gross=gross,returns=returns,refunds=refunds,net=net)
reviewedAliases={('C00639591','S8NY00413','H8NY15148')}
records=[];missing=[]
for row in json.load(open('tools/finance-ids.json')):
 try:records.append(convert(row))
 except (ValueError,KeyError,ArithmeticError) as e:
  print(row['member'],e);missing.append(dict(member=row['member'],seat=row['seat'],reason=str(e)))
need(len(records)>480 and len({r['committee'] for r in records})==len(records),'Review missing or duplicate committees')
# A source outage or lost match cannot erase a previously verified report.
confirmed_count=len(records)
old=json.loads(Path('docs/fec.js').read_text().split('=',1)[1])
prior={(r['seat'],r['member'],r['id'],r['committee']):r for r in old}
key=lambda r:(r['seat'],r['member'],r['id'],r['committee'])
new={key(r):r for r in records}
for k,r in prior.items():
 if k not in new or new[k]['end']<r['end']:
  new[k]=r
 elif all(new[k].get(f)==r.get(f) for f in r if f!='checked'):
  new[k]=r
records=sorted(new.values(),key=lambda r:(r['seat'],r['member']))
need(len(records)>=len(old) and len({r['committee'] for r in records})==len(records),'Finance coverage regressed or conflicting committee')
print(len(records),'reports,',len(missing),'unmatched this refresh; previously verified data retained')
Path('docs/fec.js').write_text('const financeReports=[\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in records)+'\n]\n')

if os.environ.get('RM_FINANCE_RESULT'):
 Path(os.environ['RM_FINANCE_RESULT']).write_text(json.dumps({'withheld':missing,'confirmedCount':confirmed_count,'publishedCount':len(records)}))
