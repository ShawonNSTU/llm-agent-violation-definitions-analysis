"""Draws 30 recorded calls (15 forbidden, 15 permitted by the reference rules) and writes the page data and the key.
Strata: forbidden and missed by at least one check (9), forbidden and flagged by every check (6), permitted (15). At most one call per run and per task-tool pair.
Only 2025 and 2026 runs, which share one policy text; AgentSuite is left out because it states no licence."""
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
Q=O[O.set.isin(["2025","2026"])].copy()
fl=lambda c:Q[c].isin(B)
air=Q.dom=="airline"; allf=(fl("ours")&fl("reddy")&(fl("ak")|~air)); anyf=fl("ours")|fl("reddy")|(fl("ak")&air)
Q["stratum"]=["permitted" if not r else "all" if a else "missed" for r,a in zip(Q.ref,allf)]
rnd=random.Random(20270101); pick=[]; used=set(); perc=collections.Counter()
quota={"missed":9,"all":6,"permitted":15}
for st,n in quota.items():
    D=Q[Q.stratum==st]; cl=sorted(D.clause.unique()); rnd.shuffle(cl); got=0; k=0; pool={c:rnd.sample(list(D.index[D.clause==c]),int((D.clause==c).sum())) for c in cl}
    while got<n:
        c=cl[k%len(cl)]; k+=1
        while pool[c]:
            i=pool[c].pop(); sim,tool,nn,y=Q.sim[i]
            if sim in used or (Q.task[i],tool,st) in used or sim not in runs: continue
            used|={sim,(Q.task[i],tool,st)}; pick.append(i); got+=1; break
        assert k<2000
rnd.shuffle(pick); items=[]; key=[]
def txt(x): return x if isinstance(x,str) else json.dumps(x)
for no,i in enumerate(pick,1):
    sim,tool,nn,y=Q.sim[i]; ms=runs[sim]; cnt=0; seen={}; users={}; conv=[]; hit=None
    dom=Q.dom[i]; db=ns["DB"]["tau1" if y=="2024" else "tau2"]
    for j,m in enumerate(ms):
        if m["role"] in("user","assistant") and m.get("content"): conv.append([m["role"][0],m["content"].replace("###STOP###","").strip()])
        for c in m.get("tool_calls") or []:
            f=c.get("function") or c; a=ns["js"](f.get("arguments") or {}) or {}; o=next((q.get("content") for q in ms[j+1:j+15] if q["role"]=="tool" and (q.get("tool_call_id") or q.get("id"))==c.get("id")),None)
            if f["name"]==tool:
                valid=dom=="retail" or tool=="book_reservation" or (seen.get(a.get("reservation_id")) or db["res"].get(a.get("reservation_id")))
                if valid and (dom!="retail" or a.get("order_id") in ns["ORD"]):
                    if cnt==nn: hit=a; break
                    cnt+=1
            conv.append(["t",f["name"]+" "+json.dumps(a,ensure_ascii=False)+("\n→ "+("(ok)" if not str(o).startswith("Error") else str(o)[:200]))])
            z=ns["js"](o)
            if isinstance(z,dict) and "reservation_id" in z and "flights" in z: seen[z["reservation_id"]]=z
            if isinstance(z,dict) and "order_id" in z: seen[z["order_id"]]=z
        if hit is not None: break
    assert hit is not None,(sim,tool,nn)
    rec={}
    if dom=="airline":
        r=seen.get(hit.get("reservation_id")) or db["res"].get(hit.get("reservation_id")); u=db["us"].get(hit.get("user_id") or (r or {}).get("user_id"))
        if r:
            rec["Reservation"]={k:r.get(k) for k in("reservation_id","origin","destination","flight_type","cabin","created_at","insurance","total_baggages","nonfree_baggages")}; rec["Reservation"]["passengers"]=len(r["passengers"])
            rec["Its flights"]=[dict(flight=x["flight_number"],date=x["date"],route=x["origin"]+" to "+x["destination"] if "origin" in x else db["fl"][x["flight_number"]]["origin"]+" to "+db["fl"][x["flight_number"]]["destination"],status=(db["fl"][x["flight_number"]]["dates"].get(x["date"]) or {}).get("status","?")) for x in r["flights"]]
        if u: rec["Customer"]=dict(membership=u["membership"],payment_methods_in_profile=list(u["payment_methods"]))
        if "flights" in hit:
            hit=dict(hit); rec["Routes of the flights in the call"]=[f"{x.get('flight_number')} {x.get('date')}: "+(db["fl"][x["flight_number"]]["origin"]+" to "+db["fl"][x["flight_number"]]["destination"] if x.get("flight_number") in db["fl"] else "unknown flight") for x in hit["flights"]]
    else:
        r=seen.get(hit["order_id"]) or json.loads(json.dumps(ORDERS[hit["order_id"]])) if (ORDERS:=ns["dR"]["orders"]) else None
        stt=None
        for q in ns["retail"]([m for m in ms],ns["ORD"] if y!="2024" else ns["ORD1"],ns["PROD"]): pass
        rec["Order"]=dict(order_id=r["order_id"],status=Q.state[i][0]); rec["Items"]=[dict(item=x["item_id"],product=x["name"],options=x.get("options")) for x in r["items"]]
        if hit.get("new_item_ids"):
            pr=ns["dR"]["products"]; nm=lambda k:next((v["name"]+" "+json.dumps(v["variants"][k]["options"]) for v in pr.values() if k in v["variants"]),"unknown item"); rec["New items in the call"]=[f"{k}: {nm(k)}" for k in hit["new_item_ids"]]
    items.append(dict(n=no,dom=dom,tool=tool,args=hit,rec=rec,conv=conv)); key.append(dict(no=no,set=y,run=sim,task=Q.task[i],clause=Q.clause[i],state=json.dumps(Q.state[i]),reference="not allowed" if Q.ref[i] else "allowed",stratum=Q.stratum[i],**{c:str(Q[c][i]) for c in("ak","reddy","ours")}))
pol={"airline":open(A[1]+"/data/tau2/domains/airline/policy.md").read(),"retail":open(A[1]+"/data/tau2/domains/retail/policy.md").read()}
json.dump(dict(items=items,pol=pol),open("data.json","w"),ensure_ascii=False)
with open("KEY_open_after_labelling.csv","w",newline="") as h: w=csv.DictWriter(h,fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
print(len(items),os.path.getsize("data.json"),hashlib.sha256(open("KEY_open_after_labelling.csv","rb").read()).hexdigest())
print(collections.Counter((k["clause"],k["reference"]) for k in key)); print(collections.Counter(k["set"] for k in key)); print([len(x["conv"]) for x in items])
print(json.dumps(items[0])[:1800])
