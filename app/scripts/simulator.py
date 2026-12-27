"""Live, non-production API load simulator. Creates real test orders and moving riders.
Run against an isolated DB. Example: python -m app.scripts.simulator --orders 300 --riders 100 --timeout 120
"""
import argparse,asyncio,hashlib,hmac,json,random,time
from collections import Counter
from uuid import uuid4
import httpx
from app.config.settings import settings
from app.scripts.smoke_test import headers
def signed(event):
    raw=json.dumps(event,separators=(",",":")).encode()
    ts=int(time.time())
    mac=hmac.new(settings.webhook_secret.encode(),str(ts).encode()+b"."+raw,hashlib.sha256).hexdigest()
    return raw,{"Content-Type":"application/json","X-Signature":f"t={ts},v1={mac}"}
async def simulate(base,n,rider_count,seconds):
    if not (settings.local_environment or settings.evaluation_environment) or not settings.enable_eval_hooks:raise RuntimeError("Simulation restricted to local/evaluation hooks")
    sem=asyncio.Semaphore(32)
    accepted={}
    delivered=set()
    orders={}
    capacities={}
    peak=Counter()
    active=Counter()
    problems=[]
    stop=asyncio.Event()
    start=time.monotonic()
    async with httpx.AsyncClient(base_url=base,timeout=20,limits=httpx.Limits(max_connections=48,max_keepalive_connections=32)) as client:
        async def request(method,path,**kwargs):
            async with sem:
                response=await client.request(method,path,**kwargs)
            return response
        async def call(method,path,**kwargs):
            r=await request(method,path,**kwargs)
            r.raise_for_status()
            return r.json()
        lat,lng=19.076,72.8777
        a=await call("POST","/api/eval/actors",json={"customers":min(n,20),"restaurants":min(n,5),"riders":rider_count,"rider_capacity":2,"near":{"lat":lat,"lng":lng}})
        customers,restaurants,riders=a["customers"],a["restaurants"],a["riders"]
        capacities.update({r["id"]:r["capacity"] for r in riders})
        start=time.monotonic()
        async def prepare(i):
            c=customers[i%len(customers)];shop=restaurants[i%len(restaurants)]
            body={"restaurant_id":shop["id"],"total":199+(i%20),"pickup_lat":lat,"pickup_lng":lng,"drop_lat":lat+.008,"drop_lng":lng+.008}
            o=await call("POST","/api/orders",headers=headers(c,{"Idempotency-Key":str(uuid4())}),json=body)
            oid=o["id"];orders[oid]=c
            raw,h=signed({"id":str(uuid4()),"type":"payment.succeeded","data":{"order_id":oid,"amount":o["total"]}})
            await call("POST","/api/payments/webhook",headers=h,content=raw)
            for status in ("ACCEPTED","READY"):
                await call("POST",f"/api/orders/{oid}/status",headers=headers(shop),json={"status":status})
        async def rider_loop(r):
            rid=r["id"];h=headers(r);path=f"/api/riders/{rid}";last_ping=0.0
            while not stop.is_set() and time.monotonic()-start<seconds:
                try:
                    if time.monotonic()-last_ping>=5:
                        await call("POST",path+"/location",headers=h,json={"lat":lat+random.uniform(-.003,.003),"lng":lng+random.uniform(-.003,.003)})
                        last_ping=time.monotonic()
                    offers=(await call("GET",path+"/offers",headers=h))["offers"]
                    selected=[o for o in offers if o["order_id"] in orders and o["order_id"] not in delivered]
                    # Parallel accept requests, including a duplicate of the first offer.
                    attempts=selected+selected[:1] if selected else []
                    answers=await asyncio.gather(*(request("POST",path+"/offers/"+o["offer_id"]+"/accept",headers=h) for o in attempts))
                    jobs=[]
                    for offer,response in zip(attempts,answers):
                        oid=offer["order_id"]
                        if response.status_code==409:continue
                        response.raise_for_status()
                        if not response.json().get("accepted"):raise RuntimeError("Unexpected accept response")
                        if oid in accepted:problems.append("Double acceptance: "+oid)
                        accepted[oid]=rid
                        active[rid]+=1;peak[rid]=max(peak[rid],active[rid])
                        if active[rid]>capacities[rid]:problems.append("Rider capacity exceeded: "+rid)
                        jobs.append(oid)
                    for oid in jobs:await call("POST",f"/api/orders/{oid}/status",headers=h,json={"status":"PICKED_UP"})
                    if jobs:await asyncio.sleep(1)
                    for oid in jobs:
                        await call("POST",f"/api/orders/{oid}/status",headers=h,json={"status":"DELIVERED"})
                        delivered.add(oid);active[rid]-=1
                    if len(delivered)==n:stop.set();return
                    await asyncio.sleep(.6)
                except Exception as exc:
                    problems.append(f"Rider loop: {type(exc).__name__}: {exc}");return
        loops=[asyncio.create_task(rider_loop(r)) for r in riders]
        try:
            await asyncio.wait_for(asyncio.gather(*(prepare(i) for i in range(n))),timeout=seconds)
            while len(delivered)<n and time.monotonic()-start<seconds and not problems:
                await asyncio.sleep(.5)
        except Exception as exc:problems.append("Order preparation failed: "+str(exc))
        finally:
            stop.set();await asyncio.gather(*loops,return_exceptions=True)
        elapsed=time.monotonic()-start
        # Verify persisted state through the same API; never infer success from attempts.
        async def verify(oid,customer):
            r=await call("GET",f"/api/orders/{oid}",headers=headers(customer))
            if oid in delivered and (r["status"]!="DELIVERED" or r["rider_id"]!=accepted[oid]):problems.append("Persisted order mismatch: "+oid)
        await asyncio.gather(*(verify(k,v) for k,v in orders.items()))
        report={"requested_orders":n,"created":len(orders),"accepted":len(accepted),"delivered":len(delivered),"peak_observed_concurrent_jobs":max(peak.values(),default=0),"elapsed_seconds":round(elapsed,2),"errors":problems[:20],"passed":len(delivered)==n and not problems and elapsed<=seconds}
        print(json.dumps(report,indent=2))
        if not report["passed"]:raise RuntimeError("Load target not achieved; inspect output")
        return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--base",default="http://127.0.0.1:8000");p.add_argument("--orders",type=int,default=200);p.add_argument("--riders",type=int,default=100);p.add_argument("--timeout",type=int,default=120);a=p.parse_args()
    if not (1<=a.orders<=1000 and 1<=a.riders<=100 and a.timeout>=15):p.error("Use 1..1000 orders, 1..100 riders and timeout >=15")
    asyncio.run(simulate(a.base,a.orders,a.riders,a.timeout))
if __name__=="__main__":main()
