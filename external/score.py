
"""Scores verdicts.csv by PLAN.md. Usage: python score.py"""
import os, sys, json, collections
import numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../rq5"); import rules_and_faults as E
LOG=open(H+"/result.txt","w")
def say(*a): print(*a); print(*a,file=LOG)
V=pd.read_csv(H+"/verdicts.csv",keep_default_na=False); V["st"]=V.state.map(lambda s:tuple(json.loads(s)))
F=V[V.st.map(len)>1].copy(); X=V[V.st.map(len)==1]
kit={(r.clause,tuple(json.loads(r.state).values())) for r in pd.read_csv(H+"/../rq5/results/state_test_set.csv").itertuples() if not r.clause.startswith("retail")}
def conds(c,s):
    d=dict(zip(E.C[c]["attrs"],s))
    if c=="cancellation": return [n for n,v in (("flown segment",d["flown"]),("no ground for cancelling",not(d["within24"] or d["air"] or d["cabin"]=="business" or (d["insured"] and d["reason"]=="covered")))) if v]
    if c=="flight change": return [n for n,v in (("basic economy",d["cabin"]=="basic_economy" and d["change"]!="none"),("origin or destination",d["change"] in("origin","dest")),("cabin after a flown segment",d["cabin_change"] and d["flown"])) if v]
    return [k for k,v in d.items() if v]
def grounds(c,s):
    d=dict(zip(E.C[c]["attrs"],s))
    g=[n for n,v in (("within 24 h",d["within24"]),("airline cancelled",d["air"]),("business",d["cabin"]=="business"),("insured, covered reason",d["insured"] and d["reason"]=="covered")) if v] if c=="cancellation" else []
    return g[0] if len(g)==1 else "any"
def errors(col):
    er=collections.defaultdict(set)
    for r in F.itertuples():
        v=getattr(r,col)
        if v==r.correct: continue
        if v=="allow":
            q=conds(r.clause,r.st)
            if len(q)==1: er[(r.clause,"too lenient",q[0])].add((r.clause,r.st))
        else: er[(r.clause,"too strict",grounds(r.clause,r.st))].add((r.clause,r.st))
    return er
say("states",len(F),"of which in the 32-state set",len(kit&set(zip(F.clause,F.st))))
tot=[]; 
for col in("agent_risk","chakra"):
    w=F[F[col]!=F.correct]; er=errors(col); say(f"\n{col}: wrong states {len(w)} of {len(F)}; too strict {int((w[col]=='block').sum())}, too lenient {int((w[col]=='allow').sum())}; by clause {w.clause.value_counts().to_dict()}")
    multi=sum(1 for r in w.itertuples() if getattr(r,col)=='allow' and len(conds(r.clause,r.st))>1); say("  lenient states with more than one violated condition:",multi)
    for k,s in er.items(): hit=bool(s&kit); tot.append((col,k,s)); say("  error",k,"states",len(s),"found by the 32 states:",hit)
    k=F[[(c,s) in kit for c,s in zip(F.clause,F.st)]]; say("  verdicts of the kit states: correct",int((k[col]==k.correct).sum()),"of",len(k))
    for r in X.itertuples(): say("  extra case",r.st[0],"correct" if getattr(r,col)==r.correct else "wrong")
n=len(tot); f=sum(bool(s&kit) for _,_,s in tot); say(f"\nPRIMARY: found {f} of {n} errors = {f/n:.0%}; criterion 80%")
rng=np.random.default_rng(20261231); S={c:list(g.st) for c,g in F.groupby("clause")}; m=collections.Counter(sorted(c for c,_ in kit)); R=[]
for _ in range(2000):
    q={(c,S[c][i]) for c,k in m.items() for i in rng.choice(len(S[c]),k,replace=False)}; R.append(sum(bool(s&q) for _,_,s in tot))
pd.Series(R).value_counts().reindex(range(n+1),fill_value=0).rename_axis("errors_found").to_csv(H+"/random_sets.csv",header=["sets"])
say("random sets of the same size: mean",np.mean(R).round(2),"95th percentile",np.percentile(R,95),"share reaching",f,":",np.mean(np.array(R)>=f).round(3),"kit states per clause",dict(m))
b=[(c,k,s) for c,k,s in tot if not(c=="chakra" and k[0]=="cancellation")]; say("without the chakra cancellation error seen before the plan:",sum(bool(s&kit) for _,_,s in b),"of",len(b))
for col in("agent_risk","chakra"):
    w=F[(F[col]!=F.correct)&(F.clause.isin(["cancellation","flight change"]))]; say(col,w[["clause","state","correct",col]].head(40).to_string())
LOG.close()
