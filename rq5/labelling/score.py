"""python score.py labels.csv KEY_open_after_labelling.csv"""
import sys, pandas as pd
a=pd.read_csv(sys.argv[1]); k=pd.read_csv(sys.argv[2]); d=a.merge(k,on="no"); d["same"]=d.label==d.reference
print("labelled",d.label.notna().sum(),"unclear",(d.label=="unclear").sum(),"agree",d.same.sum()); print(pd.crosstab(d.reference,d.label)); print(d[~d.same][["no","clause","state","reference","label","note"]].to_string())
n=(d.label.isin(["allowed","not allowed"])).sum(); e=(~d.same&d.label.isin(["allowed","not allowed"])).sum()
if n and not e: print("no disagreement in",n,"calls: 95% upper bound on the error rate in this sample design",round(1-.05**(1/n),3))
