"""What do the tools of tau2-bench enforce by themselves? A call that the tool rejects counts as blocked. Needs tau2-bench."""
import os, sys, json
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from policy_state_kit import run, report
from tau2.registry import registry
def check(c):
    e=registry.get_env_constructor(c["domain"])(); b=e.tools.db.model_dump(mode="json")
    for k,v in c["db"].items(): b[k]={**b[k],**v}
    e.tools.db=type(e.tools.db).model_validate(b)
    try: e.tools.use_tool(c["call"]["tool"],**c["call"]["arguments"]); return False
    except Exception: return True
if __name__=="__main__": r=run(check); report(r); json.dump(r,open(H+"/result_benchmark_tools.json","w"),indent=1)
