"""Figure 7: the outside test. Usage: python fig_outside.py <out.pdf>  (reads random_sets.csv, observed.txt and ../rq5/results/precision_recall.csv)"""
import os,sys,re
import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.size":8,"axes.labelsize":8.5,"xtick.labelsize":7.5,"ytick.labelsize":8,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"font.family":"DejaVu Sans"})
p=pd.read_csv(H+"/../rq5/results/precision_recall.csv"); p=p[(p.domain=="airline")&(p.clause=="all")].set_index("check")
rows=[("The Agent Knew",int(p.correct_flags.ak),int(p.forbidden.ak)),("Reddy et al.",int(p.correct_flags.reddy),int(p.forbidden.reddy)),("Our earlier monitor",int(p.correct_flags.ours),int(p.forbidden.ours))]
for n,k in (("agent-risk","agent_risk"),("Chakra","chakra")):
    m=re.search(k+r" flagged (\d+) wrong (\d+) missed (\d+)",open(H+"/observed.txt").read()); assert m.group(2)=="0"; rows.append((n,int(m.group(1)),int(m.group(1))+int(m.group(3))))
print(rows)
fig,(a,b)=plt.subplots(1,2,figsize=(7.2,2.8),gridspec_kw=dict(width_ratios=[1.35,1]),layout="constrained")
y=[0,1,2,3.6,4.6]; C="#1F5A8C"; M="#F0B27A"
for i,(n,c,t) in zip(y,rows):
    a.barh(i,c,color=C,height=.68); a.barh(i,t-c,left=c,color=M,hatch="////",edgecolor="white",lw=0,height=.68)
    a.text(c-12,i,f"{c/t:.2f}",ha="right",va="center",color="white",fontsize=8)
a.set_yticks(y,[r[0] for r in rows]); a.invert_yaxis(); a.set_xlim(0,1000); a.set_xticks([0,250,500,750,974]); a.set_xlabel("Forbidden airline writes (974 observed)")
a.text(1010,1,"in the study",rotation=270,va="center",ha="left",fontsize=7.5); a.text(1010,4.1,"not used\nbefore",rotation=270,va="center",ha="left",fontsize=7.5)
h=[plt.Rectangle((0,0),1,1,color=C),plt.Rectangle((0,0),1,1,fc=M,hatch="////",ec="white",lw=0)]
a.legend(h,["blocked (recall)","let through"],ncol=2,frameon=False,loc="lower center",bbox_to_anchor=(.5,1.0),fontsize=8)
q=pd.read_csv(H+"/random_sets.csv").set_index("errors_found").sets; s=100*q/q.sum()
b.bar(s.index,s.values,color="#A9B4BE",width=.8); b.set_xlabel("Errors found, of 6"); b.set_ylabel("Random sets of 24 states (%)"); b.set_xticks(range(7)); b.set_ylim(0,max(s)*1.12)
b.annotate("our 24 states",(5,s[5]+.6),(5,max(s)*.52),ha="center",fontsize=8.5,color=C,arrowprops=dict(arrowstyle="-|>",color=C,lw=1.6))
for ax,l in((a,"(a)"),(b,"(b)")): ax.set_title(l,loc="left",fontsize=9,fontweight="bold")
fig.savefig(sys.argv[1]); fig.savefig(sys.argv[1].replace(".pdf",".png"),dpi=200)
