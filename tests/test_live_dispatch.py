"""Run only against an explicitly selected isolated running V5 stack.
PowerShell: $env:TOMATO_LIVE_TESTS="1"; python -m pytest tests/test_live_dispatch.py -q
"""
import os,asyncio
from uuid import uuid4
import pytest,httpx
from app.config.settings import settings
from app.scripts.simulator import signed
from app.scripts.smoke_test import headers
pytestmark=pytest.mark.skipif(os.getenv("TOMATO_LIVE_TESTS")!="1",reason="requires live PostgreSQL, Redis, API and worker")
def test_real_accept_race_and_capacity():
    async def run():
        assert settings.local_environment or settings.evaluation_environment
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000",timeout=20) as client:
            async def req(method,path,**kw):
                r=await client.request(method,path,**kw);r.raise_for_status();return r.json()
            a=await req("POST","/api/eval/actors",json={"customers":1,"restaurants":1,"riders":1,"rider_capacity":1,"near":{"lat":19.076,"lng":72.8777}})
            c,s,r=a["customers"][0],a["restaurants"][0],a["riders"][0]
            async def create():
                body={"restaurant_id":s["id"],"total":150,"pickup_lat":19.076,"pickup_lng":72.8777,"drop_lat":19.08,"drop_lng":72.88}
                o=await req("POST","/api/orders",headers=headers(c,{"Idempotency-Key":str(uuid4())}),json=body)
                oid=o["id"]
                raw,h=signed({"id":str(uuid4()),"type":"payment.succeeded","data":{"order_id":oid,"amount":150}})
                await req("POST","/api/payments/webhook",content=raw,headers=h)
                for state in ("ACCEPTED","READY"):await req("POST",f"/api/orders/{oid}/status",headers=headers(s),json={"status":state})
                return oid
            ids=await asyncio.gather(create(),create());path="/api/riders/"+r["id"]
            async def pending():
                for i in range(50):
                    await req("POST",path+"/location",headers=headers(r),json={"lat":19.076,"lng":72.8777})
                    offers=(await req("GET",path+"/offers",headers=headers(r)))["offers"]
                    matches=[o for o in offers if o["order_id"] in ids]
                    if matches:return matches
                    await asyncio.sleep(.5)
                raise AssertionError("No offers — use isolated stack, keep worker running")
            offers=await pending()
            assert len(offers)==1,"Capacity-one rider must have at most one valid pending offer"
            offer=offers[0]
            responses=await asyncio.gather(*(client.post(path+"/offers/"+offer["offer_id"]+"/accept",headers=headers(r)) for _ in range(8)))
            assert sum(x.status_code==200 for x in responses)==1
            assert all(x.status_code in (200,409) for x in responses)
            oid=offer["order_id"]
            for s2 in ("PICKED_UP","DELIVERED"):await req("POST",f"/api/orders/{oid}/status",headers=headers(r),json={"status":s2})
            final=await req("GET",f"/api/orders/{oid}",headers=headers(c));assert final["status"]=="DELIVERED" and final["rider_id"]==r["id"]
            review=await req("POST",f"/api/orders/{oid}/review",headers=headers(c),json={"restaurant_rating":5,"rider_rating":4,"comment":"Live test"})
            assert review["restaurant_rating"]==5
            assert (await client.post(f"/api/orders/{oid}/review",headers=headers(c),json={"restaurant_rating":5})).status_code==409
            remaining=await pending()
            assert len(remaining)==1 and remaining[0]["order_id"]!=oid
            await req("POST",path+"/offers/"+remaining[0]["offer_id"]+"/accept",headers=headers(r))
            for s2 in ("PICKED_UP","DELIVERED"):await req("POST",f"/api/orders/{remaining[0]['order_id']}/status",headers=headers(r),json={"status":s2})
    asyncio.run(run())
