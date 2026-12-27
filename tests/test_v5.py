import asyncio
from uuid import uuid4
from datetime import datetime,timezone
from unittest.mock import AsyncMock,MagicMock
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.errors import AppError
from app.core.security import Actor,issue_token,decode_token
from app.middleware import auth
from app.services import ops_service as ops,dispatch_service as dispatch,support_service as support,support_router
from app.schemas.ops_schema import ReviewReq,CategoryReq,AccountAction
from app.schemas.catalog_schema import MenuReq
from app.config.settings import Settings
def test_version_token():
    uid=uuid4()
    assert decode_token(issue_token(uid,"rider",version=8)).version==8
    assert decode_token(issue_token(uid,"rider")).id==uid
def test_database_auth_blocks_and_revokes(monkeypatch):
    conn=AsyncMock()
    context=AsyncMock();context.__aenter__.return_value=conn
    monkeypatch.setattr(auth,"get_db",lambda:SimpleNamespace(acquire=lambda:context))
    actor=Actor(uuid4(),"customer")
    conn.fetchrow.return_value={"role":"customer","account_state":"BLOCKED","token_version":1}
    with pytest.raises(AppError) as e:asyncio.run(auth.validate_actor(actor))
    assert e.value.code=="ACCOUNT_DISABLED"
    conn.fetchrow.return_value={"role":"customer","account_state":"ACTIVE","token_version":2}
    with pytest.raises(AppError) as e:asyncio.run(auth.validate_actor(actor))
    assert e.value.code=="TOKEN_REVOKED"
    conn.fetchrow.return_value={"role":"customer","account_state":"ACTIVE","token_version":0}
    assert asyncio.run(auth.validate_actor(actor))==actor
def test_state_rules():
    assert ops.next_state("ACTIVE","block")=="BLOCKED"
    assert ops.next_state("BLOCKED","unlock")=="ACTIVE"
    assert ops.next_state("BLOCKED","delete")=="DELETED"
    with pytest.raises(AppError):ops.next_state("DELETED","unlock")
def test_active_order_protects_moderation(monkeypatch):
    conn=AsyncMock();context=AsyncMock();context.__aenter__.return_value=conn
    tx=AsyncMock();conn.transaction=MagicMock(return_value=tx)
    monkeypatch.setattr(ops,"get_db",lambda:SimpleNamespace(acquire=lambda:context))
    monkeypatch.setattr(ops.users,"lock_active_accounts",AsyncMock())
    uid=uuid4();monkeypatch.setattr(ops.repo,"lock_account",AsyncMock(return_value={"id":uid,"role":"rider","account_state":"ACTIVE"}))
    monkeypatch.setattr(ops.repo,"active_orders",AsyncMock(return_value=1))
    with pytest.raises(AppError) as e:asyncio.run(ops.moderate(Actor(uuid4(),"admin"),uid,AccountAction(action="block",reason="Test reason")))
    assert e.value.code=="ACTIVE_ORDERS"
def test_dynamic_category_and_review_validation():
    assert MenuReq(name="Dosa",category="South Indian",price="90").category=="South Indian"
    assert CategoryReq(name="  South Indian ").name=="South Indian"
    with pytest.raises(ValueError):ReviewReq(restaurant_rating=0)
    with pytest.raises(ValueError):ReviewReq(restaurant_rating=5,rider_rating=6)
def test_new_role_guards(monkeypatch):
    async def fake(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",fake)
    h=lambda role:{"Authorization":"Bearer "+issue_token(uuid4(),role)}
    c=TestClient(app)
    assert c.post(f"/api/admin/users/{uuid4()}/state",headers=h("customer"),json={"action":"block","reason":"Test block"}).status_code==403
    assert c.delete(f"/api/restaurant/menu/{uuid4()}",headers=h("rider")).status_code==403
    assert c.post(f"/api/orders/{uuid4()}/review",headers=h("restaurant"),json={"restaurant_rating":5}).status_code==403
def test_eval_deployment_config():
    s=Settings(app_env="evaluation",jwt_secret="x"*40,webhook_secret="whsec_aiopen_r2_test",enable_eval_hooks=True,allow_public_tracking=False)
    assert s.evaluation_environment
    with pytest.raises(ValueError):Settings(app_env="production",jwt_secret="x"*40,webhook_secret="whsec_aiopen_r2_test",enable_eval_hooks=True,allow_public_tracking=False)
def test_dispatch_rotates_after_expiration():
    a,b,c=uuid4(),uuid4(),uuid4()
    assert dispatch.candidate_order([a,b,c],{a:datetime.now(timezone.utc)})==[b,c,a]
def test_grounding_and_tool_fallback(monkeypatch):
    monkeypatch.setattr(support_router.settings,"support_ai_enabled",False)
    tool,mode=asyncio.run(support_router.choose_tool("Why is it late?"))
    assert tool=="explain_delay" and mode=="local_tool"
    snap={"status":"READY","delay_reason":"NO_RIDER_AVAILABLE","eta_seconds":240}
    ans=support.grounded_answer(snap,tool)
    assert "No rider is assigned" in ans and "4 min" in ans
def test_openapi_new_and_exact_contract():
    paths=app.openapi()["paths"]
    for p,method in (("/api/admin/users/{user_id}/state","post"),("/api/restaurant/categories","post"),("/api/restaurant/menu/{item_id}","delete"),("/api/orders/{order_id}/review","post"),("/api/catalog/categories","get"),("/api/eval/actors","post"),("/api/orders/{order_id}/track","get"),("/api/payments/webhook","post")):
        assert method in paths[p]
