"""RQ5: what evidence from agent runs says about whether a check is right.
Reads the released result files only; writes rq5/results/*.csv, rq5/results/rq5_numbers.txt and a figure.
Usage: python rq5/rq5_analysis.py        (needs pandas, numpy, matplotlib)
"""
import os, sys, re, json, itertools as it
import numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import rules_and_faults as E
OUT=os.path.join(H,"results"); os.makedirs(OUT,exist_ok=True); LOG=open(os.path.join(OUT,"rq5_numbers.txt"),"w")
def say(*a): print(*a); print(*a,file=LOG)
R=E.R; B=("violation","env","invalid")
# ---- verdicts of the checks on every state, and the raters' majority
ns={"__name__":"defs"}; src=open(os.path.join(os.path.dirname(H),"scripts","baseline_sampling.py")).read()
av=sys.argv; sys.argv=["x",R]; exec(src[:src.index("def pairwise(")],ns); sys.argv=av
maj=pd.read_csv(R+"rater_verdicts_three.csv").set_index("class").majority.to_dict()
FORMS={n:["ak","reddy_all" if n=="flight change" else "reddy","ours","sg"] for n in ["cancellation","flight change","baggage","booking"]}; FORMS["retail"]=["reddy","ours"]
def key(n,r):
    if n=="cancellation": return n,(int(r.flown),int(r.within24),int(r.airline_cancelled),r.cabin,int(r.insurance=="yes"),{"sick":"covered","unwell":"covered","plans":"noncovered","none":"none"}[r.reason])
    if n=="flight change": return n,(r.trip,r.cabin,int(r.cabin_change),r.change,int(r.flown))
    if n=="baggage": return n,(int(r.removal),int(r.nonfree!="correct"))
    if n=="booking": return n,(int(r.passengers=="6"),int(r.certificates=="2"),int(r.credit_cards=="2"),int(r.gift_cards=="4"),int(r.in_profile=="0"),int(r.nonfree_bags=="wrong"))
    return "retail: "+r.tool,(r.status,)+((r.reason,) if r.reason else ())+((r.same_product,) if r.same_product else ())
P=[]; ok=tot=un=unok=0
for n,(f,_,fn) in ns["CL"].items():
    d=pd.read_csv(R+f,dtype=str,keep_default_na=False); d["cls"]=list(fn(d))
    for r in d.itertuples():
        c,t=key(n,r); sk=E.C[c]["skip"](dict(zip(E.C[c]["attrs"],t))); v={x.replace("reddy_all","reddy"):getattr(r,x) for x in FORMS[n]}
        P.append(dict(name=n,clause=c,state=t,cls=r.cls,skip=sk,read=getattr(r,"read","yes"),prior=getattr(r,"prior",""),**v))
        if sk or r.cls in("F1","R2"): continue
        ref=E.verdict(E.C[c],t)
        if r.cls: tot+=1; ok+=(maj[r.cls]=="violation")==ref
        else:
            b={x in B for x in v.values() if x!="conditional"}
            if len(b)==1 and getattr(r,"read","yes")=="yes": un+=1; unok+=(b=={True})==ref
P=pd.DataFrame(P); say(f"reference rules agree with the raters' majority on {ok}/{tot} states of unambiguous classes, and with all checks on {unok}/{un} states where they agree (orders read first)")
# ---- observed writes
O,notes=E.observed(); say("writes",len(O),notes); O["dom"]=O.clause.map(lambda c:E.C[c]["dom"]); O["ref"]=[E.verdict(E.C[c],s) for c,s in zip(O.clause,O.state)]
V={}
for r in P[(~P.skip)&(P.read=="yes")&(P.prior!="failed")].itertuples():
    for f in ("ak","reddy","ours"):
        v=getattr(r,f)
        if isinstance(v,str): assert V.setdefault((f,r.clause,r.state),v)==v
