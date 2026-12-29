"""Minimize free-text publication; preserve reported amounts and provenance."""
import re
PRIVATE=re.compile(r'\b(?:disabled (?:son|daughter)|minor child|home address|social security|personal phone)\b',re.I)
CONTACT=re.compile(r'\b(?:[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:\+1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}|\d{3}-\d{2}-\d{4})\b')
STREET=re.compile(r'\b\d{1,6}\s+(?:[\w.-]+\s+){1,6}(?:street|avenue|road|drive|lane|court|boulevard|place|way|terrace|circle|st\.|ave\.|rd\.|dr\.)\b',re.I)
def minimize(row,category):
    if row.get('owner')=='DC':
        row['name']={'assets':'Dependent holding','liabilities':'Dependent liability','transactions':'Dependent transaction'}.get(category,'Dependent disclosure')
        row['kind']='Dependent disclosure' if category not in ('transactions',) else row.get('kind','Transaction')
    for key in ('name','kind','investmentIncome','rangeNote'):
        value=row.get(key)
        if not isinstance(value,str):continue
        if PRIVATE.search(value):row[key]='Private detail withheld'
        else:row[key]=STREET.sub('[address withheld]',CONTACT.sub('[contact withheld]',value))
    return row
def minimize_store(store):
    for records in store['records'].values():
        for r in records:
            for category in ('assets','income','liabilities','transactions','positions'):
                for row in r.get(category,[]):minimize(row,category)
    return store
