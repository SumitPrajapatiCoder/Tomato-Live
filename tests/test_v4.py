from decimal import Decimal
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.main import app
from app.core.security import Actor,issue_token
from app.core.errors import AppError
from app.schemas.catalog_schema import CheckoutReq,MenuReq
from app.services import catalog_service as s

def auth(role):
    return {"Authorization":"Bearer "+issue_token(uuid4(),role)}
def body():
    return {"restaurant_id":str(uuid4()),"items":[{"item_id":str(uuid4()),"quantity":2}],"expected_total":"199.00",
       "delivery_address":"10 Example Street","drop_lat":19.08,"drop_lng":72.88}
def test_price_is_calculated_on_server():
    req=CheckoutReq.model_validate(body())
    row={"id":req.items[0].item_id,"price":Decimal("99.50"),"available":True}
    lines,total=s.priced_lines(req,[row])
    assert total==Decimal("199.00") and lines[0][1]==2
    with pytest.raises(AppError) as exc:s.priced_lines(req.model_copy(update={"expected_total":Decimal("1.00")}),[row])
    assert exc.value.code=="PRICE_CHANGED"
def test_unavailable_or_wrong_restaurant_items():
    req=CheckoutReq.model_validate(body())
    for rows in ([],[{"id":req.items[0].item_id,"price":Decimal("99.50"),"available":False}]):
        with pytest.raises(AppError) as exc:s.priced_lines(req,rows)
        assert exc.value.code=="ITEM_UNAVAILABLE"
def test_checkout_validates_cart():
    b=body();b["items"].append(b["items"][0])
    with pytest.raises(ValidationError):CheckoutReq.model_validate(b)
    b=body();b["items"][0]["quantity"]=0
    with pytest.raises(ValidationError):CheckoutReq.model_validate(b)
    b=body();b["total"]=1
    with pytest.raises(ValidationError):CheckoutReq.model_validate(b)
def test_idempotency_normalizes_decimal_and_order():
    b=body()
    other={"item_id":str(uuid4()),"quantity":1}
    b["items"].append(other)
    a=CheckoutReq.model_validate(b)
    b["items"].reverse();b["expected_total"]="199"
    assert s.checkout_digest(a)==s.checkout_digest(CheckoutReq.model_validate(b))
    b["items"][0]["quantity"]=3
    assert s.checkout_digest(a)!=s.checkout_digest(CheckoutReq.model_validate(b))
def test_menu_validation():
    with pytest.raises(ValidationError):MenuReq(name="Pizza",category="Pizza",price="0")
    with pytest.raises(ValidationError):MenuReq(name="Pizza",category="Pizza",price="11",image_url="javascript:alert(1)")
def test_role_protection():
    c=TestClient(app)
    for role in ("customer","rider","admin"):
        assert c.get("/api/restaurant/menu",headers=auth(role)).status_code==403
    assert c.get("/api/restaurant/menu").status_code==401
    for role in ("restaurant","rider","admin"):
        assert c.post("/api/checkout",headers=auth(role),json=body()).status_code==403
        assert c.post(f"/api/orders/{uuid4()}/demo-payment",headers=auth(role)).status_code==403
def test_catalog_contract(monkeypatch):
    async def fake(search,category,limit,offset):
        assert search=="pizza" and category=="Pizza" and limit==48 and offset==0
        return {"items":[],"limit":limit,"offset":offset}
    monkeypatch.setattr(s,"list_catalog",fake)
    response=TestClient(app).get("/api/catalog?search=pizza&category=Pizza",headers=auth("customer"))
    assert response.status_code==200 and response.json()["items"]==[]
def test_checkout_contract(monkeypatch):
    async def fake(actor,req,key):
        assert actor.role=="customer" and key=="test-key" and req.expected_total==Decimal("199.00")
        return 201,{"id":str(uuid4()),"status":"PLACED","total":199.0}
    monkeypatch.setattr(s,"checkout",fake)
    response=TestClient(app).post("/api/checkout",headers={**auth("customer"),"Idempotency-Key":"test-key"},json=body())
    assert response.status_code==201 and response.json()["total"]==199.0
def test_demo_payment_disabled_in_production(monkeypatch):
    import asyncio
    monkeypatch.setattr(s.settings,"app_env","production")
    with pytest.raises(AppError) as exc:asyncio.run(s.demo_pay(Actor(uuid4(),"customer"),uuid4()))
    assert exc.value.status_code==404

# Contract-only unit tests intentionally do not start the external database.
# V5 authorization integration tests use real accounts instead.
@pytest.fixture(autouse=True)
def mock_account_state_lookup(monkeypatch):
    from app.middleware import auth
    async def active(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",active)
