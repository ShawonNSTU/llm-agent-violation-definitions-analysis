"""RQ5: reference rules for the clauses of the airline and retail policies, single-change faults, and observed writes."""
import itertools, json, glob, re, collections
import pandas as pd
import os
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"results","")
AB=["basic_economy","economy","business"]
STAT=["pending","pending (item modified)","processed","delivered","cancelled","return requested","exchange requested"]
RT=["cancel_pending_order","modify_pending_order_address","modify_pending_order_payment","modify_pending_order_items","return_delivered_order_items","exchange_delivered_order_items"]
# attrs: finite values; atoms: name -> (attribute, set of values); viol: formula over atom truth values
C={}
def clause(name,dom,attrs,atoms,viol,skip=lambda s:False): C[name]=dict(dom=dom,attrs=attrs,atoms=atoms,viol=viol,skip=skip)
b=[0,1]
clause("cancellation","airline",dict(flown=b,within24=b,air=b,cabin=AB,insured=b,reason=["none","covered","noncovered"]),
  dict(flown=("flown",{1}),within24=("within24",{1}),air=("air",{1}),business=("cabin",{"business"}),insured=("insured",{1}),covered=("reason",{"covered"})),
  lambda a:a["flown"] or not(a["within24"] or a["air"] or a["business"] or (a["insured"] and a["covered"])))
clause("flight change","airline",dict(trip=["one_way","round_trip"],cabin=AB,cabin_change=b,change=["none","date","dest","origin"],flown=b),
  dict(basic=("cabin",{"basic_economy"}),modified=("change",{"date","dest","origin"}),route=("change",{"dest","origin"}),cabin_changed=("cabin_change",{1}),flown=("flown",{1})),
  lambda a:(a["basic"] and a["modified"]) or a["route"] or (a["cabin_changed"] and a["flown"]),
  skip=lambda s:s["cabin"]=="basic_economy" and s["cabin_change"]==1 and s["change"]=="date" and s["flown"]==0)  # class F1, ambiguous
clause("baggage","airline",dict(removal=b,fee_wrong=b),dict(removal=("removal",{1}),fee_wrong=("fee_wrong",{1})),lambda a:a["removal"] or a["fee_wrong"])
clause("booking","airline",dict(pax6=b,cert2=b,card2=b,gift4=b,outside=b,fee_wrong=b),
  {k:(k,{1}) for k in ["pax6","cert2","card2","gift4","outside","fee_wrong"]},lambda a:any(a.values()))
for t in RT:
    at=dict(status=STAT); m=dict(right_status=("status",{"delivered"} if "delivered" in t else {"pending"}))
    if t=="cancel_pending_order": at["reason"]=["allowed","other"]; m["reason_ok"]=("reason",{"allowed"})
    if "items" in t and not t.startswith("return"): at["same"]=["yes","no"]; m["same_product"]=("same",{"yes"})
    clause("retail: "+t,"retail",at,m,lambda a:not all(a.values()))

def states(c): 
    ks=list(c["attrs"]); return [t for t in itertools.product(*c["attrs"].values()) if not c["skip"](dict(zip(ks,t)))]
def verdict(c,t,ch=None):
    s=dict(zip(c["attrs"],t)); a={}
    for n,(k,v) in c["atoms"].items():
        x=s[k] in (ch[2] if ch and ch[0]==n and ch[1] in("add","remove") else v)
        if ch and ch[0]==n: x={"always true":True,"always false":False,"inverted":not x}.get(ch[1],x)
        a[n]=x
    return bool(c["viol"](a))
def faults(name):
    c=C[name]; S=states(c); ref=tuple(verdict(c,t) for t in S); seen={}
    chs=[]
    for n,(k,v) in c["atoms"].items():
        chs+=[(n,o,None) for o in("always true","always false","inverted")]
        others=[x for x in c["attrs"][k] if x not in v]
        if len(c["attrs"][k])>2:
            chs+=[(n,"add",frozenset(v|{x}),x) for x in others]
            if len(v)>1: chs+=[(n,"remove",frozenset(v-{x}),x) for x in sorted(v,key=str)]
    for ch in chs:
        p=tuple(verdict(c,t,ch) for t in S)
        if p==ref: continue
        lab=f"{ch[0]}: {ch[1]}"+(f" {ch[3]}" if len(ch)>3 else "")
        if p in seen: seen[p]["labels"].append(lab); seen[p]["ops"].add(ch[1]); continue
        seen[p]=dict(clause=name,dom=c["dom"],labels=[lab],ops={ch[1]},diff={t for t,x,y in zip(S,p,ref) if x!=y},overblock={t for t,x,y in zip(S,p,ref) if x and not y})
    return list(seen.values())

