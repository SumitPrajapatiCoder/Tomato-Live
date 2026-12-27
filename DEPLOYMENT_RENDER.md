# Tomato Live — zero-budget Render evaluation demo
This is a public **evaluation/demo** environment, not production. Never use real
customer data, passwords reused elsewhere, real payment details, or a real
payment secret. The evaluator's shared test webhook secret is intentionally
known and the actor hook is intentionally public. Code is in one repository.
No cloud resources are provisioned by this script or README.

## 1. GitHub first
Keep the local working project untouched. Apply the patch only to the copy
`tomato-live-deploy`. Verify `.env` is not tracked, nor `.venv`, node_modules,
database dumps, private keys, credentials, or backups. Create a new public
GitHub repo after the brief unlocks (leave it empty). From the copy:
```powershell
git init
git status --short
git add .
git diff --cached --name-only
git commit -m "Tomato Live evaluation deployment"
git branch -M main
$repo = Read-Host "New public GitHub repository URL"
git remote add origin $repo
git push -u origin main
```
Do not add a second origin if one exists: inspect `git remote -v` instead.
Check GitHub Actions for actual integration results.

## 2. Render: create cloud data stores first
- Sign in to Render. Select New > Postgres, a **Free** instance, in the region
  you will use for the API. Save its **Internal Database URL** privately.
- Select New > Key Value, **Free**, same region. Use the internal Redis-compatible
  connection URL. If choosing a memory policy, use noeviction for the dispatch
  queue. Do not enable public access to the cache. Keep database access private;
  use internal connections and disable public database access if unneeded.
- Do not provision paid resources. Check plan and any usage limits before each
  creation. Free Postgres expires after 30 days; free Key Value is in-memory and
  can lose queued hints/presence on restart. Durable READY orders are recovered
  by the worker from PostgreSQL; riders must send new pings after a cache restart.

## 3. Render: one free Web Service (Python runtime)
Connect the GitHub repo and select branch main, region matching data stores.
Use these values:
- Root Directory: empty (repository root)
- Runtime: Python
- Plan: Free
- Build Command: `pip install .`
- Start Command: `python -m app.scripts.cloud_start`
- Health Check Path: `/api/health`

The Python launcher validates cloud settings, applies migrations 001..005
with the migration journal, provisions an optional private bootstrap admin,
then launches Uvicorn and the same dispatch worker as separate child processes.
If either exits, the service exits rather than silently running without dispatch.
No dispatch work occurs in an HTTP request. Render supplies PORT. A free
background worker is not offered; we do not create a separate paid service.
For full-time production choose independently hosted worker and API.

Set these env variables **in Render Dashboard**, not GitHub:
| Key | Value |
|---|---|
| APP_ENV | evaluation |
| DATABASE_URL | actual Internal Database URL |
| REDIS_URL | actual internal Key Value URL |
| JWT_SECRET | unique random private value, 32+ characters |
| WEBHOOK_SECRET | whsec_aiopen_r2_test |
| ENABLE_EVAL_HOOKS | true |
| ALLOW_PUBLIC_TRACKING | false |
| SUPPORT_AI_ENABLED | false |
| ENABLE_EVAL_UI_DEMOS | true |
| CORS_ORIGINS | exact frontend HTTPS origin, initially https://example.invalid until frontend URL is available |
| DB_POOL_MAX_SIZE | 8 |
| DISPATCH_PARALLELISM | 4 |
| DISPATCH_BATCH_SIZE | 100 |
| DISPATCH_BATCHING_ENABLED | false |
| DISPATCH_SURGE_ENABLED | false |
| BOOTSTRAP_ADMIN_NAME | your demo administrator name |
| BOOTSTRAP_ADMIN_EMAIL | private demo administrator email |
| BOOTSTRAP_ADMIN_PASSWORD | new unique 10-128 character password |

Generate a private signing secret on your laptop using:
```powershell
py -3.11 -c "import secrets; print(secrets.token_urlsafe(48))"
```
Copy it to the dashboard, not chat or Git. No OpenAI key is necessary.
Bootstrap admin runs only when all three temporary values are provided; it
never promotes or overwrites an existing account. After the first successful
deployment and admin login, remove all three BOOTSTRAP_ADMIN variables from
Render and redeploy. The hashed administrator account persists in Postgres.
If an existing non-admin email conflicts, choose a new email. On restart an
existing active admin is left unchanged. Do not log or share credentials.

## 4. Render: static React frontend
New > Static Site, connect same repo:
- Root Directory: frontend
- Build Command: `npm ci && npm run build` (if lockfile missing, regenerate it locally)
- Publish Directory: `dist`
- Environment: `NODE_VERSION=22.17.0`
- Environment: `VITE_API_BASE=https://YOUR-BACKEND.onrender.com` (actual URL, no /api suffix)
- Redirects/Rewrites: Source `/*`, Destination `/index.html`, Action Rewrite.
- Deploy. Copy actual frontend HTTPS origin without a trailing slash or path
  into backend CORS_ORIGINS and redeploy backend. Do not use *.
Frontend is public static code; never put a server secret in VITE_* variables.

## 5. Actual verification
Use the actual cloud API URL, not localhost. Open /api/health, /docs, and
the frontend. Inspect deployment logs for migration, administrator provisioning,
API startup and "Dispatch worker ready". Register test restaurant, customer,
rider, and sign in with the bootstrapped admin. Restaurant sets pickup location
and adds its own dishes or sample dishes. Customer places order, simulated
payment charges no real money, restaurant accepts and readies, rider pings
and accepts, customer tracks SSE and sees dynamic ETA, rider delivers.
The ENABLE_EVAL_UI_DEMOS flag permits own-restaurant sample menu and own-customer
catalog test payments only in evaluation mode (plus the original local
behavior); never enable for production. The real signed webhook contract is
unchanged. Verify direct /customer and /rider refresh routing too.
Check all roles, reviews, block/unlock and account scoping in test data.

Simulator, if needed, can target the cloud host using existing CLI:
```powershell
python -m app.scripts.simulator --base https://YOUR-BACKEND.onrender.com --orders 10 --riders 5 --timeout 120
```
It writes test data; only run against a disposable evaluation deployment with
your own resources. Exercise the 300-order/100-rider target on an isolated
local or sufficiently provisioned stack; free compute may not meet it.
Enable optional batching/surge flags after baseline testing if demonstrating
them, restart the service and verify routes/ETA; don't claim throughput without
actual results. Free web plan sleeps after 15 minutes of inactivity, which also
suspends the worker; cold start can delay the first request. Do not artificially
keep the service awake or misrepresent it as 24/7. Free data stores and compute
have limits; this does not prove production reliability or the 50,000/day target.

References:
https://render.com/docs/free
https://render.com/docs/deploy-fastapi
https://render.com/docs/redirects-rewrites
https://render.com/docs/python-version
