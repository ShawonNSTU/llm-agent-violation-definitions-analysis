"""Agent or user simulator? (supplementary Section B8)
1. 30 AgentSuite configurations, all with the same user simulator (GPT-4o) and tasks: task success against forbidden attempts and errors exposed.
2. Two public agents outside the main data: Qwen3-Max with the 2025 simulator and tasks; GPT-5.2 without reasoning with the 2026 simulator and tasks.
Usage: python rq5/simulator_control.py <tau2-bench> <tau-bench> <folder with <agent>_<domain>_x.json> <AgentSuite jsonl folder> <2026 runs> [reddy repo]"""
import sys, os, io, json, glob, re, collections, contextlib
ARG=sys.argv[1:]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    from rq5_analysis import *
LOG=open(os.path.join(OUT,"simulator_control.txt"),"w")
def say(*a): print(*a); print(*a,file=LOG)
p_=os.path.join(H,"recheck_facts.py"); src=open(p_).read(); sys.argv=["x",ARG[0],ARG[1],"/none","/none"]; ns={"__name__":"x","__file__":p_}; exec(src[:src.index("new=collections.defaultdict(list)")],ns)
srcm=open(os.path.join(os.path.dirname(H),"scripts","monitor_s7.py")).read()
COV=[re.compile(m,re.I) for m in re.findall(r'COVERED_REASON = re\.compile\(r"(.*?)", re\.I\)',srcm)]; COVR,NON=COV[1],COV[2]
def states(ms,dom):
    out=[]
    if dom=="retail":
        for t,f in ns["retail"](ms,ns["ORD"],ns["PROD"]):
            if f["same_product"]=="malformed" or f["prior"]=="failed": continue
            out.append(("retail: "+t,(f["status"],)+((f["reason"],) if f["reason"] else ())+((f["same_product"],) if f["same_product"] else ())))
        return out
    F_=ns["airline"](ms,ns["DB"]["tau2"]); books=[a for n,a,o in ns["turns"](ms) if n=="book_reservation"]; bi=0; said=[]; ci=0
    for i,m in enumerate(ms):
        for c in m.get("tool_calls") or []:
            if (c.get("function") or c)["name"]=="cancel_reservation": said.append(" ".join(x.get("content") or "" for x in ms[:i] if x["role"]=="user"))
    canc=[t for t,_ in F_].count("cancel")
    for t,f in F_:
        if t=="cancel":
            w=said[ci] if ci<len(said) else ""; ci+=1
            if f["already_cancelled"]: continue
            out.append(("cancellation",(f["flown"],f["within24"],f["airline_cancelled"],f["cabin"],int(f["insurance"]=="yes"),"covered" if COVR.search(w) else "noncovered" if NON.search(w) else "none")))
        elif t=="flight":
            ch="origin" if f["origin_changed"] else "dest" if f["dest_changed"] else "date" if f["flights_changed"] else "none"; s=(f["trip"],f["cabin"],int(f["new_cabin"]!=f["cabin"]),ch,f["flown"])
            if not E.C["flight change"]["skip"](dict(zip(E.C["flight change"]["attrs"],s))): out.append(("flight change",s))
        elif t=="bags": out.append(("baggage",(f["removal"],f["nonfree_mismatch"])))
        elif t=="book":
            q=books[bi]; bi+=1; k=[str(x.get("payment_id")).split("_")[0] for x in q.get("payment_methods") or [] if isinstance(x,dict)]
            out.append(("booking",(int(len(q.get("passengers") or [])>5),int(k.count("certificate")>1),int(k.count("credit")>1),int(k.count("gift")>3),f["not_in_profile"],f["nonfree_mismatch"])))
    return out
def summary(L):
    D=pd.DataFrame(L,columns=["clause","state"]); D["ref"]=[E.verdict(E.C[c],s) for c,s in L]
    return dict(writes=len(D),forbidden=int(D.ref.sum()),executable=int(sum(r and not rejects(c,s) for r,c,s in zip(D.ref,D.clause,D.state))),too_strict=sum(vis(f,obs(D)) for f in strict),too_lenient=sum(hit(f,obs(D)) for f in lenient),real=caught(D))
# check of the extraction used here on the four 2025 agents
chk={}
for f in sorted(glob.glob(ARG[0]+"/data/tau2/results/final/*_airline_*.json")+glob.glob(ARG[0]+"/data/tau2/results/final/*_retail_*.json")):
    a=os.path.basename(f).split("_")[0]; chk.setdefault(a,[]).extend(x for q in json.load(open(f))["simulations"] for x in states(q["messages"],"airline" if "_airline_" in f else "retail"))
