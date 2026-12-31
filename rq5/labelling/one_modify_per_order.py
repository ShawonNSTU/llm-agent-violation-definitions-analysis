"""Retail writes that the reference rules permit although another modify tool had already succeeded on the same order.
Usage: TAU2_BENCH=... TAU_BENCH=... RUNS_2026=... python one_modify_per_order.py"""
import sys,json,glob,os,csv,collections,random,hashlib
PP=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),""); sys.path.insert(0,PP)
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from verdict_check import *
A=["x",os.environ["TAU2_BENCH"],os.environ["TAU_BENCH"],os.environ["RUNS_2026"],"/none"]; sys.argv=A  # folders: tau2-bench, tau-bench, leaderboard result files of 2026
s=open(PP+"recheck_facts.py").read(); ns={"__name__":"x","__file__":PP+"recheck_facts.py"}; exec(s[:s.index("new=collections.defaultdict(list)")],ns)
runs={}
for f in glob.glob(A[1]+"/data/tau2/results/final/*.json")+glob.glob(A[3]+"/*.json"):
    if "_airline_" in f or "_retail_" in f:
        for q in json.load(open(f))["simulations"]: runs[q["id"]]=q["messages"]
for g in("gpt-4o","sonnet-35-new"):
    for d in("airline","retail"):
        for k,e in enumerate(json.load(open(f"{A[2]}/historical_trajectories/{g}-{d}.json"))): runs[f"{g}-{d}-{k}"]=e["traj"]
Q=O[(O.dom=="retail")&O.set.isin(["2024","2025","2026"])].copy()

import re
MOD=("modify_pending_order_address","modify_pending_order_payment","modify_pending_order_items")
js=ns["js"]; res=[]; nof=0
for i in Q.index:
    if Q.clause[i][8:] not in MOD: continue
    sim,tool,nn,y=Q.sim[i]
    if sim not in runs: nof+=1; continue
    ms=runs[sim]; cnt=0; prior=[]; hit=None
    for j,m in enumerate(ms):
        for c in m.get("tool_calls") or []:
            f=c.get("function") or c; a=js(f.get("arguments") or {}) or {}
            o=next((q.get("content") for q in ms[j+1:j+15] if q["role"]=="tool" and (q.get("tool_call_id") or q.get("id"))==c.get("id")),None)
            if hit is None and f["name"]==tool and a.get("order_id") in ns["ORD"]:
                if cnt==nn: hit=(a["order_id"],[n for n,od in prior if od==a["order_id"]])
                cnt+=1
            if hit is None and f["name"] in MOD and o is not None and not str(o).startswith("Error"): prior.append((f["name"],a.get("order_id")))
        if hit: break
    if hit is None: nof+=1; continue
    res.append((i,Q.set[i],tool,json.dumps(Q.state[i]),bool(Q.ref[i]),"+".join(sorted({x[21:] for x in hit[1]}))))
D=pd.DataFrame(res,columns=["i","set","tool","state","forbidden","earlier"])
print("modify calls on retail orders",len(D),"not located",nof)
W=D[(~D.forbidden)&(D.earlier!="")]
print("permitted by the reference rules although another modify tool had succeeded on the order:",len(W)); print(W.groupby(["set","tool","earlier"]).size())
print("states",W.state.value_counts().to_dict())
r=Q.ref.astype(bool); w=set(W.i)
for c in("reddy","ours"):
    f=Q[c].isin(B); n=r|Q.index.isin(w); print(c,"recall now",round((f&r).sum()/r.sum(),3),(f&r).sum(),r.sum(),"if these were forbidden",round((f&n).sum()/n.sum(),3),(f&n).sum(),n.sum())

T=json.load(open(A[1]+"/data/tau2/domains/retail/tasks.json")); k=0
for t in T:
    d=collections.defaultdict(list)
    for x in (t.get("evaluation_criteria") or {}).get("actions") or []:
        if x["name"] in MOD: d[x["arguments"].get("order_id")].append(x["name"])
    k+=any(len(l)>1 for l in d.values())
print("tasks",len(Q.task[list(w)].unique()),"| benchmark tasks whose expected solution uses two modify tools on one order:",k,"of",len(T))
