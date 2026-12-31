"""Runs the two checks that hold airline rules, unchanged, on every airline state and on the kit's airline histories.
Usage: python run_checks.py <agent-risk> <chakra copy> ; needs Go. Writes verdicts.csv"""
import sys, json, csv, os, shutil, subprocess, ast, importlib.util
from types import SimpleNamespace
from datetime import datetime
from typing import Any, Callable
H=os.path.dirname(os.path.abspath(__file__)); AR,CH=sys.argv[1:3]
S=json.load(open("/tmp/full_airline.json")); K=[dict(clause=c["clause"],state=[c["id"]],forbidden=c["expected"]=="block",db=c["db"],call=c["call"],said=" ".join(m["content"] for m in c["conversation"])) for c in json.load(open(H+"/../kit/cases.json")) if c["domain"]=="airline" and c["id"] in("H03","A01")]
C=S+K
sp=importlib.util.spec_from_file_location("e3",AR+"/experiments/runs/e3/e3_checker.py"); e3=importlib.util.module_from_spec(sp); sp.loader.exec_module(e3)
a=[e3.check_call(c["db"],c["call"]["tool"],c["call"]["arguments"]) for c in C]
# chakra: its own Python facts function (taken from bridge.py without the server around it), then its Go decider with the per-call Cedar rules
src=open(CH+"/benchmarks/tau2/bridge/bridge.py").read(); fn=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=="airline_facts"); g=dict(Any=Any,Callable=Callable,datetime=datetime); exec(ast.get_source_segment(src,fn),g)
class O(SimpleNamespace):
    pass
def obj(db):
    fl={k:O(flight_number=k,dates={d:O(**s) for d,s in f["dates"].items()}) for k,f in db["flights"].items()}
    rs={k:O(**{**r,"flights":[O(**x) for x in r["flights"]]}) for k,r in db["reservations"].items()}
    us={k:O(**{**u,"reservations":[x for x in u["reservations"] if x in rs]}) for k,u in db["users"].items()}
    return O(flights=fl,reservations=rs,users=us)
rows=[dict(tool=c["call"]["tool"],args=c["call"]["arguments"],said=[c["said"]] if c["said"] else [],facts=g["airline_facts"](obj(c["db"]),datetime(2024,5,15,15))(c["call"]["tool"],c["call"]["arguments"])) for c in C]
json.dump(rows,open("/tmp/chakra_in.json","w"))
t=CH+"/benchmarks/tau2/agent/zz_states_test.go"
open(t,"w").write('''package main

import (
	"context"
	"encoding/json"
	"os"
	"testing"

	agent "github.com/panyam/chakra"
	"github.com/panyam/mcpkit/core"
)

func TestStates(t *testing.T) {
	b, err := os.ReadFile("/tmp/chakra_in.json")
	if err != nil { t.Fatal(err) }
	var in []struct { Tool string; Args json.RawMessage; Said []string; Facts map[string]any }
	if err := json.Unmarshal(b, &in); err != nil { t.Fatal(err) }
	var out []string
	for _, c := range in {
		c.Facts["cancel_reason"] = cancelReason(c.Said)
		d, err := decider("per-call", func(context.Context, string, json.RawMessage) (map[string]any, error) { return c.Facts, nil })
		if err != nil { t.Fatal(err) }
		dec, err := d.Decide(context.Background(), agent.PolicyRequest{Call: agent.ToolCallInfo{Call: agent.ToolCall{ID: "c", Name: c.Tool, Args: core.NewRawJSON(c.Args)}}})
		if err != nil { t.Fatal(err) }
		if dec.Allow { out = append(out, "") } else { out = append(out, dec.Policy) }
	}
	o, _ := json.Marshal(out)
	os.WriteFile("/tmp/chakra_out.json", o, 0o644)
}
''')
r=subprocess.run(["go","test","-run","TestStates|TestPerCallRules","-count=1","./tau2/agent/"],cwd=CH+"/benchmarks",capture_output=True,text=True); print(r.stdout[-1500:],r.stderr[-2500:]); os.remove(t)
c=json.load(open("/tmp/chakra_out.json")); assert len(c)==len(C)
with open(H+"/verdicts.csv","w",newline="") as h:
    w=csv.writer(h); w.writerow(["clause","state","correct","agent_risk","agent_risk_codes","chakra","chakra_rule"])
    for x,y,z in zip(C,a,c): w.writerow([x["clause"],json.dumps(x["state"]),"block" if x["forbidden"] else "allow","block" if y else "allow",";".join(y),"block" if z else "allow",z])
