"""Local end-to-end smoke test. Creates real test rows; run only on development data."""
import asyncio
import hashlib
import hmac
import json
import time
from uuid import uuid4
import httpx
from app.config.settings import settings

BASE="http://127.0.0.1:8000"

def headers(actor,extra=None):
    return {"Authorization":"Bearer "+actor["token"],**(extra or {})}

async def checked(client,method,path,**kwargs):
    response=await client.request(method,path,**kwargs)
    if response.is_error:
        raise RuntimeError(f"{method} {path}: HTTP {response.status_code} {response.text}")
    return response.json()

async def smoke():
    if not settings.local_environment or not settings.enable_eval_hooks:
        raise RuntimeError("Smoke test requires local evaluation hooks")
    async with httpx.AsyncClient(base_url=BASE,timeout=15) as client:
        health=await checked(client,"GET","/api/health")
        assert health["status"]=="healthy"
        actors=await checked(client,"POST","/api/eval/actors",json={"riders":1,"restaurants":1,"customers":1,"near":{"lat":19.076,"lng":72.8777}})
        customer,restaurant,rider=actors["customers"][0],actors["restaurants"][0],actors["riders"][0]
        body={"restaurant_id":restaurant["id"],"total":250,"pickup_lat":19.076,"pickup_lng":72.8777,"drop_lat":19.08,"drop_lng":72.88}
        key=str(uuid4())
        request_headers=headers(customer,{"Idempotency-Key":key})
        first,second=await asyncio.gather(*[checked(client,"POST","/api/orders",json=body,headers=request_headers) for _ in range(2)])
        assert first==second and first["status"]=="PLACED"
        oid=first["id"]
        conflict=await client.post("/api/orders",json={**body,"total":251},headers=request_headers)
        assert conflict.status_code==409
        print("PASS: concurrent idempotency and conflicting body",oid)
        event={"id":str(uuid4()),"type":"payment.succeeded","data":{"order_id":oid,"amount":250}}
        raw=json.dumps(event,separators=(",",":")).encode()
        ts=int(time.time())
        sig=hmac.new(settings.webhook_secret.encode(),str(ts).encode()+b"."+raw,hashlib.sha256).hexdigest()
        payment_headers={"Content-Type":"application/json","X-Signature":f"t={ts},v1={sig}"}
        assert (await checked(client,"POST","/api/payments/webhook",content=raw,headers=payment_headers))["status"]=="ok"
        assert (await checked(client,"POST","/api/payments/webhook",content=raw,headers=payment_headers))["status"]=="duplicate_ignored"
        print("PASS: signed payment and replay")
        path="/api/orders/"+oid
        await checked(client,"POST",path+"/status",json={"status":"ACCEPTED"},headers=headers(restaurant))
        await checked(client,"POST","/api/riders/"+rider["id"]+"/location",json={"lat":19.076,"lng":72.8777},headers=headers(rider))
        await checked(client,"POST",path+"/status",json={"status":"READY"},headers=headers(restaurant))
        rider_path="/api/riders/"+rider["id"]+"/offers"
        offer=None
        for _ in range(30):
            result=await checked(client,"GET",rider_path,headers=headers(rider))
            offer=next((o for o in result["offers"] if o["order_id"]==oid),None)
            if offer:
                break
            await asyncio.sleep(1)
        if not offer:
            raise RuntimeError("No offer received in 30 seconds. Verify dispatch worker and Redis.")
        assert (await checked(client,"POST",rider_path+"/"+offer["offer_id"]+"/accept",headers=headers(rider)))["accepted"]
        print("PASS: dispatch offer and rider acceptance")
        await checked(client,"POST",path+"/status",json={"status":"PICKED_UP"},headers=headers(rider))
        await checked(client,"POST",path+"/status",json={"status":"DELIVERED"},headers=headers(rider))
        final=await checked(client,"GET",path,headers=headers(customer))
        assert final["status"]=="DELIVERED" and final["rider_id"]==rider["id"] and final["payment_status"]=="PAID"
        support=await checked(client,"POST","/api/support/ask",json={"order_id":oid,"question":"Where is my order?"},headers=headers(customer))
        assert support["status"]=="DELIVERED" and support["eta_seconds"]==0
        print("PASS: delivered order and support response")
        print("Smoke test complete. Created order:",oid)

if __name__=="__main__":
    asyncio.run(smoke())