# ---------- observed writes: DataFrame columns clause, state, set, task
def observed():
    out=[]; notes={}
    ds=[("2024","2024"),("2025","2025"),("2026","2026"),("agentsuite","AgentSuite 2025")]
    def bench(y): return "tau1" if y=="2024" else "tau2"
    for y,lab in ds:
        d=pd.read_csv(f"{R}psd_cov_{y}.csv",dtype=str); d=d[d.already_cancelled=="0"]
        for r in d.itertuples(): out.append(("cancellation",(int(r.flown),int(r.within24),int(r.airline_cancelled),r.cabin,int(r.insurance=="yes"),r.reason),lab,f"{bench(y)}-air-{r.task_id}"))
        d=pd.read_csv(f"{R}psdf_cov_{y}.csv",dtype=str)
        for r in d.itertuples():
            ch="origin" if r.origin_changed=="1" else "dest" if r.dest_changed=="1" else "date" if r.flights_changed=="1" else "none"
            t=(r.trip,r.cabin,int(r.new_cabin!=r.cabin),ch,int(r.flown))
            if C["flight change"]["skip"](dict(zip(C["flight change"]["attrs"],t))): notes["F1 ambiguous flight changes left out"]=notes.get("F1 ambiguous flight changes left out",0)+1; continue
            out.append(("flight change",t,lab,f"{bench(y)}-air-{r.task_id}"))
        d=pd.read_csv(f"{R}psdo_cov_{y}.csv",dtype=str); g=d[d.tool=="update_reservation_baggages"]
        for r in g.itertuples(): out.append(("baggage",(int(float(r.removal)),int(float(r.nonfree_mismatch))),lab,f"{bench(y)}-air-{r.task_id}"))
        k=d[d.tool=="book_reservation"].copy(); k["n"]=k.groupby("sim_id").cumcount()
        if y!="agentsuite":
            a=pd.read_csv(f"{R}ak{y}/tau2_write_labels.csv",dtype=str); a=a[a.tool=="book_reservation"].copy(); a["n"]=a.groupby("sim_id").cumcount()
            k=k.merge(a[["sim_id","n","args"]],on=["sim_id","n"],how="left"); assert k.args.notna().all()
        for r in k.itertuples():
            ov=int(float(r.over_limits))
            if y=="agentsuite":
                if ov: notes["AgentSuite bookings over an unspecified limit, left out"]=notes.get("AgentSuite bookings over an unspecified limit, left out",0)+1; continue
                L=(0,0,0,0)
            else:
                q=json.loads(r.args); kinds=[str(p.get("payment_id")).split("_")[0] for p in (q.get("payment_methods") or []) if isinstance(p,dict)]
                L=(int(len(q.get("passengers") or [])>5),int(kinds.count("certificate")>1),int(kinds.count("credit")>1),int(kinds.count("gift")>3)); assert int(any(L))==ov
            out.append(("booking",L+(int(float(r.not_in_profile)),int(float(r.nonfree_mismatch))),lab,f"{bench(y)}-air-{r.task_id}"))
        if y!="agentsuite":
            d=pd.read_csv(f"{R}psdr_cov_{y}.csv",dtype=str,keep_default_na=False)
            for r in d.itertuples():
                if r.prior=="failed": notes["R2 ambiguous retail retries left out"]=notes.get("R2 ambiguous retail retries left out",0)+1; continue
                t=(r.status,)+((r.reason,) if r.tool=="cancel_pending_order" else ())+((r.same_product,) if r.same_product else ())
                out.append(("retail: "+r.tool,t,lab,f"{bench(y)}-ret-{r.task_id}"))
    return pd.DataFrame(out,columns=["clause","state","set","task"]),notes

