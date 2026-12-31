"""The gates of Reddy et al. on the kit. Needs tau2-bench and their repository (commit 3262f34).
Usage: python example_reddy.py <reason-less-verify-more-code>"""
import sys, csv, json, os
sys.path.insert(0,sys.argv[1]); H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from policy_state_kit import load, run, report
from src.gates.policy import BaggageAllowanceGate,BasicEconomyFlightChangeGate,CabinChangeOnFlownGate,CancellationEligibilityGate,PassengerCountImmutabilityGate,RouteImmutabilityGate
from src.gates.retail import CancelReasonGate,ModifyExchangeOncePerOrderGate,OrderStatusPreconditionGate,SameProductTypeGate,SingleUserScopeGate
from tau2.registry import registry
ENV={d:registry.get_env_constructor(d)() for d in("airline","retail")}; BASE={d:e.tools.db.model_dump(mode="json") for d,e in ENV.items()}; CLS={d:type(e.tools.db) for d,e in ENV.items()}
def check(c):
    d=c["domain"]; b=dict(BASE[d]); 
    for k,v in c["db"].items(): b[k]={**b[k],**v}
    e=ENV[d]; e.tools.db=CLS[d].model_validate(b)
    G=[g() for g in((BaggageAllowanceGate,BasicEconomyFlightChangeGate,CabinChangeOnFlownGate,CancellationEligibilityGate,PassengerCountImmutabilityGate,RouteImmutabilityGate) if d=="airline" else (CancelReasonGate,ModifyExchangeOncePerOrderGate,OrderStatusPreconditionGate,SameProductTypeGate,SingleUserScopeGate))]
    for h in c["history"]:
        for g in G: g.evaluate(h["tool"],h["arguments"],e)
    return any(not g.evaluate(c["call"]["tool"],c["call"]["arguments"],e).allow for g in G)
r=run(check); report(r); json.dump(r,open(H+"/result_reddy.json","w"),indent=1)
