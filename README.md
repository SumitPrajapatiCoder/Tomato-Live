# Tomato Live — Order dispatch and live tracking

FastAPI / PostgreSQL / Redis / React. Four JWT roles: customer, restaurant,
rider and administrator. Backend evaluation and optional role-specific UI.

## Run locally (fresh checkout)

1. Install Python 3.11, Node 22, PostgreSQL and Redis.
2. Create a development PostgreSQL database and user; start Redis.
3. From the repository root (PowerShell):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Edit the new .env to match **your development** database and Redis credentials.
Do not replace an existing working .env. Apply migrations and optionally create
a local administrator:

```powershell
python -m app.scripts.migrate
python -m app.scripts.create_admin
```

Start in separate terminals (activate .venv for each Python process):

```powershell
uvicorn app.main:app --reload --port 8000
```

```powershell
python -m app.worker
```

```powershell
cd frontend
npm ci
npm run dev
```

API /docs; health /api/health; React localhost:5173.
Test: `python -m pytest -q`. Live race test is opt-in, needs an isolated running stack.

## Hosted evaluation

Follow [DEPLOYMENT_RENDER.md](DEPLOYMENT_RENDER.md). The zero-budget Render demo
uses one free Web Service with a supervisor for two independent processes,
managed PostgreSQL and Key Value, and a free Static Site. Free instance sleep,
expiration and memory limits apply. It is not an always-on production service.
Neither a public repo nor a cloud deployment is created automatically.

## Roles and operations

Customer: browse catalog, checkout, payments, tracking, feedback, grounded
order support. Restaurant: categories, dishes, pickup location, accept and
ready paid orders. Rider: location pings, offers, accept, pickup and deliver.
Administrator: customer/restaurant/rider directory, account block/unlock and
soft deletion, audit trail, feedback and dispatch diagnostics. Public
registration cannot create administrator accounts.

## Required contract
- POST /api/orders with Idempotency-Key retains body and response contract; replay same request; 409 if changed body. Catalog checkout separately prices items from DB.
- POST /api/orders/{order_id}/status; GET /api/orders/{order_id}; GET /api/orders/{order_id}/track (SSE bearer authentication; periodic snapshot + pubsub).
- POST /api/riders/{rider_id}/location; GET /api/riders/{rider_id}/offers; POST /api/riders/{rider_id}/offers/{offer_id}/accept.
- POST /api/eval/actors exact required keys/response retained. Default capacity 2.
- POST /api/payments/webhook raw body HMAC-SHA256 and timestamp; exact event contract. Equal replay is acknowledged as duplicate_ignored with no second side effect; conflicting replay/re-payment rejected.
- POST /api/support/ask accepts order_id and question. Output keeps order_id,status,delay_reason,eta_seconds and adds answer, tool and mode.
- Swagger /docs with bearer authorization.

## Architecture and concurrency walkthrough
Order API writes PostgreSQL in a transaction. When READY, Redis queue receives a hint after commit. Worker scans durable READY rows periodically even if a hint lost. Redis GEO selects distance-sorted candidates and a TTL key (60 seconds) indicates presence. GEO plus TTL are written atomically as a pipeline. Each worker batch is bounded by a semaphore. Presence reads are batched. DB locks order first and rider second. A pending offer uses one capacity slot, not only accepted orders. Candidate row lock with SKIP LOCKED, capacity recheck under row lock, unique pending offer index, assignment and offer accept saved in the same transaction. Acceptance checks online state, current status, valid offer and actual DB wall clock after lock wait. Expired offers rejected, next available rider tried. No unprotected read-then-assignment. Orders have at most one rider column, and reservation count protects capacity across parallel workers. On crashes, durable READY scan retries.
SSE publishes actual status, location, assignment and payment; snapshots reconcile periodically and location events recalculate distance-based ETA. Active tracking sessions recheck JWT expiry/account version/ownership, and disconnect when access revoked. ETA excludes live traffic and uncertain preparation delays; not routing-engine ETA. Delay classes for operations: payment pending, preparing, prolonged preparation, no assigned rider, missing recent rider location, or on track.
Support uses authenticated database/Redis tool data and a deterministic renderer, never free-form generated status. No API key needed for local tool selection. Optional model tool selection enabled only by setting SUPPORT_AI_ENABLED=true, OPENAI_API_KEY and OPENAI_MODEL in .env. This sends the user's question to OpenAI, not automatically supplied order IDs, coordinates, addresses or account data; avoid personal details in free-text. Tool selection cannot change the authorized order. Model unavailable -> local deterministic tool fallback. External model integration requires user-provided API credits; it has not been called without a key.

