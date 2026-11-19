"""Probe: applied probability / tradeability of the 80%+ events."""
import sys; sys.path.insert(0,'.')
from src.spxlib import *
import pandas as pd, numpy as np
from scipy import stats

# 1. band close vs path probabilities
for res_name, with1m in [("5m", False), ("1m", True)]:
    print("\n===",res_name,"===")
    rows=[]
    for s in load_sessions(with_1m=with1m):
        b = s.bars1m if with1m else s.bars
        if with1m and (b is None or not (b.time=="16:00").any()): continue
        for c in ["13:00","14:00","15:00"]:
            cm=minute_of(c)
            x=b[b.end<=cm]; p=float(x.close.iloc[-1]); post=b[b.end>cm]
            if post.empty: continue
            for band in [10,20,30]:
                hi=p+band; lo=p-band
                close_in = lo<=s.close<=hi
                touched = (post.high.max()>hi) or (post.low.min()<lo)
                maxexc=max(post.high.max()-p, p-post.low.min())
                rows.append(dict(date=s.date,cutoff=c,band=band,close_in=close_in,touched=touched,
                                 recover=close_in and touched, maxexc=maxexc))
    df=pd.DataFrame(rows)
    tab=df.groupby(["cutoff","band"]).apply(lambda s:pd.Series({
        "n":len(s),"close_in":s.close_in.mean(),"never_touched":1-s.touched.mean(),
        "touched":s.touched.mean(),"touch_but_close_in":s.recover.mean(),
        "median_max_exc":s.maxexc.median()}),include_groups=False).reset_index()
    print(tab.round(3).to_string(index=False))

# 2. IB state: event vs trade
print("\n=== IB state event vs trade ===")
rows=[]
for s in load_sessions():
    ib=s.bars[s.bars.end<=630]; hi,lo=ib.high.max(),ib.low.min()
    x=s.until("13:00"); p=float(x.close.iloc[-1])
    st="above" if p>hi else ("below" if p<lo else "inside")
    rows.append(dict(date=s.date,state=st,P=p,C=s.close,move=s.close-p,
                     close_above=s.close>hi,close_below=s.close<lo,
                     dist_above=p-hi, dist_below=lo-p))
df=pd.DataFrame(rows)
for st in ["above","inside","below"]:
    z=df[df.state==st]
    print(st,"n",len(z),"P(close on IB side)", (z.close_above.mean() if st=="above" else z.close_below.mean() if st=="below" else np.nan),
          "mean move",z.move.mean().round(2),"P(move>0)",(z.move>0).mean().round(3),
          "median",z.move.median().round(2),"sd",z.move.std().round(2))
print("above dist mean",df[df.state=='above'].dist_above.mean().round(1),"below dist mean",df[df.state=='below'].dist_below.mean().round(1))

# 3. late fade economics (1m exact)
print("\n=== late fade economics (1m) ===")
rows=[]
for s in load_sessions(with_1m=True):
    b=s.bars1m
    if b is None or not (b.time=="16:00").any(): continue
    p=float(b[b.time=="15:50"].open.iloc[0])
    x=b[b.end<=950]; hi,lo=x.high.max(),x.low.min()
    pos=(p-lo)/(hi-lo) if hi>lo else .5
    post=b[(b.end>950)&(b.time!="16:00")]
    rows.append(dict(date=s.date,p=p,C=s.close,pos=pos,r10=s.close-p,
                     maxhigh=post.high.max(),minlow=post.low.min()))
l=pd.DataFrame(rows)
top=l[l.pos>=.8].copy()
print("top n",len(top))
for _,r in top.iterrows():
    print(r.date,"entry %.2f close %.2f pnl %.2f MFE %.2f MAE %.2f"%(r.p,r.C,-(r.C-r.p),r.p-r.minlow,r.maxhigh-r.p))
print("hold mean %.2f hit %.2f worst %.2f best %.2f"%( (-top.r10).mean(),(top.r10<0).mean(),(-top.r10).min(),(-top.r10).max()))
# stop/target grid: short
def sim(s,stop,target,use_close=False):
    entry=float(s.p); b=s.bars1m
    post=b[b.end>950]
    for _,bar in post.iterrows():
        if bar.high>=entry+stop: return -stop
        if not use_close and bar.low<=entry-target: return target
    return entry-float(s.close)  # short pnl
# need bars in rows; redo with sessions
sess={s.date:s for s in load_sessions(with_1m=True)}
grid=[]
for stop in [5,10,15,20]:
    for target in [3,5,10,None]:
        pnls=[]
        for _,r in top.iterrows():
            s=sess[r.date]; entry=float(r.p); b=s.bars1m; post=b[b.end>950]
            exit_pnl=None
            for _,bar in post.iterrows():
                if bar.high>=entry+stop: exit_pnl=-stop; break
                if target is not None and bar.low<=entry-target: exit_pnl=target; break
            if exit_pnl is None: exit_pnl=entry-float(s.close)
            pnls.append(exit_pnl)
        pnls=np.array(pnls)
        grid.append(dict(stop=stop,target=target if target else "close",mean=pnls.mean(),
                         hit=(pnls>0).mean(),worst=pnls.min(),best=pnls.max(),
                         pf=(pnls[pnls>0].sum()/abs(pnls[pnls<0].sum()) if (pnls<0).any() else np.inf)))
print(pd.DataFrame(grid).round(2).to_string(index=False))