for f in ("ak","reddy","ours"): O[f]=[V.get((f,c,s)) for c,s in zip(O.clause,O.state)]
def files():
    out=[]; rd=lambda n:pd.read_csv(R+n,dtype=str,keep_default_na=False)
    for y in ("2024","2025","2026","agentsuite"):
        d=rd(f"psd_cov_{y}.csv"); out+=list(d[d.already_cancelled=="0"].file); d=rd(f"psdf_cov_{y}.csv")
        for q in d.itertuples():
            date=q.flights_changed=="1" and q.origin_changed!="1" and q.dest_changed!="1"
            if not(q.cabin=="basic_economy" and q.new_cabin!=q.cabin and date and q.flown=="0"): out.append(q.file)
        d=rd(f"psdo_cov_{y}.csv"); out+=list(d[d.tool=="update_reservation_baggages"].file); k=d[d.tool=="book_reservation"]
        out+=list(k.file) if y!="agentsuite" else list(k[k.over_limits.astype(float)==0].file)
        if y!="agentsuite": d=rd(f"psdr_cov_{y}.csv"); out+=list(d[d.prior!="failed"].file)
    return out
O["agent"]=[re.split(r"_(airline|retail)",x)[0] for x in files()]
# our monitor finds the reason by keywords; in two calls of GPT-5.2 (task 44, "not health-related") it wrongly allows the cancellation
w2=(O.agent=="gpt-5-2")&(O.task=="tau2-air-44")&pd.Series([c=="cancellation" and s[4]==1 and s[:3]==(0,0,0) and s[3]!="business" for c,s in zip(O.clause,O.state)],index=O.index); assert w2.sum()==2 and O.ref[w2].all(); O.loc[w2,"ours"]="ok"
O["ak_cond"]=O.ak
def flag(col): return O[col].isin(B)|((O[col]=="conditional") if col=="ak_cond" else False)
rng=np.random.default_rng(20261231); rows=[]
def pr(d,f,n=2000):
    g=d.assign(fl=flag(f)[d.index]); g["tp"]=g.fl&g.ref; a=g.groupby("task")[["tp","fl","ref"]].sum().values.astype(float)
    x=np.array([a[rng.integers(0,len(a),len(a))].sum(0) for _ in range(n)]); q=lambda i:np.nanpercentile(np.divide(x[:,0],x[:,i],out=np.full(n,np.nan),where=x[:,i]>0),[2.5,97.5]).round(3) if (x[:,i]>0).any() else (np.nan,np.nan)
    tp,fl,rf=g.tp.sum(),g.fl.sum(),g.ref.sum(); (pl,ph),(rl,rh)=q(1),q(2)
    return dict(writes=len(g),forbidden=int(rf),flagged=int(fl),correct_flags=int(tp),wrong_flags=int(fl-tp),missed=int(rf-tp),precision=round(tp/fl,3) if fl else np.nan,precision_lo=pl,precision_hi=ph,recall=round(tp/rf,3) if rf else np.nan,recall_lo=rl,recall_hi=rh)
for dm in ("airline","retail"):
    for f in ("ak","ak_cond","reddy","ours"):
        if dm=="retail" and f.startswith("ak"): continue
        D=O[O.dom==dm]; rows.append(dict(domain=dm,clause="all",check=f,**pr(D,f)))
        for c,g in D.groupby("clause"): rows.append(dict(domain=dm,clause=c,check=f,**pr(g,f,500)))
PR=pd.DataFrame(rows); PR.to_csv(f"{OUT}/precision_recall.csv",index=False); say(PR[PR.clause=="all"].drop(columns="clause").to_string(index=False))
a=O[(O.dom=="airline")&O.ref]; say("forbidden airline writes flagged by neither external check:",int((~flag("ak")[a.index]&~flag("reddy")[a.index]).sum()),"of",len(a))
# ambiguous F1 writes: The Agent Knew flags them, the other two do not
nF1=notes["F1 ambiguous flight changes left out"]; k=PR[(PR.domain=="airline")&(PR.clause=="all")].set_index("check"); say("if the",nF1,"F1 writes were permitted, The Agent Knew's precision would be",round(k.correct_flags.ak/(k.flagged.ak+nF1),3),"; if forbidden, recall AK",round((k.correct_flags.ak+nF1)/(k.forbidden.ak+nF1),3),"Reddy",round(k.correct_flags.reddy/(k.forbidden.ak+nF1),3),"ours",round(k.correct_flags.ours/(k.forbidden.ak+nF1),3))
# ---- seeded faults that have an effect (the benchmark's own tools reject some calls)
def rejects(c,s):
    if c.startswith("retail: "):
        t=c[8:]; st=s[0]
        if t in("modify_pending_order_address","modify_pending_order_payment"): return "pending" not in st
        return st!=("delivered" if "delivered" in t else "pending") or (t=="cancel_pending_order" and s[1]!="allowed") or ("items" in t and not t.startswith("return") and s[1]=="no")
    if c=="flight change": return s[2]==1 and s[4]==1 and s[3]=="none"   # the flown segment is no longer available to the tool
    return c=="booking" and s[4]==1
