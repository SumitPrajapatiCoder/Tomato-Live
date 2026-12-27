"""Verify V3 against the running local API using your administrator account.
Read-only: does not create orders or accounts.
"""
from getpass import getpass
import httpx
from app.config.settings import settings

def main():
    if not settings.local_environment:
        raise SystemExit("Local development only.")
    email=input("Administrator email: ").strip()
    password=getpass("Administrator password: ")
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=20) as client:
        login=client.post("/api/auth/login",json={"email":email,"password":password})
        del password
        if login.status_code!=200 or login.json()["user"]["role"]!="admin":
            raise SystemExit("Admin login failed. Check account credentials.")
        headers={"Authorization":"Bearer "+login.json()["token"]}
        def get(path,params=None):
            response=client.get(path,headers=headers,params=params)
            response.raise_for_status()
            return response.json()
        summary=get("/api/admin/summary")
        assert all(key in summary["users"] for key in ("customer","restaurant","rider","admin"))
        assert client.get("/api/admin/summary").status_code==401
        print("PASS: authenticated admin dashboard; unauthenticated requests denied")
        for role in ("customer","rider","restaurant"):
            page=get("/api/admin/users",{"role":role,"limit":20})
            for account in page["users"]:
                assert account["role"]==role and "password_hash" not in account
                detail=get("/api/admin/users/"+account["id"])
                assert detail["user"]["id"]==account["id"] and "password_hash" not in detail["user"]
            print("PASS:",role,"directory —",page["total"],"accounts")
        print("Admin database verification completed.")

if __name__=="__main__":
    main()
