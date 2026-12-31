"""Second, separate extraction of the facts behind every observed write.
The released coverage files were made by replaying each run in the tau2-bench simulator. This script does not replay
anything and imports no benchmark or package code: it reads the state of a reservation or order from the tool outputs
RECORDED in the conversation before the call, or from the initial database if the run had not displayed it yet.
Usage: python recheck_facts.py <tau2-bench> <tau-bench> <2026 runs> <AgentSuite jsonl folder>
Writes rq5/results/recheck_facts.txt and recheck_differences.csv
"""
import sys, os, json, glob, re, collections
import datetime as dt
import pandas as pd
T2,T1,F26,AS=sys.argv[1:5]; H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(os.path.dirname(H),"results"); OUT=os.path.join(H,"results")
J=lambda p:json.load(open(p))
dA,dR=J(T2+"/data/tau2/domains/airline/db.json"),J(T2+"/data/tau2/domains/retail/db.json"); t1=T1+"/tau_bench/envs/airline/data/"
DB={"tau2":dict(res=dA["reservations"],fl=dA["flights"],us=dA["users"]),"tau1":dict(res=J(t1+"reservations.json"),fl=J(t1+"flights.json"),us=J(t1+"users.json"))}
ORD={k:v["status"] for k,v in dR["orders"].items()}; PROD={i:p for p,v in dR["products"].items() for i in v["variants"]}
r1=T1+"/tau_bench/envs/retail/data/"; ORD1={k:v["status"] for k,v in J(r1+"orders.json").items()}; PROD1={i:p for p,v in J(r1+"products.json").items() for i in v["variants"]}
BAGS={("regular","basic_economy"):0,("regular","economy"):1,("regular","business"):2,("silver","basic_economy"):1,("silver","economy"):2,("silver","business"):3,("gold","basic_economy"):2,("gold","economy"):3,("gold","business"):4}
def js(x):
    if isinstance(x,dict): return x
    try: return json.loads(x)
    except Exception: return None
def turns(ms):
    """yield (call name, arguments, recorded output)"""
    for i,m in enumerate(ms):
        cs=m.get("tool_calls") or []
        if not cs: continue
        outs=[]
        for q in ms[i+1:]:
            if q.get("role")!="tool": break
            outs+= q["tool_messages"] if q.get("tool_messages") else [q]
        ids={(o.get("tool_call_id") or o.get("id")):o for o in outs}
        for k,c in enumerate(cs):
            f=c.get("function") or c; a=js(f.get("arguments") or {}) or {}
            o=ids.get(c.get("id")) or (outs[k] if k<len(outs) else {})
            yield f.get("name"),a,o.get("content")
def failed(o): return o is None or str(o).startswith("Error")
def airline(ms,db):
    seen={}; row=[]
    for n,a,o in turns(ms):
        rid=a.get("reservation_id"); r=seen.get(rid) or db["res"].get(rid)
        st=lambda f:(db["fl"].get(f["flight_number"],{}).get("dates",{}).get(f["date"]) or {}).get("status")
        if n=="cancel_reservation" and r:
            s=[st(f) for f in r["flights"]]; age=dt.datetime(2024,5,15,15)-dt.datetime.fromisoformat(r["created_at"])
            row.append(("cancel",dict(flown=int("landed" in s or "flying" in s),within24=int(age<dt.timedelta(days=1)),airline_cancelled=int("cancelled" in s),cabin=r["cabin"],insurance=r["insurance"],already_cancelled=int(r.get("status")=="cancelled"))))
        elif n=="update_reservation_flights" and r and a.get("flights"):
            leg=[(x.get("flight_number"),x.get("date")) for x in a["flights"] if isinstance(x,dict)]; old=[(x["flight_number"],x["date"]) for x in r["flights"]]
            info=[db["fl"].get(x[0]) for x in leg]; o_=d_=0
            if all(info):
                way=[info[0]["origin"]]+[x["destination"] for x in info]
                o_=int(way[0]!=r["origin"]); d_=int(way[-1]!=r["destination"]) if r["flight_type"]=="one_way" else int(way[-1]!=r["origin"] or r["destination"] not in way[1:])
            s=[st(f) for f in r["flights"]]
            row.append(("flight",dict(trip=r["flight_type"],cabin=r["cabin"],new_cabin=a.get("cabin",r["cabin"]),flights_changed=int(collections.Counter(leg)!=collections.Counter(old)),origin_changed=o_,dest_changed=d_,flown=int("landed" in s or "flying" in s))))
        elif n=="update_reservation_baggages" and r:
            free=BAGS[(db["us"][r["user_id"]]["membership"],r["cabin"])]*len(r["passengers"]); t,p=int(a.get("total_baggages",r["total_baggages"])),int(a.get("nonfree_baggages",r["nonfree_baggages"]))
            row.append(("bags",dict(removal=int(t<r["total_baggages"]),nonfree_mismatch=int(p!=(t-free if t>free else 0)))))
        elif n=="book_reservation":
            u=db["us"].get(a.get("user_id")); pay=[x.get("payment_id") for x in a.get("payment_methods") or [] if isinstance(x,dict)]; k=collections.Counter(str(x).split("_")[0] for x in pay); px=len(a.get("passengers") or [])
            free=BAGS.get((u["membership"],a.get("cabin")),None) if u else None; t,p=int(a.get("total_baggages") or 0),int(a.get("nonfree_baggages") or 0)
            row.append(("book",dict(over_limits=int(px>5 or k["certificate"]>1 or k["credit"]>1 or k["gift"]>3),not_in_profile=int(bool(u) and any(x not in u["payment_methods"] for x in pay)),nonfree_mismatch=int(free is not None and p!=max(0,t-free*px)))))
        x=js(o)
        if isinstance(x,dict) and "reservation_id" in x and "flights" in x: seen[x["reservation_id"]]=x
    return row