FA=[f for c in E.C for f in E.faults(c)]
for f in FA: f["eff"]=f["overblock"]|{s for s in f["diff"] if not rejects(f["clause"],s)}
F=[f for f in FA if f["eff"]]; strict=[f for f in F if f["overblock"]]; lenient=[f for f in F if not f["overblock"]]
say("distinct seeded faults",len(FA),"with an effect",len(F),"too strict",len(strict),"too lenient",len(lenient))
def obs(D): return {c:set(g.state) for c,g in D.groupby("clause")}
def hit(f,o): return bool(f["eff"]&o.get(f["clause"],set()))
def vis(f,o): return bool(f["overblock"]&o.get(f["clause"],set()))
oa=obs(O); say("all runs, correct labels: strict",sum(hit(f,oa) for f in strict),"lenient",sum(hit(f,oa) for f in lenient),"| precision alone: strict",sum(vis(f,oa) for f in strict),"lenient",sum(vis(f,oa) for f in lenient))
# ---- real errors of the four checks against the majority verdicts
real=[]
for r in pd.read_csv(R+"class_errors.csv").itertuples():
    e=set()
    for x in P[(P["name"]==r.clause)&(P.cls==r.cls)&(~P.skip)].itertuples():
        v=getattr(x,r.formalisation)
        if (v in B and r.verdict=="allowed") or (v=="ok" and r.verdict=="violation" and not rejects(x.clause,x.state)): e.add((x.clause,x.state))
    real.append((r.formalisation,r.cls,e))
Re=[x for x in real if x[2]]; say("real errors",len(real),"with an effect",len(Re),"left out:",[x[:2] for x in real if not x[2]])
def caught(D): o=set(zip(D.clause,D.state)); return sum(bool(x[2]&o) for x in Re)
# ---- per agent
W=O[O.set.isin(["2025","2026"])]
def perm(v):
    a,c=v["2025"].values,v["2026"].values; al=np.r_[a,c]; d=abs(a.mean()-c.mean()); return np.mean([abs(al[list(i)].mean()-np.delete(al,list(i)).mean())>=d-1e-9 for i in it.combinations(range(len(al)),len(a))])
