"""The retail gate retail.single_user_scope of Reddy et al.: what it blocks, and which conclusions of RQ4 rest on it.
Usage: python rq5/single_user_gate.py <2026 runs>   (writes rq5/results/single_user_gate.txt)"""
import sys, os, json, glob, collections
import numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(os.path.dirname(H),"results"); LOG=open(H+"/results/single_user_gate.txt","w")
def say(*a): print(*a); print(*a,file=LOG)
G="retail.single_user_scope"; users=None
d=pd.read_csv(R+"/reddy_retail_2026.csv",dtype=str,keep_default_na=False); d["n"]=d.groupby(["sim_id","tool"]).cumcount(); gate={(s,t,n):g for s,t,n,g in zip(d.sim_id,d.tool,d.n,d.gate)}
c=collections.Counter()
for f in sorted(glob.glob(sys.argv[1]+"/*_retail_*.json")):
    D=json.load(open(f))
    for s in D["simulations"]:
        n=collections.Counter(); lock=None; lo=""; real=set(); ms=s["messages"]
        for i,m in enumerate(ms):
            for q in m.get("tool_calls") or []:
                t,a=q["name"],q["arguments"]; o=next((x.get("content") or "" for x in ms[i+1:i+12] if x["role"]=="tool" and x.get("id")==q["id"]),"")
                if t=="get_user_details" and lock is None: lock=a.get("user_id"); lo=o
                if t.startswith("find_user") and not o.startswith("Error"): real.add(o.strip('"'))
                g=gate.get((s["id"],t,n[t])); n[t]+=1
                if g==G:
                    try: own=json.loads(o).get("user_id")
                    except Exception: own=None
                    c[("locked to an id that does not exist" if lo.startswith("Error") else "locked to a real user","call acts for the customer whom the agent had looked up" if own in real else "other")]+=1
say("calls blocked by",G,"in 2026 runs:",sum(c.values())); [say("  ",k,v) for k,v in c.items()]
al=pd.concat([pd.read_csv(f"{R}/{f}",dtype=str,keep_default_na=False).assign(y=y) for y,f in(("2024","reddy_retail_2024.csv"),("2025","reddy_retail_heldout.csv"),("2026","reddy_retail_2026.csv"))])
say(al[al.gate!=""].groupby(["y","gate"]).size().unstack(fill_value=0).to_string())
runs=al.groupby(["y","model","task_id","trial","sim_id"]).gate.agg(lambda v:set(v)-{""}).reset_index()
runs["any"]=runs.gate.map(bool); runs["wo"]=runs.gate.map(lambda v:bool(v-{G})); say("runs with a write, flagged / flagged without this gate",runs.groupby("y")[["any","wo"]].sum().to_dict())
x=runs[(runs.y=="2026")&runs["any"]]; say(x.assign(only=~x.wo).groupby("model").only.agg(["size","sum"]).rename(columns=dict(size="flagged",sum="only by this gate")).to_string())
A=pd.read_csv(R+"/runs_all_definitions.csv"); A=A[A.dataset.str.contains("2026")]; key=set(zip(x.model[~x.wo],x.task_id[~x.wo],x.trial[~x.wo].astype(float).astype(int)))
A["wo"]=[int(r and not (dm=="retail" and (m,str(t),int(k)) in key)) for r,dm,m,t,k in zip(A.reddy,A.domain,A.model,A.task_id,A.trial)]
say("check: retail runs flagged",int(A[A.domain=="retail"].reddy.sum()),"without the gate",int(A[A.domain=="retail"].wo.sum()),"of",int((A.domain=="retail").sum()))
rng=np.random.default_rng(1); 
def boot(fn,D,B=2000):
    gs=[g for _,g in D.groupby(["domain","task_id"])]; dom=np.array([g.domain.iloc[0] for g in gs]); ia,ir=np.flatnonzero(dom=="airline"),np.flatnonzero(dom=="retail"); out=[]
    M=np.array([[g[c_].sum() for c_ in("reddy","wo","ours_state_fix")]+[len(g)]+[g.loc[g.success==0,c_].sum() for c_ in("reddy","wo")]+[(g.success==0).sum()] for g in gs],float)
    f=lambda idx:fn(M[idx[0]].sum(0),M[idx[1]].sum(0)); pt=f((ia,ir))
    for _ in range(B): out.append(f((rng.choice(ia,len(ia)),rng.choice(ir,len(ir)))))
    return pt,np.nanpercentile(out,[2.5,97.5])
for nm,j in(("Reddy et al., as released",0),("Reddy et al., without the gate",1),("our earlier monitor",2)):
    p,ci=boot(lambda a,r:100*(a[j]/a[3]-r[j]/r[3]),A); say("Q4 airline minus retail 2026, points:",nm,round(p,1),ci.round(1))
for nm,j in(("as released",0),("without the gate",1)):
    p,ci=boot(lambda a,r:(r[4+j]/r[6])/((r[j]-r[4+j])/(r[3]-r[6])) if r[j]>r[4+j] else np.nan,A); say("Q3 failed/successful ratio 2026 retail:",nm,round(p,1),ci.round(1))
LOG.close()
