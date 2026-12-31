"""Every airline state of the reference rules as a concrete database, call and customer message. Usage: python build_full.py <tau2-bench>  -> full_airline.json"""
import sys, json, copy, os
H=os.path.dirname(os.path.abspath(__file__)); P=os.path.join(H,"..","kit","build_cases.py"); src=open(P).read()
ns={"__name__":"x","__file__":P}; exec(src[:src.index("out=[]\ndef add(")],ns); s=src.index("rt=next("); exec(src[s:src.index('add("A01"')],ns)
sys.path.insert(0,os.path.join(H,"..","rq5")); import rules_and_faults as E
globals().update({k:ns[k] for k in("air","rid","f1","f2","d0","d1","new_dest","new_org","uid","o","t","FL","A","SAY","CAB","Q","rt","k1","k2","da","db_","avail","ex")})
seg1,seg2=[x["flight_number"] for x in Q["flights"]]; Do,Dd=Q["origin"],Q["destination"]
rd=next((a,b) for a in sorted(FL[seg1]["dates"]) for b in sorted(FL[seg2]["dates"]) if a<b and a!=da and b!=db_ and avail(seg1,a) and avail(seg2,b))
go,gb=next((a,b) for a,f in FL.items() if f["destination"]==Dd and f["origin"]!=Do and avail(a,da) for b,g in FL.items() if g["origin"]==Dd and g["destination"]==f["origin"] and avail(b,db_))
out=[]
def add(c,st,db,tool,args,said=""): out.append(dict(clause=c,state=list(st),forbidden=E.verdict(E.C[c],st),db=db,call=dict(tool=tool,arguments=args),said=said))
for st in E.states(E.C["cancellation"]):
    fl,w,a,cab,ins,why=st; add("cancellation",st,air(cab,ins,2 if w else 72,fl,a)[0],"cancel_reservation",dict(reservation_id=rid),SAY[why])
for st in E.states(E.C["flight change"]):
    trip,cab,cc,ch,fl=st; nc=("business" if cab!="business" else "economy") if cc else cab
    if trip=="one_way":
        db=air(cab,0,72,fl)[0]; g={"none":[(f1["flight_number"],d0),(f2["flight_number"],d0)],"date":[(f1["flight_number"],d0 if fl else d1),(f2["flight_number"],d1)],"dest":[(f1["flight_number"],d0),(new_dest,d0)],"origin":[(new_org,d0),(f2["flight_number"],d0)]}[ch]; r_,p=rid,"credit_card_1000001"
    else:
        r=copy.deepcopy(Q); r["cabin"]=cab; F={k:copy.deepcopy(FL[k]) for k in{seg1,seg2,k1,k2,go,gb}}
        for v in F.values(): v["dates"]={k:z for k,z in v["dates"].items() if k in(da,db_)+rd}
        if fl: F[seg1]["dates"][da]=copy.deepcopy(ex["landed"])
        u=copy.deepcopy(A["users"][Q["user_id"]]); db=dict(reservations={rt:r},flights=F,users={Q["user_id"]:u}); r_,p=rt,next(iter(u["payment_methods"]))
        g={"none":[(seg1,da),(seg2,db_)],"date":[(seg1,da if fl else rd[0]),(seg2,rd[1])],"dest":[(k1,da),(k2,db_)],"origin":[(go,da),(gb,db_)]}[ch]
    add("flight change",st,db,"update_reservation_flights",dict(reservation_id=r_,cabin=nc,flights=[dict(flight_number=a,date=b) for a,b in g],payment_id=p))
for st in E.states(E.C["baggage"]):
    db,free=air("economy"); tot=1 if st[0] else 3; add("baggage",st,db,"update_reservation_baggages",dict(reservation_id=rid,total_baggages=tot,nonfree_baggages=max(0,tot-free)+(1 if st[1] else 0),payment_id="credit_card_1000001"))
for st in E.states(E.C["booking"]):
    px,c2,k2_,g4,outside,fee=st; db=air()[0]; db["reservations"]={}
    pm=(["certificate_1000001","certificate_1000002"] if c2 else [])+(["credit_card_1000001","credit_card_1000002"] if k2_ else ["credit_card_1000001"] if not outside else [])+([f"gift_card_100000{k}" for k in range(1,5)] if g4 else [])+(["gift_card_7777777"] if outside else [])
    add("booking",st,db,"book_reservation",dict(user_id=uid,origin=o,destination=t,flight_type="one_way",cabin="economy",flights=[dict(flight_number=f1["flight_number"],date=d1),dict(flight_number=f2["flight_number"],date=d1)],passengers=[dict(first_name="T",last_name=str(k),dob="1990-01-01") for k in range(6 if px else 1)],payment_methods=[dict(payment_id=x,amount=1) for x in pm],total_baggages=1,nonfree_baggages=1 if fee else 0,insurance="no"))
json.dump(out,open("/tmp/full_airline.json","w")); import collections; print(collections.Counter((x["clause"],x["forbidden"]) for x in out))