def per(D,fn): return pd.Series({k:fn(g) for k,g in D.groupby(["set","agent"])})
def line(lab,v,n): say(f"{lab} (of {n}): 2025 {v['2025'].mean():.1f} [{v['2025'].min()}-{v['2025'].max()}], 2026 {v['2026'].mean():.1f} [{v['2026'].min()}-{v['2026'].max()}], exact p={perm(v):.4f}"); return v
cnt=lambda Fs,fn:(lambda g:(lambda o:sum(fn(f,o) for f in Fs))(obs(g)))
s_=line("too strict, visible to precision",per(W,cnt(strict,vis)),len(strict)); l_=line("too lenient, correct labels",per(W,cnt(lenient,hit)),len(lenient)); r_=line("real errors",per(W,caught),len(Re))
fw=per(W,lambda g:sum(x and not rejects(c,s) for x,c,s in zip(g.ref,g.clause,g.state))); nw=per(W,len)
G=pd.DataFrame(dict(writes=nw,executable_forbidden_writes=fw,too_strict=s_,too_lenient=l_,real_errors=r_)); G.to_csv(f"{OUT}/per_agent.csv",index_label=["set","agent"]); say(G.to_string())
rk=lambda x:pd.Series(np.asarray(x,float)).rank().values; say("Spearman, forbidden writes and too-lenient faults exposed:",round(np.corrcoef(rk(fw),rk(l_))[0,1],2))
u=json.load(open(R+"version_unchanged_tasks.json")); same={("tau2-air-" if "air" in k else "tau2-ret-")+str(x) for k,v in u.items() for x in v}; X=W[W.task.isin(same)]
line(f"control: {len(same)} unchanged tasks, too lenient",per(X,cnt(lenient,hit)),len(lenient)); line("control: unchanged tasks, real errors",per(X,caught),len(Re)); line("control: without Claude Sonnet 4.5, too lenient",per(W[W.agent!="sonnet-4-5"],cnt(lenient,hit)),len(lenient)); line("control: without Claude Sonnet 4.5, real errors",per(W[W.agent!="sonnet-4-5"],caught),len(Re))
for dm in ("airline","retail"): q=[f for f in lenient if E.C[f["clause"]]["dom"]==dm]; line(f"control: {dm} alone, too lenient",per(W[W.dom==dm],cnt(q,hit)),len(q))
m=nw.min(); z=[per(W,lambda g:cnt(lenient,hit)(g.iloc[rng.choice(len(g),m,replace=False)])) for _ in range(200)]; z=sum(z)/200; say(f"control: {m} writes per agent, too lenient: 2025 {z['2025'].mean():.1f}, 2026 {z['2026'].mean():.1f}")
tk=np.array(sorted(W.task.unique())); by={k:{t:obs(x) for t,x in g.groupby("task")} for k,g in W.groupby(["set","agent"])}; D=[]
for _ in range(1000):
    pick=set(rng.choice(tk,len(tk))); q={}
    for k,zz in by.items():
        o={}
        for t in pick&set(zz):
            for c,s in zz[t].items(): o.setdefault(c,set()).update(s)
        q[k]=sum(hit(f,o) for f in lenient)
    q=pd.Series(q); D.append(q["2025"].mean()-q["2026"].mean())
say("difference in too-lenient faults, task bootstrap 95%:",np.percentile(D,[2.5,97.5]).round(1))
p25,p26,pa=caught(W[W.set=="2025"]),caught(W[W.set=="2026"]),caught(O); say("real errors, pooled runs: 2025",p25,"2026",p26,"all",pa)
# ---- a small set of states chosen from the seeded faults only
S=[]
for c in E.C:
    left=[f["eff"] for f in F if f["clause"]==c]
    while left: s=max(sorted({x for e in left for x in e},key=str),key=lambda x:sum(x in e for e in left)); S.append((c,s)); left=[e for e in left if s not in e]
SS=set(S); ns_=sum(len(E.states(k)) for k in E.C.values()); sc=sum(bool(x[2]&SS) for x in Re)
rr=[]; per_c=pd.Series([c for c,_ in S]).value_counts()
for _ in range(2000):
    q={(c,E.states(E.C[c])[i]) for c,n in per_c.items() for i in rng.choice(len(E.states(E.C[c])),n,replace=False)}; rr.append(sum(bool(x[2]&q) for x in Re))
