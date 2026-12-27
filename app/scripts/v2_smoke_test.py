"""Runs against the local live API. Creates real accounts and a test order."""
import asyncio
from uuid import uuid4
import httpx
from app.config.settings import settings

async def run():
    if not settings.local_environment:
        raise RuntimeError("Local development only")
    password="v2test-"+str(uuid4())
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000",timeout=20) as client:
        async def check(method,path,**kw):
            res=await client.request(method,path,**kw)
            if res.is_error: raise RuntimeError(f"{method} {path}: {res.status_code} {res.text}")
            return res.json()
        async def signup(role):
            email=role+"-"+uuid4().hex[:10]+"@example.test"
            result=await check("POST","/api/auth/register",json={"name":"V2 Test "+role,"email":email,"password":password,"role":role})
            return email,result
        email,customer=await signup("customer")
        _,restaurant=await signup("restaurant")
        login=await check("POST","/api/auth/login",json={"email":email,"password":password})
        assert login["user"]["id"]==customer["user"]["id"]
        h={"Authorization":"Bearer "+login["token"]}
        wrong=await client.post("/api/auth/login",json={"email":email,"password":"wrong-password"})
        assert wrong.status_code==401
        profile=await check("GET","/api/auth/me",headers=h)
        assert profile["email"]==email and "password_hash" not in profile
        print("PASS: account registration, login, invalid password rejection, and current profile")
        catalog=await check("GET","/api/restaurants",headers=h)
        assert any(r["id"]==restaurant["user"]["id"] for r in catalog["restaurants"])
        body={"restaurant_id":restaurant["user"]["id"],"total":399.75,"pickup_lat":19.076,"pickup_lng":72.8777,"drop_lat":19.08,"drop_lng":72.88}
        order=await check("POST","/api/orders",json=body,headers={**h,"Idempotency-Key":uuid4().hex})
        found=await check("GET","/api/orders",headers=h)
        assert any(o["id"]==order["id"] and o["total"]==399.75 for o in found["orders"])
        stats=await check("GET","/api/dashboard/summary",headers=h)
        assert stats["counts"]["total"]==1 and stats["counts"]["active"]==1
        print("PASS: DB order listing and scoped dashboard",order["id"])
        other_headers={"Authorization":"Bearer "+restaurant["token"]}
        restaurant_stats=await check("GET","/api/dashboard/summary",headers=other_headers)
        assert restaurant_stats["counts"]["total"]==1
        print("PASS: restaurant-scoped dashboard")
        print("Version 2 smoke test complete; local test accounts remain in DB.")

if __name__=="__main__":
    asyncio.run(run())
