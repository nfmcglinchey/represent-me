"""Conservative disclosed-range arithmetic; no imputation or midpoint as fact."""
def valid(r):
    return isinstance(r,list) and len(r)==2 and type(r[0]) is int and r[0]>=0 and (r[1] is None or type(r[1]) is int and r[1]>=r[0])
def total(rows,explicit_none=False):
    if not rows:return [0,0] if explicit_none else None
    if any(not valid(r.get('range')) for r in rows):return None
    return [sum(r['range'][0] for r in rows),None if any(r['range'][1] is None for r in rows) else sum(r['range'][1] for r in rows)]
def bounds(a,l):
    if not valid(a) or not valid(l):return None
    low=None if l[1] is None else a[0]-l[1]
    high=None if a[1] is None else a[1]-l[0]
    return [low,high] if low is not None or high is not None else None
def midpoint(r):
    return (r[0]+r[1])/2 if r and None not in r else None

def inflation(r,year_index,base_index=321943):
    """Integer CPI index ratios, rounding outward, including negative wealth."""
    if not isinstance(r,list) or len(r)!=2 or any(type(v) is not int for v in r) or r[0]>r[1] or type(year_index) is not int or year_index<=0:return None
    return [r[0]*base_index//year_index,-((-r[1]*base_index)//year_index)]