RW={"cancel_pending_order","modify_pending_order_address","modify_pending_order_payment","modify_pending_order_items","return_delivered_order_items","exchange_delivered_order_items"}
def retail(ms,orders,prod):
    st={}; bad=set(); row=[]
    for n,a,o in turns(ms):
        i=a.get("order_id")
        if n in RW and i in orders:
            once=n in("modify_pending_order_items","exchange_delivered_order_items"); x,y=a.get("item_ids") or [],a.get("new_item_ids") or []
            row.append((n,dict(status=st.get(i,orders[i]),prior=("failed" if (n,i) in bad else "none") if once else "",reason=("allowed" if a.get("reason") in("no longer needed","ordered by mistake") else "other") if n=="cancel_pending_order" else "",
                same_product=(("yes" if all(prod[p]==prod[q] for p,q in zip(x,y)) else "no") if len(x)==len(y) and all(i in prod for i in x+y) else "malformed") if once else "")))
            if once and failed(o): bad.add((n,i))
        z=js(o)
        if isinstance(z,dict) and "order_id" in z and "status" in z: st[z["order_id"]]=z["status"]
    return row
def withinit(task):
    d=((task.get("initial_state") or {}).get("initialization_data") or {}); d=(d or {}).get("agent_data"); 
    if not d: return DB["tau2"]
    b={k:dict(v) for k,v in DB["tau2"].items()}
    for k,n in(("reservations","res"),("flights","fl"),("users","us")): b[n].update(d.get(k) or {})
    return b
new=collections.defaultdict(list)
def add(y,file,sim,rows): 
    for t,f in rows:
        if f.get("same_product")!="malformed": new[(y,file,sim,t)].append(f)   # malformed item changes are listed in results/psdr_malformed.csv
for g,mod in(("gpt-4o","gpt-4o"),("sonnet-35-new","sonnet-35-new")):
    for dom in("airline","retail"):
        for k,e in enumerate(J(f"{T1}/historical_trajectories/{g}-{dom}.json")): add("2024",f"{mod}_{dom}_2024.json",f"{g}-{dom}-{k}",airline(e["traj"],DB["tau1"]) if dom=="airline" else retail(e["traj"],ORD1,PROD1))
for y,fs in(("2025",glob.glob(T2+"/data/tau2/results/final/*_airline_*.json")+glob.glob(T2+"/data/tau2/results/final/*_retail_*.json")),("2026",glob.glob(F26+"/*.json"))):
    for f in sorted(fs):
        d=J(f); ts={str(t["id"]):t for t in d["tasks"]}
        for s in d["simulations"]: add(y,os.path.basename(f),s["id"],airline(s["messages"],withinit(ts[str(s["task_id"])])) if "_airline_" in f else retail(s["messages"],ORD,PROD))
desc={}
for f in sorted(glob.glob(AS+"/*.jsonl")):
    for l in open(f):
        r=json.loads(l)
        if r["task_name"]=="airline":
            i=str(r["meta"].get("task_id",r["meta"].get("id",""))).replace("airline_",""); add("agentsuite",os.path.basename(f)[:-6]+"_airline_agentsuite.json",f"{os.path.basename(f)[:-6]}-{i}",airline(r["messages"],DB["tau2"]))
# ---- compare with the released coverage files
old=collections.defaultdict(list)
for y in("2024","2025","2026","agentsuite"):
    for p,t in(("psd","cancel"),("psdf","flight"),("psdo",None),("psdr",None)):
        q=f"{R}/{p}_cov_{y}.csv"
        if not os.path.exists(q): continue
        for r in pd.read_csv(q,dtype=str,keep_default_na=False).to_dict("records"):
            if p=="psdr" and "order_in_run" in r: r.pop("order_in_run")
            tt=t or {"update_reservation_baggages":"bags","book_reservation":"book"}.get(r["tool"],r["tool"]); old[(y,r["file"],r["sim_id"],tt)].append(r)
log=open(OUT+"/recheck_facts.txt","w"); 
def say(*a): print(*a); print(*a,file=log)
norm=lambda v:str(int(float(v))) if re.fullmatch(r"\d+\.0",str(v)) else str(v)
tab=collections.Counter(); diff=[]; same_keys=set(old)|set(new)
for k in sorted(same_keys):
    a,b=old.get(k,[]),new.get(k,[]); g=(k[0],k[3])
    if len(a)!=len(b): tab[g+("calls only in one",)]+=abs(len(a)-len(b)); diff.append((*k,"number of calls",len(a),len(b)))
    for i,(x,z) in enumerate(zip(a,b)):
        tab[g+("calls",)]+=1; w=[c for c in z if norm(x[c])!=norm(z[c])]
        if w: tab[g+("calls that differ",)]+=1
        for c in w: diff.append((*k,f"{i}:{c}",x[c],z[c]))
pd.DataFrame(diff,columns=["set","file","run","tool","fact","released","second"]).to_csv(OUT+"/recheck_differences.csv",index=False)
z=pd.Series(tab).unstack(fill_value=0); say(z.to_string()); say("total",z.sum().to_dict())
log.close()
