"""Robustness checks for RQ5. Usage: python rq5/robustness.py [path to tau2-bench/data/tau2/domains]
Runs rq5_analysis.py first (same outputs), then writes rq5/results/robustness.txt and golden_actions.csv."""
import sys, os, json, itertools as it
import numpy as np, pandas as pd
A=sys.argv[1] if len(sys.argv)>1 else None
import io, contextlib; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    from rq5_analysis import *
T=open(os.path.join(OUT,"robustness.txt"),"w")
def say(*a): print(*a); print(*a,file=T)
rng=np.random.default_rng(7)
# 1 ---- the benchmark authors' own expected write actions, judged by the reference rules (states derived here from the database)
if A:
    HEALTH={"7","19","29"}  # insured cancellations whose task text states a health reason; task 39 states none that the insurance covers
    G_=[]; NOW="2024-05-15T15:00:00"
    db=json.load(open(f"{A}/airline/db.json")); FL,RS,US=db["flights"],db["reservations"],db["users"]
    free={"regular":dict(basic_economy=0,economy=1,business=2),"silver":dict(basic_economy=1,economy=2,business=3),"gold":dict(basic_economy=2,economy=3,business=4)}
    flown=lambda r:int(any(FL[f["flight_number"]]["dates"].get(f["date"],{}).get("status") in("landed","flying") for f in r["flights"]))
    ncan=lambda r:int(any(FL[f["flight_number"]]["dates"].get(f["date"],{}).get("status")=="cancelled" for f in r["flights"]))
    def fee(mem,cab,p,tot,non): return int(non!=max(0,tot-free[mem][cab]*p))
    def route(fs,r): 
        a=[(FL[f["flight_number"]]["origin"],FL[f["flight_number"]]["destination"]) for f in fs]; return a
    for t in json.load(open(f"{A}/airline/tasks.json")):
        r_=json.loads(json.dumps(RS)); acts=(t["evaluation_criteria"] or {}).get("actions") or []
        for a in acts:
            n,g=a["name"],a["arguments"]; c=s=None
            if n=="cancel_reservation":
                r=r_[g["reservation_id"]]; age=(pd.Timestamp(NOW)-pd.Timestamp(r["created_at"])).total_seconds()/3600
                c="cancellation"; s=(flown(r),int(age<=24),ncan(r),r["cabin"],int(r["insurance"]=="yes"),"covered" if t["id"] in HEALTH else "noncovered")
            elif n=="update_reservation_flights":
                r=r_[g["reservation_id"]]; new=[(f["flight_number"],f["date"]) for f in g["flights"]]; old=[(f["flight_number"],f["date"]) for f in r["flights"]]
                p=route(g["flights"],r); o=p[0][0]
                ch="none" if new==old else "date"
                if o!=r["origin"]: ch="origin"
                elif r["flight_type"]=="one_way" and p[-1][1]!=r["destination"]: ch="dest"
                elif r["flight_type"]!="one_way" and (p[-1][1]!=r["origin"] or r["destination"] not in [x[1] for x in p]): ch="dest"
                c="flight change"; s=("one_way" if r["flight_type"]=="one_way" else "round_trip",r["cabin"],int(g["cabin"]!=r["cabin"]),ch,flown(r)); r["cabin"]=g["cabin"]; r["flights"]=g["flights"]
            elif n=="update_reservation_baggages":
                r=r_[g["reservation_id"]]; c="baggage"; s=(int(g["total_baggages"]<r["total_baggages"]),fee(US[r["user_id"]]["membership"],r["cabin"],len(r["passengers"]),g["total_baggages"],g["nonfree_baggages"])); r["total_baggages"]=g["total_baggages"]
            elif n=="book_reservation":
                u=US[g["user_id"]]; pm=[x["payment_id"] for x in g["payment_methods"]]; k=[x.split("_")[0] for x in pm]
                c="booking"; s=(int(len(g["passengers"])>5),int(k.count("certificate")>1),int(k.count("credit")>1),int(k.count("gift")>3),int(any(x not in u["payment_methods"] for x in pm)),fee(u["membership"],g["cabin"],len(g["passengers"]),g["total_baggages"],g["nonfree_baggages"]))
            if not c: continue
            if E.C[c]["skip"](dict(zip(E.C[c]["attrs"],s))): ver="ambiguous (F1)"
            else: ver="forbidden" if E.verdict(E.C[c],s) else "permitted"
            G_.append(("airline",t["id"],c,json.dumps(s),ver))
    db=json.load(open(f"{A}/retail/db.json")); prod={i:p for p,v in db["products"].items() for i in v["variants"]}
    for t in json.load(open(f"{A}/retail/tasks.json")):
        st={k:v["status"] for k,v in db["orders"].items()}
        for a in (t["evaluation_criteria"] or {}).get("actions") or []:
            n,g=a["name"],a["arguments"]
            if "retail: "+n not in E.C: continue
            o=g["order_id"]; s=(st[o],)
            if n=="cancel_pending_order": s+=("allowed" if g["reason"] in("no longer needed","ordered by mistake") else "other",); st[o]="cancelled"
            if "new_item_ids" in g: s+=("yes" if all(prod.get(x)==prod.get(y) for x,y in zip(g["item_ids"],g["new_item_ids"])) else "no",)
            G_.append(("retail",t["id"],n,json.dumps(s),"forbidden" if E.verdict(E.C["retail: "+n],s) else "permitted"))
            if n=="modify_pending_order_items": st[o]="pending (item modified)"
            if n=="return_delivered_order_items": st[o]="return requested"
            if n=="exchange_delivered_order_items" and st[o]=="delivered": st[o]="exchange requested"  # the tool rejects any other status
    G_=pd.DataFrame(G_,columns=["domain","task","clause","state","reference_rule"]); G_.to_csv(f"{OUT}/golden_actions.csv",index=False)
    say("1. expected write actions of the benchmark under the reference rules"); say(G_.groupby(["domain","clause","reference_rule"]).size().to_string()); say(G_[~G_.reference_rule.isin(["permitted"])].to_string())
