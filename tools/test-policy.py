import importlib.util,pathlib
spec=importlib.util.spec_from_file_location('policy',pathlib.Path(__file__).with_name('refresh-policy.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r=dict(document_number='2026-12345',publication_date='2026-12-24',title='Example',type='Rule',pdf_url='https://www.govinfo.gov/content/pkg/FR-2026-12-24/pdf/2026-12345.pdf',agencies=[{'name':'Example agency'}])
assert m.record(r,'2026-12-21','2026-12-28')['id']=='2026-12345'
for changes in [{'pdf_url':'https://example.com/fake.pdf'},{'publication_date':'2026-12-30'},{'document_number':'2026-54321'}]:
    try:m.record(r|changes,'2026-12-21','2026-12-28')
    except ValueError:pass
    else:raise AssertionError('Mismatched policy metadata accepted')
print('Federal Register date and official publication identity checks passed')
