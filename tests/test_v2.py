from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from app.main import app
from app.core.passwords import hash_password,verify_password
from app.core.security import issue_token
from app.schemas.auth_schema import RegisterReq
from app.services import account_service
from app.controllers import dashboard_controller

def test_password_roundtrip():
    password="exampleStrongPassword!123"
    encoded=hash_password(password)
    assert password not in encoded
    assert verify_password(password,encoded)
    assert not verify_password("wrongPassword",encoded)
    assert hash_password(password)!=encoded

def test_registration_no_admin():
    with pytest.raises(ValueError):
        RegisterReq(name="New admin",email="admin@example.com",password="exampleStrongPassword",role="admin")

def test_registration_normalizes_email():
    req=RegisterReq(name="  Sumit  ",email="TEST@example.com",password="exampleStrongPassword",role="customer")
    assert req.email=="test@example.com" and req.name=="Sumit"

def test_registration_validation():
    client=TestClient(app)
    response=client.post("/api/auth/register",json={"name":"Test","email":"not-email","password":"short","role":"customer"})
    assert response.status_code==422

def test_register_contract(monkeypatch):
    uid=uuid4()
    async def register(req,ip):
        assert req.email=="new@example.com"
        return {"token":issue_token(uid,"customer"),"user":{"id":str(uid),"name":"New Customer","email":req.email,"role":"customer","capacity":1}}
    monkeypatch.setattr(account_service,"register",register)
    response=TestClient(app).post("/api/auth/register",json={"name":"New Customer","email":"new@example.com","password":"strong-password-123","role":"customer"})
    assert response.status_code==201 and response.json()["user"]["name"]=="New Customer"
    assert "password" not in response.json()["user"]

def test_dashboard_requires_auth():
    assert TestClient(app).get("/api/dashboard/summary").status_code==401

def test_dashboard_contract(monkeypatch):
    uid=uuid4()
    async def fake(actor):
        assert actor.id==uid and actor.role=="customer"
        return {"counts":{"total":3,"active":2,"delivered":1,"cancelled":0,"paid":2},"recent_orders":[]}
    monkeypatch.setattr(dashboard_controller,"summary",fake)
    response=TestClient(app).get("/api/dashboard/summary",headers={"Authorization":"Bearer "+issue_token(uid,"customer")})
    assert response.status_code==200 and response.json()["counts"]["total"]==3

def test_routes():
    paths=app.openapi()["paths"]
    assert "post" in paths["/api/auth/register"] and "post" in paths["/api/auth/login"]
    assert "get" in paths["/api/auth/me"] and "get" in paths["/api/restaurants"]

# Contract-only unit tests intentionally do not start the external database.
# V5 authorization integration tests use real accounts instead.
@pytest.fixture(autouse=True)
def mock_account_state_lookup(monkeypatch):
    from app.middleware import auth
    async def active(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",active)
