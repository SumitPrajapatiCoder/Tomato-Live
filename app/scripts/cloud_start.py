"""Render free demo: migration, optional bootstrap, separate API and worker processes.
The worker never runs inside an HTTP request. A child exit fails the deployment.
Use the platform's normal sleep/lifecycle; no artificial keep-alive traffic.
"""
import os
import signal
import subprocess
import sys
import time
from threading import Event
from urllib.parse import urlsplit

BOOTSTRAP_KEYS=("BOOTSTRAP_ADMIN_NAME","BOOTSTRAP_ADMIN_EMAIL","BOOTSTRAP_ADMIN_PASSWORD")

def validate_cloud_env(env):
    if env.get("APP_ENV","").lower()!="evaluation":
        raise ValueError("Cloud demo launcher requires APP_ENV=evaluation")
    for key,schemes in (("DATABASE_URL",{"postgres","postgresql"}),("REDIS_URL",{"redis","rediss"})):
        try:
            parsed=urlsplit(env.get(key,""))
            valid=parsed.scheme in schemes and parsed.hostname and parsed.hostname.lower() not in {"localhost","127.0.0.1","::1"}
        except ValueError:
            valid=False
        if not valid:raise ValueError(f"{key} must be a configured remote connection URL")
    if len(env.get("JWT_SECRET",""))<32 or env["JWT_SECRET"].startswith(("local-development","change_me")):
        raise ValueError("Set a strong private JWT_SECRET with at least 32 characters")
    if env.get("WEBHOOK_SECRET")!="whsec_aiopen_r2_test":
        raise ValueError("Evaluation requires the specified mock webhook secret")
    if env.get("ENABLE_EVAL_HOOKS","").lower()!="true" or env.get("ALLOW_PUBLIC_TRACKING","").lower()!="false":
        raise ValueError("Evaluation requires ENABLE_EVAL_HOOKS=true and ALLOW_PUBLIC_TRACKING=false")
    origins=[x.strip() for x in env.get("CORS_ORIGINS","").split(",") if x.strip()]
    if not origins or any(not x.startswith("https://") or "*" in x or not urlsplit(x).hostname or urlsplit(x).path or urlsplit(x).query or urlsplit(x).fragment or urlsplit(x).username for x in origins):
        raise ValueError("Set CORS_ORIGINS to exact HTTPS frontend origin(s), not wildcards")
    try:
        port=int(env.get("PORT","10000"))
        if not 1<=port<=65535:raise ValueError
    except ValueError:raise ValueError("PORT must be a valid TCP port") from None
    supplied=[bool(env.get(k)) for k in BOOTSTRAP_KEYS]
    if any(supplied) and not all(supplied):
        raise ValueError("Set all three BOOTSTRAP_ADMIN variables or remove them all")
    return port,all(supplied)

def clean_env(env):
    return {k:v for k,v in env.items() if k not in BOOTSTRAP_KEYS}

def child_commands(port):
    return (
        ("api",[sys.executable,"-m","uvicorn","app.main:app","--host","0.0.0.0","--port",str(port),"--workers","1"]),
        ("dispatch-worker",[sys.executable,"-m","app.worker"]),
    )

def stop_children(children,grace=8):
    for _,child in children:
        if child.poll() is None:child.terminate()
    deadline=time.monotonic()+grace
    for _,child in children:
        try:child.wait(timeout=max(0,deadline-time.monotonic()))
        except subprocess.TimeoutExpired:child.kill()
    for _,child in children:child.wait()

def one_off(name,cmd,env,stop):
    child=subprocess.Popen(cmd,env=env)
    try:
        while not stop.wait(.25):
            result=child.poll()
            if result is not None:
                if result:raise RuntimeError(f"{name} failed with exit code {result}")
                return
    finally:stop_children([(name,child)])

def supervise(commands,env,stop):
    children=[]
    try:
        for name,cmd in commands:
            if stop.is_set():return 0
            children.append((name,subprocess.Popen(cmd,env=env)))
            print(f"Started {name}",flush=True)
        while not stop.wait(.25):
            for name,child in children:
                code=child.poll()
                if code is not None:
                    print(f"{name} exited ({code}); stopping the service",flush=True)
                    return 1
        return 0
    finally:stop_children(children)

def run():
    env=dict(os.environ)
    try:port,bootstrap=validate_cloud_env(env)
    except ValueError as exc:
        print(f"Deployment configuration error: {exc}",file=sys.stderr)
        return 2
    stop=Event()
    def shutdown(signum,frame):stop.set()
    signal.signal(signal.SIGTERM,shutdown)
    signal.signal(signal.SIGINT,shutdown)
    safe_env=clean_env(env)
    try:
        one_off("migrations",[sys.executable,"-m","app.scripts.migrate"],safe_env,stop)
        if stop.is_set():return 0
        if bootstrap:
            one_off("admin bootstrap",[sys.executable,"-m","app.scripts.bootstrap_cloud_admin"],env,stop)
        if stop.is_set():return 0
        return supervise(child_commands(port),safe_env,stop)
    except (OSError,RuntimeError) as exc:
        print(f"Cloud startup failed: {exc}",file=sys.stderr,flush=True)
        return 1

if __name__=="__main__":raise SystemExit(run())
