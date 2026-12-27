"""Local admin and catalog permissions check using real DB/API. Creates test actors and menu rows."""
import asyncio
from getpass import getpass
import httpx
from app.config.settings import settings
from app.scripts.smoke_test import headers
from uuid import uuid4
async def run(email,password):
    if not settings.local_environment or not settings.enable_eval_hooks:
        raise RuntimeError("Local evaluation hooks required")
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000",timeout=20) as c:
        async def call(method,path,**kw):
            r=await c.request(method,path,**kw);r.raise_for_status();return r.json()
        admin=await call("POST","/api/auth/login",json={"email":email,"password":password})
        assert admin["user"]["role"]=="admin"
        actors=await call("POST","/api/eval/actors",json={"customers":1,"restaurants":1,"riders":1,"near":{"lat":19.076,"lng":72.8777}})
        for actor in (actors["customers"][0],actors["restaurants"][0],actors["riders"][0]):
            path="/api/admin/users/"+actor["id"]+"/state"
            assert (await c.post(path,headers=headers(actor),json={"action":"block","reason":"Unauthorized test"})).status_code==403
            assert (await call("POST",path,headers=headers(admin),json={"action":"block","reason":"V5 smoke test"}))["account_state"]=="BLOCKED"
            assert (await c.get("/api/dashboard/summary",headers=headers(actor))).status_code==403
            assert (await call("POST",path,headers=headers(admin),json={"action":"unlock","reason":"V5 smoke test"}))["account_state"]=="ACTIVE"
            assert (await c.get("/api/dashboard/summary",headers=headers(actor))).status_code==401
            assert (await call("POST",path,headers=headers(admin),json={"action":"delete","reason":"V5 smoke cleanup"}))["account_state"]=="DELETED"
            assert (await c.post(path,headers=headers(admin),json={"action":"unlock","reason":"V5 smoke test"})).status_code==409
        print("PASS: block, unlock, token revocation and soft delete for all three roles")
        actors=await call("POST","/api/eval/actors",json={"customers":1,"restaurants":1,"riders":0,"near":{"lat":19.076,"lng":72.8777}})
        shop=actors["restaurants"][0];customer=actors["customers"][0]
        await call("PUT","/api/restaurant/shop",headers=headers(shop),json={"pickup_address":"Smoke test location","pickup_lat":19.076,"pickup_lng":72.8777})
        cat="Test Category "+uuid4().hex[:6]
        await call("POST","/api/restaurant/categories",headers=headers(shop),json={"name":cat})
        dish=await call("POST","/api/restaurant/menu",headers=headers(shop),json={"name":"Test Dish","category":cat,"price":"50.00","available":True})
        assert any(i["id"]==dish["id"] for i in (await call("GET","/api/catalog",headers=headers(customer),params={"category":cat}))["items"])
        assert (await c.delete("/api/restaurant/menu/"+dish["id"],headers=headers(customer))).status_code==403
        await call("DELETE","/api/restaurant/menu/"+dish["id"],headers=headers(shop))
        assert not (await call("GET","/api/catalog",headers=headers(customer),params={"category":cat}))["items"]
        print("PASS: custom category, publish, access restriction and menu deletion")
        print("V5 ops smoke complete; test accounts retained.")
if __name__=="__main__":
    asyncio.run(run(input("Admin email: ").strip(),getpass("Admin password: ")))
