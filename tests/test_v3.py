from uuid import uuid4
from datetime import datetime,timezone
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import Actor,issue_token
from app.core.errors import AppError
from app.services import admin_service,workspace_service

def auth(role):
    return {"Authorization":"Bearer "+issue_token(uuid4(),role)}

def test_admin_protected():
    client=TestClient(app)
    for path in ["/api/admin/summary","/api/admin/users?role=customer",f"/api/admin/users/{uuid4()}"]:
        assert client.get(path).status_code==401
        for role in ("customer","restaurant","rider"):
            assert client.get(path,headers=auth(role)).status_code==403

def test_wrong_roles_block_workspace():
    client=TestClient(app)
    assert client.get("/api/restaurant/queue",headers=auth("customer")).status_code==403
    assert client.get("/api/rider/jobs",headers=auth("restaurant")).status_code==403

def test_real_admin_role_required():
    import asyncio
    conn=AsyncMock()
    conn.fetchval.return_value="customer"
    with pytest.raises(AppError) as exc:
        asyncio.run(admin_service.ensure_admin(conn,Actor(uuid4(),"admin")))
    assert exc.value.status_code==403

def test_admin_serialization_never_includes_hash():
    uid=uuid4()
    row={"id":uid,"role":"rider","display_name":"Delivery rider","email":"rider@example.test","capacity":2,
         "created_at":datetime.now(timezone.utc),"password_hash":"secret",
         "total_orders":4,"active_orders":1,"delivered_orders":3,"paid_orders":4}
    user=admin_service.account_json(row,online=True)
    assert user["online"] is True and user["capacity"]==2 and user["active_orders"]==1
    assert "password_hash" not in user and "token" not in user

def test_admin_list_contract(monkeypatch):
    async def fake(actor,role,search,limit,offset):
        assert actor.role=="admin" and role=="restaurant"
        assert search=="kitchen" and limit==20 and offset==0
        return {"users":[],"total":0,"limit":limit,"offset":offset}
    monkeypatch.setattr(admin_service,"users",fake)
    response=TestClient(app).get("/api/admin/users?role=restaurant&search=kitchen",headers=auth("admin"))
    assert response.status_code==200 and response.json()["total"]==0

def test_restaurant_queue_contract(monkeypatch):
    async def fake(actor,limit,offset):
        assert actor.role=="restaurant" and limit==100
        return {"orders":[],"limit":limit,"offset":offset}
    monkeypatch.setattr(workspace_service,"restaurant_queue",fake)
    assert TestClient(app).get("/api/restaurant/queue",headers=auth("restaurant")).status_code==200

def test_rider_jobs_contract(monkeypatch):
    async def fake(actor,limit,offset):
        assert actor.role=="rider"
        return {"orders":[],"limit":limit,"offset":offset}
    monkeypatch.setattr(workspace_service,"rider_jobs",fake)
    assert TestClient(app).get("/api/rider/jobs",headers=auth("rider")).status_code==200

def test_admin_endpoints_in_openapi():
    paths=app.openapi()["paths"]
    for path in ("/api/admin/summary","/api/admin/users","/api/admin/users/{user_id}","/api/restaurant/queue","/api/rider/jobs"):
        assert "get" in paths[path]

# Contract-only unit tests intentionally do not start the external database.
# V5 authorization integration tests use real accounts instead.
@pytest.fixture(autouse=True)
def mock_account_state_lookup(monkeypatch):
    from app.middleware import auth
    async def active(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",active)
