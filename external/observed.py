"""Not in PLAN.md (added after the results): the outside checks' verdicts applied to the states of the observed airline writes. Usage: python observed.py"""
import os,sys,json,contextlib,io
import pandas as pd, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); Q=H+"/../rq5/"; os.chdir(Q); sys.path.insert(0,Q)
src=open(Q+"rq5_analysis.py").read(); g={"__name__":"x","__file__":Q+"rq5_analysis.py"}
g["OUT"]="/tmp"; a=sys.argv; sys.argv=["x"]
cut=src.index("def flag(col)")
pre=src[:cut].replace('LOG=open(','LOG=open("/dev/null","w") if True else open(')
exec(pre,g); sys.argv=a
O=g["O"]; V=pd.read_csv(H+"/verdicts.csv",keep_default_na=False); V["st"]=V.state.map(lambda s:tuple(json.loads(s)))
M={(r.clause,r.st):r for r in V.itertuples() if len(r.st)>1}
A=O[O.clause.isin(["cancellation","flight change","baggage","booking"])].copy()
miss=[k for k in zip(A.clause,A.state) if k not in M]
L=open(H+"/observed.txt","w")
def say(*x): print(*x); print(*x,file=L)
say("airline writes",len(A),"without a state in the space",len(miss),sorted(set(miss))[:5])
A=A[[k in M for k in zip(A.clause,A.state)]]; say("reference: forbidden",int(A.ref.sum()))
for c in("agent_risk","chakra"):
    b=np.array([getattr(M[k],c)=="block" for k in zip(A.clause,A.state)]); r=A.ref.to_numpy().astype(bool)
    say(c,"flagged",b.sum(),"wrong",(b&~r).sum(),"missed",(~b&r).sum(),"precision",round((b&r).sum()/b.sum(),2),"recall",round((b&r).sum()/r.sum(),2),"missed by clause",A[~b&r].clause.value_counts().to_dict())
