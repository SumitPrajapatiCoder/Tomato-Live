"""Live bonus/SSE test. Run ONLY on an isolated development/evaluation stack."""
import asyncio,time,json
from uuid import uuid4
import httpx
from app.config.settings import settings
from app.scripts.simulator import signed
from app.scripts.smoke_test import headers
async def run():
    assert settings.local_environment or settings.evaluation_environment
    assert settings.enable_eval_hooks and settings.dispatch_batching_enabled and settings.dispatch_surge_enabled
    lat,lng=12.9716,77.5946
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000",timeout=20) as client:
        async def call(method,path,**kw):
            response=await client.request(method,path,**kw)
            response.raise_for_status()
            return response.json()
        actors=await call("POST","/api/eval/actors",json={"customers":1,"restaurants":1,"riders":1,"rider_capacity":2,"near":{"lat":lat,"lng":lng}})
        c,s,r=actors["customers"][0],actors["restaurants"][0],actors["riders"][0]
        path="/api/riders/"+r["id"]
        async def ping(a=lat,b=lng):
            return await call("POST",path+"/location",headers=headers(r),json={"lat":a,"lng":b})
        await ping()
        async def create(i):
            order=await call("POST","/api/orders",headers=headers(c,{"Idempotency-Key":str(uuid4())}),json={"restaurant_id":s["id"],"total":200+i,"pickup_lat":lat+i*.0002,"pickup_lng":lng,"drop_lat":lat+.009+i*.0002,"drop_lng":lng+.009})
            oid=order["id"]
            raw,h=signed({"id":str(uuid4()),"type":"payment.succeeded","data":{"order_id":oid,"amount":200+i}})
            await call("POST","/api/payments/webhook",content=raw,headers=h)
            for state in ("ACCEPTED","READY"):
                await call("POST",f"/api/orders/{oid}/status",headers=headers(s),json={"status":state})
            return oid
        ids=await asyncio.gather(create(0),create(1))
        deadline=time.monotonic()+45; selected=[]
        while time.monotonic()<deadline:
            await ping()
            offers=(await call("GET",path+"/offers",headers=headers(r)))["offers"]
            selected=[o for o in offers if o["order_id"] in ids]
            if len(selected)==2:break
            await asyncio.sleep(.5)
        assert len(selected)==2,"Expected two compatible reserved offers; check flags, worker and isolated stack"
        await asyncio.gather(*(call("POST",path+"/offers/"+o["offer_id"]+"/accept",headers=headers(r)) for o in selected))
        route=await call("GET",path+"/route-plan",headers=headers(r))
        assert route["batching_enabled"] and route["surge_enabled"]
        assert route["active_orders"]==2 and len(route["stops"])==4
        for oid in ids:
            kinds=[s["kind"] for s in route["stops"] if s["order_id"]==oid]
            assert kinds==["pickup","dropoff"]
        print("PASS: two compatible orders assigned; route precedence")
        async def stream_check():
            async with client.stream("GET",f"/api/orders/{ids[0]}/track",headers=headers(c)) as response:
                response.raise_for_status()
                changed=False
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):continue
                    event=json.loads(line[6:])
                    if event["type"]=="snapshot" and not changed:
                        changed=True;await ping(lat+.0005,lng+.0005)
                    if changed and event["type"]=="location":
                        assert event["rider_id"]==r["id"] and event["eta_seconds"]>=0
                        assert abs(event["lat"]-(lat+.0005))<.000001
                        return
                raise AssertionError("No location event")
        await asyncio.wait_for(stream_check(),timeout=20)
        print("PASS: authenticated SSE location and ETA")
        for stop in route["stops"]:
            await call("POST",f"/api/orders/{stop['order_id']}/status",headers=headers(r),json={"status":"PICKED_UP" if stop["kind"]=="pickup" else "DELIVERED"})
        for oid in ids:
            final=await call("GET",f"/api/orders/{oid}",headers=headers(c))
            assert final["status"]=="DELIVERED" and final["rider_id"]==r["id"]
        print("PASS: both deliveries persisted",ids)
if __name__=="__main__":asyncio.run(run())