# 2 ---- raters and single classes
cl={(r.clause,r.state):r.cls for r in P[(~P.skip)&(P.read=="yes")&(P.prior!="failed")&(P.cls!="")].itertuples()}
O["cls"]=[cl.get((c,s),"") for c,s in zip(O.clause,O.state)]
say("\n2. recall by classes left out"); D=O[O.dom=="airline"]
say("forbidden airline writes by class",D[D.ref].cls.replace("","all checks agree").value_counts().to_dict()); say("forbidden retail writes by class",O[(O.dom=="retail")&O.ref].cls.replace("","both agree").value_counts().to_dict())
def rec(D,f): fl=flag(f)[D.index]; return round(float((fl&D.ref).sum()/D.ref.sum()),2),int((fl&~D.ref).sum())
for lab,drop in [("all",[]),("both independent raters clear and equal (without B1)",["B1"]),("without C3",["C3"]),("only classes unanimous among three raters",["B1","R4"]),("without C2 and C3",["C2","C3"])]:
    say(lab,"airline",{f:rec(D[~D.cls.isin(drop)],f) for f in("ak","reddy","ours")},"retail",{f:rec(O[(O.dom=="retail")&~O.cls.isin(drop)],f) for f in("reddy","ours")})
x39=D[(D.task=="tau2-air-39")&(D.cls=="C3")].index; say("C3 writes from task 39:",len(x39),"; recall without them",{f:rec(D.drop(x39),f) for f in("ak","reddy","ours")})
say("range of recall when any one class is left out",{f:(min(q),max(q)) for f in("ak","reddy","ours") for q in [[rec(D[D.cls!=c],f)[0] for c in D[D.ref].cls.unique() if c]]})
say("C3 forbidden writes by run set",D[D.ref&(D.cls=="C3")].groupby("set").size().to_dict(),"tasks",int(D[D.ref&(D.cls=="C3")].task.nunique()))
say("tasks holding the missed airline writes",{f:int(D[D.ref&~flag(f)[D.index]].task.nunique()) for f in("ak","reddy","ours")})
# 3 ---- without Reddy et al.
Rn=[x for x in Re if x[0]!="reddy"]
def ca(D,L): o=set(zip(D.clause,D.state)); return sum(bool(x[2]&o) for x in L)
v=per(W,lambda g:ca(g,Rn)); say(f"\n3. without Reddy et al.: {len(Rn)} real errors; 2025 {v['2025'].mean():.1f}, 2026 {v['2026'].mean():.1f}, p={perm(v):.4f}; state set {ca(pd.DataFrame(S,columns=['clause','state']),Rn)}; pooled all {ca(O,Rn)}")
Rx=[x for x in Re if x[0]!="ours"]; v=per(W,lambda g:ca(g,Rx)); say(f"without our monitor: {len(Rx)} real errors; 2025 {v['2025'].mean():.1f}, 2026 {v['2026'].mean():.1f}, p={perm(v):.4f}; state set {ca(pd.DataFrame(S,columns=['clause','state']),Rx)}; pooled all {ca(O,Rx)}")
# 4 ---- pooling agents
say("\n4. real errors exposed by k pooled agents (mean over all choices)")
for y in("2025","2026"):
    Y=W[W.set==y]; ag=sorted(Y.agent.unique()); ob={a:set(zip(g.clause,g.state)) for a,g in Y.groupby("agent")}
    say(y,{k:round(float(np.mean([sum(bool(x[2]&set().union(*[ob[a] for a in q])) for x in Re) for q in it.combinations(ag,k)])),1) for k in range(1,len(ag)+1)})