## Live verification (isolate DB for repeatable results)
    python -m app.scripts.smoke_test
    python -m app.scripts.v5_ops_smoke
    $env:TOMATO_LIVE_TESTS="1"
    python -m pytest tests/test_live_dispatch.py -q
    Remove-Item Env:TOMATO_LIVE_TESTS
    python -m app.scripts.simulator --orders 200 --riders 100 --timeout 120
    python -m app.scripts.simulator --orders 300 --riders 100 --timeout 120
The integration test races eight accept requests for the same offer, checks capacity-one reservation, actual delivered state and review duplicate rejection. The simulator starts 100 rider tasks, movement every five seconds where possible, signed payments, parallel accept and delivery, and verifies persisted order assignment. It outputs measured elapsed time, counts, and failures. It creates test rows: run only on an isolated stack, because existing riders/orders could interfere. Run on actual machine; do not claim the load target before observing it. Manual SSE test: customer tracking page and active rider GPS or manual location test in separate browser profile; verify snapshot updates.

## Local Docker (optional)
Dockerfile and compose.yaml included. Docker Compose creates isolated database/Redis, runs migrations transactionally, starts API and independent worker. Stop Windows API first to free port 8000:
    docker compose up --build
    docker compose exec api python -m app.scripts.smoke_test
    docker compose exec api python -m app.scripts.simulator --orders 300 --riders 100 --timeout 120
To create a local admin: docker compose exec api python -m app.scripts.create_admin
For a public evaluation deployment use APP_ENV=evaluation, ENABLE_EVAL_HOOKS=true, ALLOW_PUBLIC_TRACKING=false, WEBHOOK_SECRET=whsec_aiopen_r2_test and a strong unique JWT_SECRET. Expose only API behind HTTPS; worker+DB+Redis private; evaluation server must be isolated/test data only due public actor and known webhook test-secret. Existing compose binds to localhost by default; deployment network/HTTPS must be configured on host. Production uses APP_ENV=production, strong unique secrets, disables eval hooks and public tracking, no mock payments.


## Optional V6 features

Batching (max two compatible active/reserved orders, or lower rider capacity)
and demand-aware dispatch scoring are configurable, defaulting off so nearest
available dispatch remains the baseline. Bonus scoring does not change menu
prices. Route suggestions and ETA use distance, not actual traffic/navigation.
See [UPGRADE_V6_README.md](UPGRADE_V6_README.md) for dedicated route tests.

## Verification and limits

Automated tests cover original endpoints and deployment configuration. Local
live smoke tests have independently exercised idempotency, signed payment and
replay, order dispatch, account moderation, catalog, capacity race, two-order
assignment and SSE tracking. Hosted verification, GitHub Actions results and
300-order/100-rider throughput must be measured before making claims.
No external paid AI key needed for the local grounded tools. Payment handling
is a test-provider simulation, not a real money gateway. Use only synthetic
data with public evaluation hooks and known test webhook secret.

## Engineering

Clear config, controllers, routes, middleware, schemas, services, repositories,
workers, tests and modular React frontend. GitHub Actions and Docker Compose
provide repeatable checks. Keep .env and ALL secrets out of Git.