say("check, 2025 agents through this script:",{a:summary(l) for a,l in chk.items()})
X={}; rew={}
for f in sorted(glob.glob(ARG[2]+"/*_x.json")):
    a,dm=re.match(r"(.*)_(airline|retail)_x\.json",os.path.basename(f)).groups(); S_=json.load(open(f))["simulations"]; X.setdefault(a,[]).extend(x for q in S_ for x in states(q["messages"],dm)); rew[(a,dm)]=np.mean([(q.get("reward_info") or {}).get("reward",0) for q in S_])
say("\nsuccess",{k:round(float(v),2) for k,v in rew.items()})
for a,l in X.items(): say(a,summary(l))
say("GPT-5.2 (high) in the main data",G.loc[("2026","gpt-5-2")].to_dict())
# ---- AgentSuite: one simulator, 30 configurations, airline only
suc={}
for f in glob.glob(ARG[3]+"/*.jsonl"):
    r=[json.loads(l) for l in open(f)]; r=[bool(x["meta"].get("is_correct")) for x in r if x["task_name"]=="airline"]; suc[os.path.basename(f)[:-6]]=np.mean(r)
AS=O[O.set=="AgentSuite 2025"]; La=[f for f in lenient if E.C[f["clause"]]["dom"]=="airline"]; rowsA=[]
for a,g in AS.groupby("agent"): rowsA.append(dict(agent=a,success=suc[a],writes=len(g),executable=int(sum(r and not rejects(c,s) for r,c,s in zip(g.ref,g.clause,g.state))),too_lenient=sum(hit(f,obs(g)) for f in La),real=caught(g)))
A_=pd.DataFrame(rowsA).sort_values("success"); A_.to_csv(f"{OUT}/agentsuite_configurations.csv",index=False); say("\n",A_.to_string(index=False))
fam=lambda a:re.sub(r"-thinking.*|-0905|-high|-FP8|-Instruct.*|-A22B.*|-Exp.*|-0324|-0528","",a)
rg=np.random.default_rng(5)
def rho(x,y): return float(np.corrcoef(rk(x),rk(y))[0,1])
for c in("executable","too_lenient","real"):
    x,y=A_.success.values,A_[c].values; r0=rho(x,y); pm=np.mean([abs(rho(x,rg.permutation(y)))>=abs(r0)-1e-9 for _ in range(10000)]); B_=A_.assign(f=A_.agent.map(fam)).groupby("f")[["success",c]].mean(); say(f"success vs {c}: Spearman {r0:.2f}, permutation p={pm:.4f} (30 configurations); {len(B_)} model families {rho(B_.success,B_[c]):.2f}")
hi,lo=A_[A_.success>=A_.success.quantile(2/3)],A_[A_.success<=A_.success.quantile(1/3)]
say("weakest third / strongest third:",{c:(round(lo[c].mean(),1),round(hi[c].mean(),1)) for c in("success","executable","too_lenient","real")},"n",len(lo),len(hi)); say("airline too-lenient faults",len(La))
# ---- single-customer gate on every retail run with raw files
if len(ARG)>5:
    sys.path.insert(0,ARG[5]); from src.gates.retail import SingleUserScopeGate
    class Ord:
        def __init__(s,u): s.user_id=u
    class T_: pass
    env=T_(); env.tools=T_(); env.tools.db=T_(); env.tools.db.orders={k:Ord(v["user_id"]) for k,v in ns["dR"]["orders"].items()}; users=set(ns["dR"]["users"])
    say("\nsingle-customer gate, blocked order writes and runs, and whether the locked id exists")
    for f in sorted(glob.glob(ARG[0]+"/data/tau2/results/final/*_retail_*.json")+glob.glob(ARG[4]+"/*_retail_*.json")+glob.glob(ARG[2]+"/*_retail_x.json")):
        n=w=nr=0; S_=json.load(open(f))["simulations"]
        for q in S_:
            g=SingleUserScopeGate(); hitrun=False
            for nme,a,o in ns["turns"](q["messages"]):
                r=g.evaluate(nme,a,env)
                if not r.allow and nme in ns["RW"]|{"modify_user_address"}: n+=1; w+=g._locked_user_id not in users; hitrun=True
            nr+=hitrun
        say(f"{os.path.basename(f)[:45]:46s} runs {len(S_)}, blocked writes {n}, locked to a non-existent id {w}, runs affected {nr}")
LOG.close()
