from datetime import datetime,timedelta,timezone
import hashlib,hmac,time
from uuid import uuid4
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import issue_token,decode_token,verify_webhook,Actor
from app.core.errors import AppError
from app.config.settings import settings,Settings
from app.schemas.order_schema import CreateOrderReq
from app.services.order_service import request_digest,validate_transition
from app.services import order_service

def test_expected_routes():
    paths=app.openapi()["paths"]
    required={"/api/orders":{"get","post"},"/api/orders/{order_id}":{"get"},
              "/api/orders/{order_id}/status":{"post"},"/api/orders/{order_id}/track":{"get"},
              "/api/riders/{rider_id}/location":{"post"},"/api/riders/{rider_id}/offers":{"get"},
              "/api/riders/{rider_id}/offers/{offer_id}/accept":{"post"},"/api/payments/webhook":{"post"},
              "/api/eval/actors":{"post"},"/api/support/ask":{"post"},"/api/health":{"get"}}
    for path,methods in required.items():
        assert methods.issubset(paths[path])

def test_jwt_round_trip():
    uid=uuid4()
    assert decode_token(issue_token(uid,"rider"))==Actor(uid,"rider")

def test_bad_token():
    with pytest.raises(AppError) as exc:
        decode_token("not-a-token")
    assert exc.value.status_code==401

def test_webhook_signature():
    body=b'{"type":"payment.succeeded"}'
    ts=int(time.time())
    sig=hmac.new(settings.webhook_secret.encode(),str(ts).encode()+b"."+body,hashlib.sha256).hexdigest()
    verify_webhook(body,f"t={ts},v1={sig}")
    with pytest.raises(AppError):
        verify_webhook(body+b" ",f"t={ts},v1={sig}")

def test_ownership_and_payment_transition():
    rid=uuid4()
    row={"status":"PLACED","restaurant_id":rid,"customer_id":uuid4(),"rider_id":None,"payment_status":"PENDING"}
    with pytest.raises(AppError) as exc:
        validate_transition(row,Actor(rid,"restaurant"),"ACCEPTED")
    assert exc.value.code=="PAYMENT_REQUIRED"
    row["payment_status"]="PAID"
    validate_transition(row,Actor(rid,"restaurant"),"ACCEPTED")
    with pytest.raises(AppError) as exc:
        validate_transition(row,Actor(uuid4(),"restaurant"),"ACCEPTED")
    assert exc.value.status_code==403

def test_digest_normalizes_money():
    req={"restaurant_id":uuid4(),"pickup_lat":19,"pickup_lng":72,"drop_lat":19.1,"drop_lng":72.1}
    assert request_digest(CreateOrderReq(total="10",**req))==request_digest(CreateOrderReq(total="10.00",**req))
    assert request_digest(CreateOrderReq(total="11",**req))!=request_digest(CreateOrderReq(total="10",**req))

def test_invalid_coordinates():
    with pytest.raises(ValueError):
        CreateOrderReq(restaurant_id=uuid4(),total=1,pickup_lat=100,pickup_lng=72,drop_lat=19,drop_lng=72)

def test_api_missing_auth_and_validation():
    client=TestClient(app)
    resp=client.get(f"/api/orders/{uuid4()}")
    assert resp.status_code==401
    assert resp.json()["error"]["code"]=="UNAUTHORIZED"
    resp=client.post("/api/orders",json={},headers={"Authorization":"Bearer "+issue_token(uuid4(),"customer")})
    assert resp.status_code==422

def test_create_contract_mocked_service(monkeypatch):
    uid=uuid4()
    result={"id":str(uuid4()),"status":"PLACED","total":250.0}
    async def fake_create(req,actor,key):
        assert actor.id==uid
        assert key=="demo"
        assert req.total==Decimal("250")
        return 201,result
    monkeypatch.setattr(order_service,"create",fake_create)
    client=TestClient(app)
    response=client.post("/api/orders",json={"restaurant_id":str(uuid4()),"total":250,"pickup_lat":19,"pickup_lng":72,"drop_lat":19.1,"drop_lng":72.1},
                         headers={"Authorization":"Bearer "+issue_token(uid,"customer"),"Idempotency-Key":"demo"})
    assert response.status_code==201
    assert response.json()==result
    assert "x-request-id" in response.headers

def test_production_rejects_dev_defaults():
    with pytest.raises(ValueError):
        Settings(app_env="production",enable_eval_hooks=True)

# Contract-only unit tests intentionally do not start the external database.
# V5 authorization integration tests use real accounts instead.
@pytest.fixture(autouse=True)
def mock_account_state_lookup(monkeypatch):
    from app.middleware import auth
    async def active(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",active)
