# Tomato Live modular frontend

Start the FastAPI server on port 8000 and the dispatch worker after database setup. In frontend, run npm install, then npm run dev. Run npm run build to create the static build.

Vite proxies /api to localhost:8000, avoiding CORS changes for local development. For another backend address, copy .env.example to .env and change TOMATO_API_TARGET. Production hosting needs a reverse proxy and SPA routing fallback.

Connect an existing JWT or explicitly generate evaluation actors on the Login page. These are local development tools; do not expose production tokens or evaluation hooks. Browser-decoded claims are UI hints only; actual authorization must occur on the server.

Routes cover overview, order creation, order lookup and status, SSE tracking, rider location, offers, payment lookup, and support. History and statistics are limited to the current actor's viewed orders in this browser session. The backend has no global list, password login, or live location event stream. The payment webhook must be signed on the server. Backend concurrency, security and runtime tests are separate.
