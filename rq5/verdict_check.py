"""Does the verdict of a check on the enumerated state equal what the check said about the recorded call itself?
The per-call outputs of The Agent Knew and of Reddy et al. on the 2024, 2025 and 2026 runs are in results/. Our earlier monitor
gives verdicts per run only, and AgentSuite runs were not scored, so neither is covered.
Usage: python rq5/verdict_check.py   (writes rq5/results/verdict_check.txt)"""
import os, sys, io, contextlib, pandas as pd
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    from rq5_analysis import *
def ids():
    out=[]; rd=lambda n:pd.read_csv(R+n,dtype=str,keep_default_na=False)
    def num(d,t): d=d.copy(); d["n"]=d.groupby("sim_id").cumcount(); d["t"]=t; return d
    for y in("2024","2025","2026","agentsuite"):
        d=num(rd(f"psd_cov_{y}.csv"),"cancel_reservation"); d=d[d.already_cancelled=="0"]; out+=list(zip(d.file,d.sim_id,d.t,d.n))
        d=num(rd(f"psdf_cov_{y}.csv"),"update_reservation_flights")
        for q in d.itertuples():
            date=q.flights_changed=="1" and q.origin_changed!="1" and q.dest_changed!="1"
            if not(q.cabin=="basic_economy" and q.new_cabin!=q.cabin and date and q.flown=="0"): out.append((q.file,q.sim_id,q.t,q.n))
        d=rd(f"psdo_cov_{y}.csv"); b=num(d[d.tool=="update_reservation_baggages"],"update_reservation_baggages"); out+=list(zip(b.file,b.sim_id,b.t,b.n))
        k=num(d[d.tool=="book_reservation"],"book_reservation"); k=k if y!="agentsuite" else k[k.over_limits.astype(float)==0]; out+=list(zip(k.file,k.sim_id,k.t,k.n))
        if y!="agentsuite":
            d=rd(f"psdr_cov_{y}.csv"); d["n"]=d.order_in_run.astype(int); d=d[d.prior!="failed"]; out+=list(zip(d.file,d.sim_id,d.tool,d.n))
    return out
I=ids(); assert len(I)==len(O); O["sim"]=[(x[1],x[2],x[3],y) for x,y in zip(I,O.set)]
LOG=open(os.path.join(OUT,"verdict_check.txt"),"w")
def say(*a): print(*a); print(*a,file=LOG)
def table(fs,col):
    m={}
    for y,f in fs:
        d=pd.read_csv(R+f,dtype=str,keep_default_na=False); d["n"]=d.groupby(["sim_id","tool"]).cumcount()
        m.update({(s,t,n,y):v for s,t,n,v in zip(d.sim_id,d.tool,d.n,d[col])})
    return m
ak=table([(y,f"ak{y}/tau2_write_labels.csv") for y in("2024","2025","2026")],"label")
r_a=table([("2024","reddy_airline_2024.csv"),("2025","reddy_airline_heldout_all.csv"),("2026","reddy_airline_2026_all.csv")],"gate"); r_r=table([("2024","reddy_retail_2024.csv"),("2025","reddy_retail_heldout.csv"),("2026","reddy_retail_2026.csv")],"gate")
def cmp(name,D,actual,pred):
    D=D[D.sim.isin(actual.keys())]; a=D.sim.map(actual); z=pd.crosstab(pred(D),a); say(f"\n{name}: calls compared {len(D)}"); say(z.to_string()); return D,a
A=O[O.dom=="airline"]
D,a=cmp("The Agent Knew",A,ak,lambda d:d.ak); bad=D[(D.ak=="violation")!=(a=="NOT_ALLOWED")]; say("flag differs:",len(bad)); say(bad[["set","clause","state","ak","ref"]].assign(actual=a[bad.index]).value_counts().head(30).to_string())
for nm,dm,t in(("Reddy et al., airline (2025 and 2026 full bundle; 2024 headline bundle)","airline",r_a),("Reddy et al., retail","retail",r_r)):
    D,a=cmp(nm,O[O.dom==dm],t,lambda d:d.reddy); act=(a!="")&(~a.str.contains("read"))
    bad=D[(D.reddy.isin(B))!=act]; say("flag differs (read-before-write gate not counted):",len(bad)); say(bad[["set","clause","state","reddy","ref"]].assign(actual=a[bad.index]).value_counts().head(30).to_string())
LOG.close()