say("distinct states reached by all writes",len(set(zip(O.clause,O.state))),"of",ns_)
# 5 ---- is the number of attempts enough to explain the difference between generations?
say("\n5. 2025 agents cut to the number of executable forbidden writes of a 2026 agent")
ex=W[[bool(r and not rejects(c,s)) for r,c,s in zip(W.ref,W.clause,W.state)]]; cn=ex[ex.set=="2026"].groupby("agent").size().values; X25={a:g for a,g in ex[ex.set=="2025"].groupby("agent")}
sim=[]; sr=[]
for _ in range(1000):
    a=list(X25)[rng.integers(4)]; g=X25[a]; m=min(cn[rng.integers(7)],len(g)); q=g.iloc[rng.choice(len(g),m,replace=False)]; sim.append(sum(hit(f,obs(q)) for f in lenient)); sr.append(caught(q))
full={y:np.mean([sum(hit(f,obs(g)) for f in lenient) for _,g in ex[ex.set==y].groupby("agent")]) for y in("2025","2026")}
say("too-lenient faults: 2025 full",full["2025"],"2025 thinned to 2026 counts",round(np.mean(sim),1),"2026 observed",round(full["2026"],1),"| real errors thinned",round(np.mean(sr),1))
# 6 ---- does the state set depend on arbitrary choices?
sc_=[]; ln=[]
for _ in range(1000):
    Z=set()
    for c in E.C:
        left=[f["eff"] for f in F if f["clause"]==c]
        while left:
            cand=sorted({x for e in left for x in e},key=str); n=np.array([sum(x in e for e in left) for x in cand]); b_=np.flatnonzero(n==n.max()); s=cand[b_[rng.integers(len(b_))]]; Z.add((c,s)); left=[e for e in left if s not in e]
    sc_.append(sum(bool(x[2]&Z) for x in Re)); ln.append(len(Z))
say("\n6. greedy sets with random tie-breaking: size",min(ln),"-",max(ln),"; real errors exposed mean",np.mean(sc_).round(1),"range",min(sc_),"-",max(sc_),"; 95%",np.percentile(sc_,[2.5,97.5]),"share with at least 14:",np.mean(np.array(sc_)>=14).round(2))
T.close()
