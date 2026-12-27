from uuid import uuid4
from datetime import datetime,timezone
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import issue_token
from app.core import route_planner as p
from app.services import bonus_service as s
from app.middleware import auth
from app.config.settings import Settings
def order(a,b,status="READY"):
    return {"id":uuid4(),"status":status,"pickup_lat":a[0],"pickup_lng":a[1],"drop_lat":b[0],"drop_lng":b[1]}
LIMITS={"pickup_radius":1.5,"drop_radius":2.0,"max_extra":1.5,"min_saving":.1}
def test_compatible_batch_has_precedence_saving_and_detour_limits():
    origin=(19.076,72.8777)
    a=order(origin,(19.084,72.886));b=order((19.077,72.878),(19.085,72.887))
    route=p.batch_plan(origin,[a],b,**LIMITS)
    assert route and len(route["stops"])==4 and route["saving_km"]>0
    for row in (a,b):
        oid=str(row["id"]);kinds=[step["kind"] for step in route["stops"] if step["order_id"]==oid]
        assert kinds==["pickup","dropoff"]
        alone=p.best_route(origin,[row])["distance_km"]
        assert route["dropoff_distances"][oid]<=alone+LIMITS["max_extra"]
def test_different_direction_and_far_pickup_rejected():
    origin=(19.076,72.8777)
    a=order(origin,(19.084,72.886))
    b=order(origin,(19.03,72.80))
    c=order((19.14,72.89),(19.084,72.886))
    assert p.batch_plan(origin,[a],b,**LIMITS) is None
    assert p.batch_plan(origin,[a],c,**LIMITS) is None
    assert p.batch_plan(origin,[a,b],c,**LIMITS) is None
def test_picked_up_stops_and_eta():
    origin=(19.076,72.8777)
    a=order(origin,(19.080,72.880),"PICKED_UP")
    b=order(origin,(19.081,72.881))
    route=p.recommended_route(origin,[a,b],**LIMITS)
    assert len(route["stops"])==3
    assert not any(x["order_id"]==str(a["id"]) and x["kind"]=="pickup" for x in route["stops"])
    etas=p.dropoff_etas(origin,[a,b],**LIMITS)
    assert set(etas)=={str(a["id"]),str(b["id"])} and all(v>=0 for v in etas.values())
def test_large_workload_bounded():
    origin=(19.076,72.8777)
    rows=[order(origin,(19.08+i*.001,72.88)) for i in range(20)]
    assert len(p.best_route(origin,rows)["stops"])==40
def test_surge_penalty_is_bounded_and_same_zone_zero():
    source=(19.07,72.87);target=(19.10,72.91);step=.02
    a,b=p.zone(source,step),p.zone(target,step)
    demand={a:12,b:1};supply={a:1,b:3}
    kw=dict(step=step,weight=.35,cap=1.2)
    assert p.surge_penalty(source,target,demand,supply,**kw)==1.2
    assert p.surge_penalty(source,source,demand,supply,**kw)==0
    assert p.surge_penalty(target,source,demand,supply,**kw)==0
def test_bonus_flags_default_off(monkeypatch):
    monkeypatch.delenv("DISPATCH_BATCHING_ENABLED",raising=False);monkeypatch.delenv("DISPATCH_SURGE_ENABLED",raising=False)
    cfg=Settings(_env_file=None)
    assert not cfg.dispatch_batching_enabled and not cfg.dispatch_surge_enabled
    monkeypatch.setattr(s.settings,"dispatch_batching_enabled",False)
    assert s.capacity_limit({"capacity":4})==4
    monkeypatch.setattr(s.settings,"dispatch_batching_enabled",True)
    assert s.capacity_limit({"capacity":4})==2
    assert s.capacity_limit({"capacity":1})==1
def test_rank_retries_and_incompatible_filter(monkeypatch):
    monkeypatch.setattr(s.settings,"dispatch_batching_enabled",True)
    monkeypatch.setattr(s.settings,"dispatch_surge_enabled",False)
    origin=(19.076,72.8777)
    new=order(origin,(19.084,72.886));bad=order(origin,(19.00,73.00))
    a,b,c=uuid4(),uuid4(),uuid4()
    ranked=s.rank([a,b,c],{b:datetime.now(timezone.utc)},{a:origin,b:origin,c:origin},{a:[bad]}, {},new)
    assert ranked==[c,b]
def test_route_and_admin_roles(monkeypatch):
    async def fake(actor):return actor
    monkeypatch.setattr(auth,"validate_actor",fake)
    c=TestClient(app)
    h={"Authorization":"Bearer "+issue_token(uuid4(),"customer")}
    assert c.get("/api/admin/dispatch/zones",headers=h).status_code==403
    assert c.get(f"/api/riders/{uuid4()}/route-plan",headers=h).status_code==403
    assert "/api/riders/{rider_id}/offers" in app.openapi()["paths"]
