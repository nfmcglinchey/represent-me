"""Human-reviewed transcription of a single official annual filing.
Retain the original filed ranges, explicit spouse/joint ownership, omit dependent names.
Not a general PDF parser. Source: Clerk filing 10074914, reviewed 2026-12-29.
"""
import json,pathlib
P=pathlib.Path(__file__).resolve().parent.parent
source='https://disclosures-clerk.house.gov/public_disc/financial-pdfs/2025/10074914.pdf'
ranges={'a':[1001,15000],'b':[15001,50000],'c':[50001,100000],'d':[100001,250000],'e':[1,1000]}
# page | display asset | ownership (blank designation remains unspecified) | type | range
raw="""1|Chase checking/savings|SP|Bank account|a
1|Fifth Third Bank||Bank account|a
1|Forcht Bank||Bank account|a
1|GS Savings Account|SP|Bank account|d
1|KeyCorp (KEY)||Stock|a
1|KY Employees Retirement System||Pension|b
1|Live Oak CD|SP|Bank account|b
1|NW Mutual 65 Life||Life insurance|a
1|NW Mutual 65 Life Supplemental||Life insurance|a
2|NW Mutual 90 Whole Life||Life insurance|a
2|Pfizer (PFE)||Stock|a
2|Vanguard Money Market (VUSXX)|SP|Bank account|d
2|Baird Money Market and Savings||Bank account|b
2|Family trust (name withheld)||Trust account|c
2|First Trust Cap Strength||ETF|b
2|Family trust (name withheld)||Trust account|c
2|SPDR S&P 500 ETF||ETF|c
2|Vanguard Russell 1000 Growth Index ETF||ETF|c
2|Growth Fund of America 529A (family education account)||Mutual fund|d
2|IRA cash (HSBC Bank USA)||Bank account|e
2|iShares Russell 1000 Growth ETF (IWF)||ETF|c
2|iShares Russell 1000 Value ETF (IWD)||ETF|c
2|iShares Russell 2000 ETF (IWM)||ETF|b
3|iShares Russell Mid-Cap ETF (IWR)||ETF|b
3|SPDR S&P 500 (SPY)||ETF|c
3|John Hancock Disciplined Value International (JDIBX)|SP|Mutual fund|a
3|John Hancock Blue Chip Growth (JBGAX)|SP|Mutual fund|b
3|John Hancock Multimanager 2050 (JLKAX)|SP|Mutual fund|b
3|New Perspective Fund 529A (family education account)||Mutual fund|c
3|Growth Fund of America 529A (family education account)||Mutual fund|b
3|American Funds College 529 (family education account)||529|a
3|iShares Core S&P Mid-Cap ETF (IJH)||ETF|b
3|iShares Core S&P Small-Cap ETF (IJR)||ETF|a
3|iShares MSCI Eurozone ETF||ETF|a
3|iShares MSCI Frontier||ETF|a
3|iShares National Muni ETF||ETF|a
4|NW Mutual Money Market||Bank account|a
4|SPDR S&P 500 (SPY)||Mutual fund (as filed)|b
4|SPDR Nuveen Bloomberg ST MBF||ETF|b
4|SPDR Nuveen BRC Municipal||ETF|a
4|SPDR S&P 500 Value ETF||ETF|b
4|Vanguard FTSE Developed Markets (VEA)||ETF|a
4|American Funds College 2039 Fund 529A (family education account)||529|a
4|Blackstone Mortgage Trust (BXMT)|SP|Mutual fund (as filed)|a
4|Invesco QQQ Trust (QQQ)|SP|ETF|a
4|SPDR Dow Jones Industrial Average ETF (DIA)|SP|ETF|a
4|SPDR S&P 500 (SPY)|SP|ETF|b
4|TIAA Brokerage Sweep Account|SP|Bank account|e
4|Vanguard Total Bond Market ETF (BND)|SP|ETF|a
5|ARK Innovative (ARKK)||ETF|b
5|Energy Select Sector SPDR (XLE)||ETF|a
5|First Trust DJ Internet Index (FDN)||ETF|a
5|First Trust Nasdaq Bank (FTXO)||ETF|a
5|First Trust Small Cap Growth AlphaDex (FYC)||ETF|a
5|Invesco Senior Loan (BKLN)||ETF|a
5|iShares Core S&P 500 (IVV)||ETF|a
5|iShares Micro Cap (IWC)||ETF|a
5|SPDR S&P Metals & Mining (XME)||ETF|a
5|SPDR S&P Regional Banking (KRE)||ETF|a"""
assets=[]
for line in raw.splitlines():
 page,name,owner,kind,r=line.split('|')
 assets.append(dict(name=name,owner=owner or 'Not designated',kind=kind,range=ranges[r],page=int(page)))
income_codes=['i', 'i', 'i', 'k', 'd', 'n', 'd', 'n', 'n', 'n', 'd', 'l', 'i', 'j', 'd', 'j', 'j', 'j', 't', 't', 't', 't', 't', 't', 't', 't', 't', 't', 't', 't', 't', 'd', 'i', 'i', 'd', 'd', 'i', 'd', 'd', 'd', 'd', 'd', 't', 't', 't', 't', 't', 't', 't', 'i', 'i', 'i', 'i', 'i', 'i', 'i', 'i', 'i', 'i']
assert len(income_codes)==len(assets)
for asset,code in zip(assets,income_codes):
    asset['investmentIncome']={'n':'None disclosed','t':'Tax-deferred'}.get(code) or {'i':[1,200],'d':[201,1000],'j':[1001,2500],'k':[2501,5000],'l':[5001,15000]}.get(code)
data={'schema':1,'reviewed':'2026-12-29','source':source,'records':{'KY|Barr, Andy':[{'id':'10074914','year':2025,'filed':'2026-08-10','source':source,'reviewed':'2026-12-29','assetsComplete':True,'liabilitiesComplete':True,'assets':assets,'liabilities':[{'name':'Mortgage on personal residence','kind':'Mortgage','owner':'JT','range':[500001,1000000],'page':6}],'outsideIncome':{'status':'None disclosed in Schedule C (earned income); investment income is separate','page':6},'transactions':[{'name':'American Funds College 529 (family education account)','owner':'Not designated','kind':'Purchase','date':'2025-12-08','range':[1001,15000],'page':5}]}]}}
(P/'tools/personal-staging/personal-reviewed.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
print(len(assets),sum(a['range'][0] for a in assets),sum(a['range'][1] for a in assets))
