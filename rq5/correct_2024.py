"""Corrects the 2024 airline coverage files. The released files were replayed without tau-bench's own flight-change
tool, which leaves the stored cabin unchanged; the recorded tool outputs show the stored cabin.
Usage: python correct_2024.py <tau-bench> <results folder>   (rewrites the three *_cov_2024.csv airline files there)
Only facts that follow from the stored cabin are changed (cabin, paid-bag count of baggage changes); two cancellations of
reservations that were booked in the same run are added."""
import sys, json, os, re, collections, csv
H=os.path.dirname(os.path.abspath(__file__)); T1,R=sys.argv[1:3]
src=open(H+"/recheck_facts.py").read(); ns={"__name__":"x","__file__":H+"/recheck_facts.py"}
sys.argv=["x",os.environ["TAU2"],T1,"/none","/none"]; exec(src[:src.index("new=collections.defaultdict(list)")],ns)
new=collections.defaultdict(list)
for g in("gpt-4o","sonnet-35-new"):
    for k,e in enumerate(json.load(open(f"{T1}/historical_trajectories/{g}-airline.json"))):
        for t,f in ns["airline"](e["traj"],ns["DB"]["tau1"]): new[(f"{g}-airline-{k}",t)].append((f,str(e["task_id"]),g))
COV=re.compile(r"\b(health|sick|ill|illness|hospital|medical|doctor|injur\w*|surgery|emergency|weather|storm|hurricane|snow\w*|flood\w*|typhoon|unwell)\b",re.I)
for fn,t,cols in(("psd_cov_2024.csv","cancel",["cabin"]),("psdf_cov_2024.csv","flight",["cabin"]),("psdo_cov_2024.csv","bags",["nonfree_mismatch"])):
    p=os.path.join(R,fn); rows=list(csv.DictReader(open(p))); n=collections.Counter(); ch=0; out=[]
    for r in rows:
        if t=="bags" and r["tool"]!="update_reservation_baggages": out.append(r); continue
        k=(r["sim_id"],t); f=new[k][n[k]][0]; n[k]+=1
        for c in cols:
            v=str(f[c]); v=str(float(v)) if "." in r[c] else v
            if v!=r[c]: r[c]=v; ch+=1
        out.append(r)
    add=0
    if t=="cancel":
        for k,l in new.items():
            for f,tid,g in l[n[k]:] if k[1]=="cancel" else []:
                tr=json.load(open(f"{T1}/historical_trajectories/{g}-airline.json"))[int(k[0].split("-")[-1])]["traj"]
                said=" ".join(m.get("content") or "" for m in tr if m["role"]=="user"); print("added",k,f,"customer:",said[-900:])
                out.append(dict(dataset="tau2024",file=f"{g}_airline_2024.json",sim_id=k[0],task_id=tid,**{c:str(f[c]) for c in("flown","within24","airline_cancelled","cabin","insurance")},reason="covered" if COV.search(said) else "noncovered",already_cancelled=str(f["already_cancelled"]))); add+=1
    with open(p,"w",newline="") as h: w=csv.DictWriter(h,fieldnames=list(rows[0])); w.writeheader(); w.writerows(out)
    print(fn,"facts changed",ch,"rows added",add)
