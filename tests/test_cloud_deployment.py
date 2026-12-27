from threading import Event
from unittest.mock import Mock
import pytest
import asyncio
from app.config.settings import Settings
from app.scripts import cloud_start as cloud
from app.scripts import bootstrap_cloud_admin as admin
from app.schemas.auth_schema import RegisterReq

def valid_env():
    return {"APP_ENV":"evaluation","DATABASE_URL":"postgresql://user:password@remote-db/db",
            "REDIS_URL":"redis://remote-cache:6379/0","JWT_SECRET":"a"*40,
            "WEBHOOK_SECRET":"whsec_aiopen_r2_test","ENABLE_EVAL_HOOKS":"true",
            "ALLOW_PUBLIC_TRACKING":"false","CORS_ORIGINS":"https://frontend.example","PORT":"12345"}

def test_cloud_configuration_and_commands():
    port,bootstrap=cloud.validate_cloud_env(valid_env())
    assert port==12345 and not bootstrap
    api,worker=cloud.child_commands(port)
    assert "uvicorn" in api[1] and "12345" in api[1] and "0.0.0.0" in api[1]
    assert worker[1][-1]=="app.worker" and api[1]!=worker[1]

@pytest.mark.parametrize("key,value",[("DATABASE_URL","postgresql://localhost/db"),("REDIS_URL","redis://127.0.0.1/0"),
    ("JWT_SECRET","short"),("ALLOW_PUBLIC_TRACKING","true"),("CORS_ORIGINS","*"),("CORS_ORIGINS","https://frontend.example/"),("APP_ENV","dev"),("PORT","abc")])
def test_reject_unsafe_cloud_configuration(key,value):
    env=valid_env();env[key]=value
    with pytest.raises(ValueError):cloud.validate_cloud_env(env)

def test_bootstrap_credentials_not_passed_to_children():
    env=valid_env();env["BOOTSTRAP_ADMIN_EMAIL"]="admin@example.com"
    with pytest.raises(ValueError):cloud.validate_cloud_env(env)
    env.update(BOOTSTRAP_ADMIN_NAME="Admin",BOOTSTRAP_ADMIN_PASSWORD="test-secret-long")
    assert cloud.validate_cloud_env(env)[1]
    assert not set(cloud.BOOTSTRAP_KEYS)&cloud.clean_env(env).keys()

def test_supervisor_fails_when_worker_exits(monkeypatch):
    api=Mock();worker=Mock()
    api.poll.return_value=None;worker.poll.return_value=1
    api.wait.return_value=0;worker.wait.return_value=1
    monkeypatch.setattr(cloud.subprocess,"Popen",Mock(side_effect=[api,worker]))
    assert cloud.supervise(cloud.child_commands(10000),valid_env(),Event())==1
    api.terminate.assert_called_once();worker.terminate.assert_not_called()

def test_evaluation_ui_demos_opt_in_and_disabled_in_production():
    kwargs=dict(_env_file=None,jwt_secret="x"*40,enable_eval_hooks=True,allow_public_tracking=False,webhook_secret="whsec_aiopen_r2_test")
    assert not Settings(app_env="evaluation",enable_eval_ui_demos=False,**kwargs).ui_demos_enabled
    assert Settings(app_env="evaluation",enable_eval_ui_demos=True,**kwargs).ui_demos_enabled
    assert Settings(app_env="dev",enable_eval_ui_demos=False,**kwargs).ui_demos_enabled
    prod=Settings(_env_file=None,app_env="production",enable_eval_hooks=False,enable_eval_ui_demos=True,
        allow_public_tracking=False,jwt_secret="x"*40,webhook_secret="y"*40)
    assert not prod.ui_demos_enabled

def test_bootstrap_never_promotes_or_resets(monkeypatch):
    req=RegisterReq(name="Admin",email="admin@example.com",password="test-password",role="customer")
    conn=object()
    async def exists_admin(*args):return {"role":"admin","account_state":"ACTIVE"}
    async def exists_customer(*args):return {"role":"customer","account_state":"ACTIVE"}
    async def forbidden_insert(*args):raise AssertionError("existing account must not be written")
    monkeypatch.setattr(admin,"insert_account",forbidden_insert)
    monkeypatch.setattr(admin,"by_email",exists_admin)
    assert asyncio.run(admin.provision(conn,req)) is False
    monkeypatch.setattr(admin,"by_email",exists_customer)
    with pytest.raises(RuntimeError):asyncio.run(admin.provision(conn,req))

def test_bootstrap_creates_admin_with_hash(monkeypatch):
    req=RegisterReq(name="Admin",email="admin@example.com",password="test-password",role="customer")
    async def absent(*args):return None
    async def inserted(conn,uid,account,digest,capacity):
        assert account.role=="admin" and account.email=="admin@example.com"
        assert digest=="hashed" and capacity==1
        return {"role":"admin"}
    monkeypatch.setattr(admin,"by_email",absent)
    monkeypatch.setattr(admin,"hash_password",lambda password:"hashed" if password=="test-password" else None)
    monkeypatch.setattr(admin,"insert_account",inserted)
    assert asyncio.run(admin.provision(object(),req))
