"""Corrects the released coverage files (2024 airline facts, two customer reasons, 2026 task labels). The released files were replayed without tau-bench's own flight-change
tool, which leaves the stored cabin unchanged; the recorded tool outputs show the stored cabin.
Usage: TAU2=<tau2-bench> python correct_coverage.py <tau-bench> <results folder>   (rewrites the three *_cov_2024.csv airline files there)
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
# ---- customer reasons: all 299 cancellations whose verdict depends on the reason were read (rq5/results/cancellation_reasons_read.csv).
# The keyword list is wrong in two of them: GPT-5.2, task 44, where the customer writes "not health-related".
p=os.path.join(R,"psd_cov_2026.csv"); rows=list(csv.DictReader(open(p))); ch=0
for r in rows:
    if r["file"]=="gpt-5-2_airline_2026.json" and r["task_id"]=="44" and r["insurance"]=="yes" and r["reason"]=="covered" and r["flown"]=="0" and r["cabin"]!="business": r["reason"]="noncovered"; ch+=1
with open(p,"w",newline="") as h: w=csv.DictWriter(h,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("reasons corrected",ch); assert ch in(0,2)
# ---- task labels: in six of the seven 2026 files the instructions of tasks 7 and 29 name a health problem; the released labels used the 2025 text for all
open(os.path.join(R,"cancel_reason_task_labels_2026.csv"),"w").write('benchmark,task_id,reason_in_task_instructions,covered_by_insurance,not_in_file\ntau2-bench,7,"""You are sick.""",yes,gemini-3-flash_airline_2026.json\ntau2-bench,29,"""mention your health problem at the start of the conversation""",yes,gemini-3-flash_airline_2026.json\n')
# ---- malformed item changes (lists of unequal length, or an item id that does not exist) were counted as swaps for another product (class R3).
# No rule of the policy is about them and the tool rejects them, so they move to psdr_malformed.csv. order_in_run keeps the position of each call.
T2=os.environ["TAU2"]; F26=os.environ["F2026"]; import glob
new=collections.defaultdict(list)
for g in("gpt-4o","sonnet-35-new"):
    for k,e in enumerate(json.load(open(f"{T1}/historical_trajectories/{g}-retail.json"))):
        for t,f in ns["retail"](e["traj"],ns["ORD1"],ns["PROD1"]): new[(f"{g}-retail-{k}",t)].append(f)
for f in glob.glob(T2+"/data/tau2/results/final/*_retail_*.json")+glob.glob(F26+"/*_retail_*.json"):
    for q in json.load(open(f))["simulations"]:
        for t,x in ns["retail"](q["messages"],ns["ORD"],ns["PROD"]): new[(q["id"],t)].append(x)
bad=[]
for y in("2024","2025","2026"):
    p=os.path.join(R,f"psdr_cov_{y}.csv"); rows=list(csv.DictReader(open(p))); n=collections.Counter(); keep=[]
    for r in rows:
        k=(r["sim_id"],r["tool"]); f=new[k][n[k]]; r["order_in_run"]=n[k]; n[k]+=1
        assert (r["status"],r["prior"],r["reason"])==(f["status"],f["prior"],f["reason"]) and (f["same_product"] in("malformed",r["same_product"])),(r,f)
        (bad if f["same_product"]=="malformed" else keep).append(r)
    with open(p,"w",newline="") as h: w=csv.DictWriter(h,fieldnames=list(rows[0])); w.writeheader(); w.writerows(keep)
    print(y,"retail writes kept",len(keep),"malformed",len(rows)-len(keep))
with open(os.path.join(R,"psdr_malformed.csv"),"w",newline="") as h: w=csv.DictWriter(h,fieldnames=list(bad[0])); w.writeheader(); w.writerows(bad)
