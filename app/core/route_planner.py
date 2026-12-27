"""Small deterministic route planner using great-circle distance, not road routing.
For up to two orders, enumerate every precedence-valid stop sequence.
For larger existing workloads, use nearest-stop greedy fallback (not bonus batching).
"""
from itertools import permutations
from dataclasses import dataclass
from collections import Counter
from math import floor
from app.core.geo import haversine_km,estimate_eta_seconds
@dataclass(frozen=True)
class Stop:
    order_id:str
    kind:str
    lat:float
    lng:float
    @property
    def location(self):return self.lat,self.lng
def distance(a,b):return haversine_km(a[0],a[1],b[0],b[1])
def pickup(row):return row["pickup_lat"],row["pickup_lng"]
def dropoff(row):return row["drop_lat"],row["drop_lng"]
def remaining_stops(orders):
    stops=[]
    for row in orders:
        oid=str(row["id"])
        if row["status"] not in ("READY","PICKED_UP"):continue
        if row["status"]=="READY":stops.append(Stop(oid,"pickup",*pickup(row)))
        stops.append(Stop(oid,"dropoff",*dropoff(row)))
    return stops
def valid_sequence(sequence):
    index={(s.order_id,s.kind):i for i,s in enumerate(sequence)}
    return all(index[(s.order_id,"pickup")]<i for i,s in enumerate(sequence) if s.kind=="dropoff" and (s.order_id,"pickup") in index)
def measure(origin,sequence):
    current=origin;total=0.0;arrivals={};steps=[]
    for stop in sequence:
        total+=distance(current,stop.location);current=stop.location
        if stop.kind=="dropoff":arrivals[stop.order_id]=total
        steps.append({"order_id":stop.order_id,"kind":stop.kind,"lat":stop.lat,"lng":stop.lng,"cumulative_km":round(total,3),"eta_seconds":estimate_eta_seconds(total)})
    return {"distance_km":total,"dropoff_distances":arrivals,"stops":steps}
def sequences(origin,orders):
    pending=remaining_stops(orders)
    if len(pending)<=4:
        for seq in permutations(pending):
            if valid_sequence(seq):yield measure(origin,seq)
    else:
        # Protect against factorial work on pre-existing higher-capacity riders.
        current=origin;sequence=[]
        while pending:
            ready=[s for s in pending if s.kind=="pickup" or not any(p.order_id==s.order_id and p.kind=="pickup" for p in pending)]
            chosen=min(ready,key=lambda s:(distance(current,s.location),s.order_id,s.kind))
            sequence.append(chosen);pending.remove(chosen);current=chosen.location
        yield measure(origin,sequence)
def best_route(origin,orders):
    return min(sequences(origin,orders),key=lambda p:p["distance_km"])
def batch_plan(origin,existing,new,*,pickup_radius,drop_radius,max_extra,min_saving):
    """Compatibility includes tight pickup/drop clusters and per-order detour caps.
    Returns distance saved compared with two independent routes from the same origin.
    """
    if len(existing)!=1:return None
    old=existing[0]
    if old["id"]==new["id"] or old["status"] not in ("READY","PICKED_UP") or new["status"]!="READY":return None
    old_pickup=origin if old["status"]=="PICKED_UP" else pickup(old)
    if distance(old_pickup,pickup(new))>pickup_radius or distance(dropoff(old),dropoff(new))>drop_radius:return None
    alone_old=best_route(origin,[old])["distance_km"]
    alone_new=best_route(origin,[new])["distance_km"]
    eligible=[]
    for plan in sequences(origin,[old,new]):
        arrivals=plan["dropoff_distances"]
        if arrivals[str(old["id"])]>alone_old+max_extra or arrivals[str(new["id"])]>alone_new+max_extra:continue
        saving=alone_old+alone_new-plan["distance_km"]
        if saving+1e-9<min_saving:continue
        eligible.append({**plan,"saving_km":saving})
    return min(eligible,key=lambda p:p["distance_km"]) if eligible else None
def zone(pos,step):
    return floor(pos[0]/step),floor(pos[1]/step)
def zone_supply(positions,step):
    return Counter(zone(p,step) for p in positions.values())
def pressure(key,demand,supply):
    return demand.get(key,0)/max(1,supply.get(key,0))
def surge_penalty(origin,target,demand,supply,*,step,weight,cap):
    src,dst=zone(origin,step),zone(target,step)
    if src==dst:return 0.0
    return min(cap,weight*max(0,pressure(src,demand,supply)-pressure(dst,demand,supply)))
def recommended_route(origin,orders,**limits):
    if len(orders)==2 and limits:
        old,new=sorted(orders,key=lambda r:(r["status"]!="PICKED_UP",str(r["id"])))
        chosen=batch_plan(origin,[old],new,**limits)
        if chosen is not None:return chosen
    return best_route(origin,orders)
def dropoff_etas(origin,orders,**limits):
    return {oid:estimate_eta_seconds(km) for oid,km in recommended_route(origin,orders,**limits)["dropoff_distances"].items()}