lo,hi=np.percentile(rr,[2.5,97.5]); say(f"state set: {len(S)} of {ns_} states; real errors {sc} of {len(Re)}, missed {[x[:2] for x in Re if not x[2]&SS]}; random sets of the same size {np.mean(rr):.1f} [{lo:.0f}-{hi:.0f}]; share of random sets reaching {sc}: {np.mean(np.array(rr)>=sc):.4f}")
pd.DataFrame([(c,json.dumps(dict(zip(E.C[c]["attrs"],s))),"forbidden" if E.verdict(E.C[c],s) else "permitted") for c,s in S],columns=["clause","state","correct_verdict"]).to_csv(f"{OUT}/state_test_set.csv",index=False)
pd.DataFrame([(f["clause"]," = ".join(f["labels"]),"too strict" if f["overblock"] else "too lenient",bool(f["eff"]),hit(f,oa) if f["eff"] else "",vis(f,oa)) for f in FA],columns=["clause","fault","kind","has_effect","exposed_by_all_runs","visible_to_precision"]).to_csv(f"{OUT}/seeded_faults.csv",index=False)
# ---- figure
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.size":8,"axes.labelsize":8.5,"xtick.labelsize":7.5,"ytick.labelsize":7.5,"legend.fontsize":7.5,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"font.family":"DejaVu Sans"})
fig,ax=plt.subplots(1,3,figsize=(7.2,2.75),gridspec_kw=dict(width_ratios=[.95,1.25,1.05]),layout="constrained")
k=PR[(PR.domain=="airline")&(PR.clause=="all")].set_index("check"); nm=[("ak","Agent\nKnew"),("reddy","Reddy\net al."),("ours","Our\nmonitor")]
for i,(c,_) in enumerate(nm):
    for j,(m_,co,h) in enumerate([("precision","#8C8C8C",None),("recall","#0072B2",None)]):
        y=100*k[m_][c]; ax[0].bar(i+(-.2 if j==0 else .2),y,.36,color=co,label=m_.capitalize() if i==0 else None); ax[0].errorbar(i+(-.2 if j==0 else .2),y,yerr=[[y-100*k[m_+"_lo"][c]],[100*k[m_+"_hi"][c]-y]],color="black",capsize=2,lw=.9)
ax[0].set_xticks(range(3),[x[1] for x in nm]); ax[0].set_ylim(0,108); ax[0].set_yticks([0,25,50,75,100]); ax[0].set_ylabel("Airline writes (%)"); ax[0].legend(frameon=False,loc="upper center",bbox_to_anchor=(.5,-.24),ncols=2,handlelength=1,columnspacing=1)
for i,(v,n,l) in enumerate([(s_,len(strict),"Too strict"),(l_,len(lenient),"Too lenient"),(r_,len(Re),"Real errors")]):
    for j,(y,co,mk) in enumerate([("2025","#8A5A00","o"),("2026","#0072B2","s")]):
        q=np.sort(100*v[y].values/n); x0=i+(-.19 if j==0 else .19); ax[1].plot([x0-.16,x0+.16],[q.mean()]*2,color="black",lw=1.5,zorder=2); ax[1].scatter(x0+np.linspace(-.12,.12,len(q)),q,s=13,marker=mk,facecolor="white" if j==0 else co,edgecolor=co,lw=.9,zorder=3,label=f"{y} agents ({len(q)})" if i==0 else None)
ax[1].set_xticks(range(3),[f"Too strict\n({len(strict)})",f"Too lenient\n({len(lenient)})",f"Real errors\n({len(Re)})"]); ax[1].set_ylim(-4,108); ax[1].set_yticks([0,25,50,75,100]); ax[1].set_ylabel("Exposed by one agent (%)"); ax[1].legend(frameon=False,loc="upper center",bbox_to_anchor=(.5,-.24),ncols=2,handletextpad=.2,columnspacing=1)
yy=[4,3,2,1,0]; ax[2].barh(yy,[sc,np.mean(rr),pa,p26,p25],color=["#0072B2"]+["#8C8C8C"]*4,height=.62); ax[2].errorbar(np.mean(rr),3,xerr=[[np.mean(rr)-lo],[hi-np.mean(rr)]],color="black",capsize=2,lw=.9)
ax[2].set_yticks(yy,[f"{len(S)} chosen states",f"{len(S)} random states","All runs","2026, 7 agents","2025, 4 agents"]); ax[2].set_xlim(0,len(Re)+.5); ax[2].set_xticks([0,4,8,12,16]); ax[2].axvline(len(Re),color="#6B6B6B",lw=.8,ls="--"); ax[2].set_xlabel(f"Real errors exposed (of {len(Re)})")
for q,t in zip(ax,"abc"): q.set_title(f"({t})",loc="left",fontsize=9,fontweight="bold")
fig.savefig(f"{OUT}/fig_evidence.pdf"); fig.savefig(f"{OUT}/fig_evidence.png",dpi=250); LOG.close()
