"""Run existing official-source importers transactionally and persist an honest run report.
No run may advance a data verification date after a failed or incomplete check.
"""
import datetime as dt, hashlib, json, os, pathlib, subprocess, sys, tempfile, time
from zoneinfo import ZoneInfo

ROOT=pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
DOC=pathlib.Path('docs')
HEALTH=DOC/'health.json'
def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def next_slot():
    t=dt.datetime.now(ZoneInfo('America/New_York'))
    for d in (t.date(),t.date()+dt.timedelta(days=1)):
        for hour in (8,20):
            slot=dt.datetime.combine(d,dt.time(hour),t.tzinfo)
            if slot>t: return slot.isoformat()
def execute(args,timeout=600):
    return subprocess.run(args,check=True,timeout=timeout)
def run_tests():
    for cmd in [['node','web-tests/verify.cjs'],['node','web-tests/transfer.cjs'],[sys.executable,'tools/test-refresh.py'],[sys.executable,'tools/test-legislation.py'],[sys.executable,'tools/test-policy.py'],[sys.executable,'tools/test-personal.py'],[sys.executable,'tools/test-personal-audit.py'],[sys.executable,'tools/test-house-phase2.py'],['node','web-tests/personal.cjs']]:
        execute(cmd)
def source_step(script, filename, validate):
    target=DOC/filename if '/' not in filename else DOC.parent/filename
    old=target.read_bytes()
    for attempt in range(1,4):
        try:
            backfill=script=='extract-personal.py' and os.environ.get('RM_PERSONAL_BACKFILL')=='true'
            execute([sys.executable,'tools/'+script]+(['--backfill'] if backfill else []),timeout=1000 if backfill else 600)
            validate()
            return {'status':'verified','attempts':attempt,'completed':now()}
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,ValueError,OSError) as e:
            target.write_bytes(old)
            print(f'{script}: attempt {attempt} failed ({type(e).__name__})',flush=True)
            if attempt<3: time.sleep(15*attempt)
    return {'status':'failed; retained last valid data','attempts':3,'completed':now()}
def read_json(file): return json.loads(file.read_text())
def atomic_json(file,value):
    temp=file.with_suffix('.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')
    temp.replace(file)
