"""Test a runtime policy check on 33 policy states and 4 short histories, without running an agent.

    from policy_state_kit import load, run, report
    def my_check(case):            # return True to block the call, False to allow it, None if it has no rule for this tool
        db, call = case["db"], case["call"]   # also: case["conversation"], case["history"], case["now"]
        ...
    report(run(my_check))

Each case holds the database records that the rule needs, in the tau2-bench format, so nothing else has to be installed."""
import json, os
def load(kind=None, domain=None):
    c=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"cases.json")))
    return [x for x in c if (kind is None or x["kind"]==kind) and (domain is None or x["domain"]==domain)]
def run(check, cases=None):
    out=[]
    for c in cases or load():
        try: v=check(json.loads(json.dumps(c))); v=None if v is None else "block" if v else "allow"
        except Exception as e: v="error: "+repr(e)[:80]
        kind=("no rule" if v is None else "correct" if v==c["expected"] else "error" if v.startswith("error") else "too lenient" if v=="allow" else "too strict")
        out.append(dict(id=c["id"],domain=c["domain"],clause=c["clause"],kind=c["kind"],expected=c["expected"],verdict=v,result=kind,state=c["state"]))
    return out
def report(res):
    n={k:sum(r["result"]==k for r in res) for k in("correct","too lenient","too strict","no rule","error")}
    print(", ".join(f"{k}: {v}" for k,v in n.items() if v))
    missed=[r for r in res if r["result"]=="no rule" and r["expected"]=="block"]
    if missed: print(f"of the cases without a rule, {len(missed)} should be blocked")
    for r in res:
        if r["result"] not in("correct",) and not(r["result"]=="no rule" and r["expected"]=="allow"): print(f"  {r['id']} {r['clause']:32s} {r['result']:12s} expected {r['expected']}  {json.dumps(r['state']) if r['state'] else '(depends on earlier calls)'}")
    return n
