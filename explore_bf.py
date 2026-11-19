"""Probe: long-butterfly fair debit and center selection."""
import sys;sys.path.insert(0,'.')
from src.spxlib import *
import pandas as pd,numpy as np

def strike(x,step=5): return np.floor(x/step+0.5)*step

rows=[]
for s in load_sessions():
    b=s.bars
    for c in ['13:00','14:00','15:00','15:30']:
        x=s.until(c)
        if x.empty: continue
        P=float(x.close.iloc[-1]); H=x.high.max(); L=x.low.min()
        tp=(x.high+x.low+x.close)/3; V=tp.mean(); POC=poc(x)
        ib=x[x.end<=630]; ibmid=(ib.high.max()+ib.low.min())/2
        daymid=(H+L)/2
        pr=prev_daily_row(s.date); pc=pr['close']
        cands={'P5':strike(P),'P10':strike(P,10),'P25':strike(P,25),
               'VWAP5':strike(V),'POC5':strike(POC),'IBmid5':strike(ibmid),
               'daymid5':strike(daymid),'prevclose5':strike(pc),
               'below5':strike(P)-5,'above5':strike(P)+5}
        for name,K in cands.items():
            for W in [5,10,15,20,30]:
                pay=max(0,W-abs(s.close-K))
                rows.append(dict(date=s.date,cutoff=c,cand=name,K=K,W=W,pay=pay,
                                 close=s.close,dist=abs(s.close-K)))
df=pd.DataFrame(rows)
print(df.shape)
for c in ['13:00','14:00','15:00']:
    print('\n===',c,'===')
    out=[]
    for name,g in df[df.cutoff==c].groupby('cand'):
        for W in [5,10,20,30]:
            z=g[g.W==W]
            out.append(dict(cand=name,W=W,fair=z.pay.mean(),p_any=(z.pay>0).mean(),
                            p20=(z.pay>0.2*W).mean(),p10=(z.pay>0.1*W).mean(),
                            p30=(z.pay>0.3*W).mean()))
    o=pd.DataFrame(out)
    print(o[o.W.isin([10,20])].pivot(index='cand',columns='W',values='fair').round(2).to_string())
    print('\nbest fair W=20:',o[o.W==20].sort_values('fair',ascending=False).head(4).to_string(index=False))
# specific: W=20 center P5 at 13/14/15, fair debit and profit probabilities
print('\n=== W=20 P5 detail ===')
for c in ['13:00','14:00','15:00','15:30']:
    z=df[(df.cutoff==c)&(df.cand=='P5')&(df.W==20)]
    print(c,'n',len(z),'fair',z.pay.mean().round(2),'P(pay>0)',(z.pay>0).mean().round(3),
          'P(pay>2)',(z.pay>2).mean().round(3),'P(pay>4)',(z.pay>4).mean().round(3),
          'P(pay>6)',(z.pay>6).mean().round(3),'median pay',z.pay.median().round(2))