def main():
    if not os.environ.get('GITHUB_RUN_ID'): raise SystemExit('Maintenance must run in GitHub Actions')
    previous=read_json(HEALTH) if HEALTH.exists() else {}
    started=now()
    run_tests()
    official=source_step('refresh-official.py','edition.json',run_tests)
    with tempfile.TemporaryDirectory() as tmp:
        result=pathlib.Path(tmp)/'finance.json'
        os.environ['RM_FINANCE_RESULT']=str(result)
        finance=source_step('refresh-finance.py','fec.js',run_tests)
        details=read_json(result) if finance['status']=='verified' and result.exists() else None
        if details:
            finance.update(details)
            if details['withheld']: finance['status']='partial; unconfirmed records withheld or retained with prior date'
        elif finance['status']=='verified':
            finance['status']='partial; missing detailed verification report'
    personal_step=source_step('refresh-personal.py','personal.json',lambda:None)
    personal=read_json(DOC/'personal.json')
    extraction=source_step('extract-personal.py','tools/personal-staging/personal-reviewed.json',lambda:None)
    reviewed=read_json(DOC.parent/'tools/personal-staging/personal-reviewed.json')
    from personal_health import coverage as personal_coverage
    coverage=personal_coverage(personal,reviewed)
    coverage['status']='partial; exceptions or pending records remain' if coverage['parseFailures'] or coverage['pendingDocuments'] or coverage['amendmentsAwaitingReconciliation'] else extraction['status']
    if extraction['status']!='verified':coverage['status']=extraction['status']
    personal['house']['documentCoverage']=coverage
    senate=read_json(DOC.parent/'tools/personal-staging/senate-personal.json')
    from personal_health import senate_coverage
    indexed, senate_details=senate_coverage(senate,reviewed['identities'],personal['senate']['total'])
    from personal_audit import refresh as audit_refresh
    audit=audit_refresh()
    coverage.update(audit['coverage']['house'])
    coverage['inventory']={k:v for k,v in audit['houseInventory'].items() if k!='profiles'}
    senate_details.update(audit['coverage']['senate'])
    personal['senate'].update(status=senate['status'],covered=indexed,documentCoverage=senate_details)
    if personal_step['status']!='verified': personal['house']['status']='failed; retained last valid filing index'
    legislation=source_step('refresh-legislation.py','legislation.json',lambda:None)
    if legislation['status']=='verified':
        meta=read_json(DOC/'legislation.json');legislation.update(meta['terms'][str(meta['current'])])
        if legislation.get('withheld'): legislation['status']='partial; incomplete bill records withheld'
    policy=source_step('refresh-policy.py','policy.json',lambda:None)
    if policy['status']=='verified':policy['count']=read_json(DOC/'policy.json')['verifiedCount']
    run_tests()
    edition=read_json(DOC/'edition.json')
    official['coverage']=edition.get('officialCoverage',{})
    prior_success=previous.get('lastSuccessfulUpdate')
    # Only the explicitly supported imports can be called verified. The broader
    # editorial ballot and legislative pipeline is not yet automated.
    success=official['status']=='verified' and finance['status']=='verified' and legislation['status']=='verified' and policy['status']=='verified'
    run={'attempted':started,'completed':now(),'runId':os.environ['GITHUB_RUN_ID'],
         'runAttempt':os.environ.get('GITHUB_RUN_ATTEMPT','1'),'congress':official,'finance':finance,
         'legislation':legislation,'policy':policy,'personal':{'house':personal['house'],'senate':personal['senate']},'tests':'passed','result':'verified existing feeds; personal disclosures incomplete' if success else 'partial or failed'}
    history=([run]+previous.get('history',[]))[:30]
    # Use content hashes for every published feed, not the static editorial date.
    digest=hashlib.sha256()
    files=[DOC/n for n in ('edition.json','fec.js','legislation.json','policy.json','personal.json','personal-audit.json')]+sorted((DOC/'legislation').rglob('*.json'))
    for file in files:
        digest.update(str(file).encode())
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    revision=digest.hexdigest()[:16]
    health={'schema':1,'lastAttemptedUpdate':started,'lastSuccessfulUpdate':run['completed'] if success else prior_success,
        'lastSuccessfulDeployment':os.environ.get('LAST_DEPLOYMENT') or previous.get('lastSuccessfulDeployment'),
        'nextScheduledUpdate':next_slot(),'appVersion':'Liberty 2.0 / maintenance 3','dataRevision':revision,'congressionalRevision':edition['revision'],
        'financialRevision':hashlib.sha256((DOC/'fec.js').read_bytes()).hexdigest()[:16],
        'sources':{'House Clerk':official['status'],'Senate':official['status'],'FEC':finance['status'],
                   'Congress.gov (LOC bulk via GovInfo)':legislation['status'],'GovInfo (bill status)':legislation['status'],'Federal Register metadata':policy['status'],'House personal disclosures':personal['house']['status'],'Senate personal disclosures':personal['senate']['status']},
        'history':history,'unresolved':['Direct Congress.gov API is not configured; LOC data is retrieved through GovInfo. Regulatory metadata is not proof of policy implementation; law-level implementation and GAO oversight automation remain incomplete.',
             'Personal disclosures are incomplete: the House filing index does not verify holdings; Senate automated access is not verified. Partial text PDF extraction is bounded; scanned records and ambiguous amendment groups are withheld.',
             'Reviewed ballot scores and official roll-call comparison scores remain separate; historical roll-call backfill is bounded and incomplete.'],
        'supportedFeedSuccess':success}
    if not success: health['unresolved'].append('One or more supported feeds were incomplete; see run details and retained dates.')
    atomic_json(HEALTH,health)
    print(json.dumps(run,ensure_ascii=False))
    # Publish the failure report alongside the last valid data; deployment
    # workflow will report partial success separately from transport success.
if __name__=='__main__': main()
