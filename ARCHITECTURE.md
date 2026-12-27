# Tomato Live — System Architecture

A backend-first food delivery platform supporting asynchronous rider dispatch, capacity-safe order assignment, real-time tracking, signed mock payments and grounded order support.

- **Frontend:** React + Vite
- **Backend:** Python 3.11, FastAPI, asyncpg, JWT
- **Storage:** PostgreSQL 16 and Redis-compatible Key Value
- **Asynchronous processing:** Independent dispatch worker
- **Real-time transport:** Server-Sent Events (SSE)
- **Deployment:** Render Web Service, Static Site, PostgreSQL and Key Value

[Source repository](https://github.com/SumitPrajapatiCoder/Tomato-Live) · [Live frontend](https://tomato-live-frontend-skgq.onrender.com) · [API documentation](https://tomato-live-backend-kufv.onrender.com/docs)

## 1. High-level architecture

```mermaid
flowchart TD
    C["Customer"] --> UI
    R["Restaurant"] --> UI
    D["Rider"] --> UI
    A["Administrator"] --> UI

    UI["React frontend<br/>Role-specific workspaces"] -->|HTTPS and JWT| API["FastAPI backend"]
    API --> AUTH["Authentication, roles and validation"]
    AUTH --> S["Controllers and services"]
    S --> REPO["Repositories"]
    REPO --> PG[("PostgreSQL<br/>Durable business data")]
    S --> REDIS[("Redis<br/>GEO, presence, queue and pub/sub")]
    REDIS -->|Dispatch queue hints| W["Independent async dispatch worker"]
    W -->|Scan READY orders and reserve offers| PG
    W <-->|Nearby riders and presence| REDIS
    S --> AI["Grounded order support"]
    AI --> PG
    AI --> REDIS
    PG --> SSE["SSE tracking gateway"]
    REDIS -->|Live events| SSE
    SSE -->|Status, coordinates and ETA| UI
```

PostgreSQL is the source of truth for orders, payment events, offers and assignments. Redis provides fast rider location queries, temporary presence and real-time messaging. The dispatch worker runs outside HTTP request handling.

## 2. Complete end-to-end workflow

```mermaid
flowchart TD
    A["User registers or signs in"] --> B["JWT and role-based access"]
    B --> C["Customer browses restaurant menu"]
    C --> D["Select dishes and enter delivery location"]
    D --> E["Submit checkout with Idempotency-Key"]
    E --> F{"Existing request key?"}
    F -->|Same payload| G["Return stored response"]
    F -->|Different payload| H["409 Idempotency conflict"]
    F -->|New key| I["Create order: PLACED"]
    G --> J["Existing order continues according to its state"]
    I --> K["Mock payment provider sends signed webhook"]
    K --> L{"Valid HMAC, timestamp and amount?"}
    L -->|No| M["Reject invalid payment event"]
    L -->|Yes| N["Record payment event idempotently"]
    N --> O["Payment status: PAID"]
    O --> P["Restaurant accepts order: ACCEPTED"]
    P --> Q["Restaurant prepares food: READY"]
    Q --> R["Commit order status to PostgreSQL"]
    R --> S["Enqueue dispatch hint in Redis"]
    S --> T["Independent worker processes READY order"]
    T --> U["Find online riders within radius"]
    U --> V{"Eligible rider with capacity?"}
    V -->|No| W["Keep READY and retry"]
    W --> T
    V -->|Yes| X["Reserve slot and create 30-second offer"]
    X --> Y{"Rider accepts valid offer?"}
    Y -->|Timeout or invalid offer| Z["Expire or reject offer; try again"]
    Z --> T
    Y -->|Yes| AA["Atomically assign rider in PostgreSQL"]
    AA --> AB["Customer receives assignment via SSE"]
    AB --> AC["Rider collects order: PICKED_UP"]
    AC --> AD["Location pings and updated ETA"]
    AD --> AE["Order delivered: DELIVERED"]
    AE --> AF["Release active delivery capacity"]
    AF --> AG["Customer submits review"]
    AG --> AH["Restaurant, rider and admin view relevant feedback"]
```

The catalog checkout calculates item prices from stored menu data. The required evaluation order API also accepts its specified order payload, preserving the evaluator contract. Payment is simulated, not a real-money transaction.

## 3. Authentication and role-based workspaces

```mermaid
flowchart TD
    A["Sign in or customer/restaurant/rider registration"] --> B["Validate credentials"]
    B --> C{"Credentials and account state valid?"}
    C -->|No| D["Reject access"]
    C -->|Yes| E["Issue signed JWT"]
    E --> F{"Authorized role"}
    F -->|Customer| G["Catalog, checkout, orders, tracking, reviews and support"]
    F -->|Restaurant| H["Menu categories, dishes, pickup location and order preparation"]
    F -->|Rider| I["Location, dispatch offers, pickup and delivery"]
    F -->|Admin| J["Account directory, moderation, audits and operations"]
    J --> K["Block, unlock or soft-delete account"]
    K --> L["Update account state and token version in PostgreSQL"]
    L --> M["Record moderation audit"]
    M --> N["Reject revoked sessions and protected requests"]
```

- JWT authentication and account-state checks protect API routes; server-side ownership checks constrain access to an actor's own orders.
- Public registration does not create administrators.
- Account moderation preserves historical business data through soft deletion and audit records.
- Restaurants manage their own categories and dishes. Deleted dishes are excluded from the live catalog while historical order item snapshots remain intact.
- Customers may review completed orders; access is restricted to the relevant actors.

## 4. Order state machine

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED: Payment PAID
    ACCEPTED --> READY: Food prepared
    READY --> PICKED_UP: Assigned rider collects food
    PICKED_UP --> DELIVERED: Delivery completed
    PLACED --> CANCELLED: Authorized cancellation
    ACCEPTED --> CANCELLED: Restaurant or admin
    READY --> CANCELLED: Restaurant or admin
    DELIVERED --> [*]
    CANCELLED --> [*]
```

| Transition | Rule |
| --- | --- |
| PLACED → ACCEPTED | Payment must be PAID; restaurant owner or admin. |
| ACCEPTED → READY | Restaurant owner or admin. Dispatch is triggered after commit. |
| READY → PICKED_UP | A rider must be assigned; assigned rider or admin. |
| PICKED_UP → DELIVERED | Assigned rider or admin. |
| Cancellation | Customer may cancel their own PLACED order; restaurant owner/admin may cancel before pickup. Pending offers are rejected. |
| Invalid transition | HTTP 409. Unauthorized actors are rejected. |

Assignment is represented by the nullable `orders.rider_id` field; it is not an additional order status. Payment state is tracked separately.

## 5. Payment and idempotent order creation

### Order creation

```mermaid
sequenceDiagram
    participant C as Customer
    participant API as FastAPI
    participant DB as PostgreSQL
    C->>API: POST /api/orders + Idempotency-Key
    API->>API: Authenticate and normalize request
    API->>DB: Begin transaction and lock scoped key
    DB-->>API: Existing record or none
    alt Same key and same request hash
        API-->>C: Stored status code and response
    else Same key and different request hash
        API-->>C: 409 IDEMPOTENCY_CONFLICT
    else New key
        API->>DB: Create PLACED order and store response
        API->>DB: Commit both records
        API-->>C: 201 with id, status and total
    end
```

The scoped idempotency key combines the authenticated actor ID and the supplied key. Both the new order and its cached response are written in one transaction.

### Payment webhook

```mermaid
flowchart TD
    A["Mock provider: payment.succeeded"] --> B["POST /api/payments/webhook"]
    B --> C{"Signature and timestamp valid?"}
    C -->|No| D["Reject forged or stale event"]
    C -->|Yes| E["Check event ID and order inside transaction"]
    E --> F{"Previously processed event?"}
    F -->|Exact duplicate| G["Acknowledge duplicate without side effect"]
    F -->|Conflicting replay| H["Reject conflict"]
    F -->|New event| I{"Amount matches order and payment allowed?"}
    I -->|No| J["Reject invalid payment"]
    I -->|Yes| K["Persist event and mark order PAID"]
    K --> L["Commit and publish payment update"]
    L --> M["Restaurant can accept paid order"]
```

The signature is HMAC-SHA256 over `<timestamp>.<raw request body>`, using the configured webhook secret. The payment event ID provides durable replay protection; identical valid retries are acknowledged without applying payment twice.

## 6. Asynchronous dispatch and concurrency safety

```mermaid
sequenceDiagram
    participant R as Restaurant
    participant A as Order API
    participant DB as PostgreSQL
    participant Q as Redis
    participant W as Dispatch worker
    participant D as Rider

    R->>A: Change status to READY
    A->>DB: Validate and commit READY
    A->>Q: Push dispatch hint after commit
    A-->>R: 200 OK
    W->>Q: Consume hint and search Redis GEO
    W->>DB: Also scan durable unassigned READY orders
    W->>Q: Check rider presence TTL
    W->>DB: Lock order, expire old offers
    W->>DB: Lock eligible rider and check active plus reserved capacity
    alt No valid available candidate
        W->>W: Retry on later worker cycle
    else Capacity available
        W->>DB: Commit one pending offer with expiry
        D->>A: GET rider offers
        A->>DB: Read current offers
        A-->>D: Pending offer and expiry
        alt Rider accepts before deadline
            D->>A: POST offer accept
            A->>DB: Lock order, offer and rider; revalidate
            A->>Q: Verify rider is online
            A->>DB: Check real clock and assign in one transaction
            A->>Q: Publish assignment event after commit
            A-->>D: Accepted
        else Offer expires
            W->>DB: Expire offer and release reservation
            W->>W: Retry with another eligible rider
        end
    end
```

**How double assignment is prevented**

1. A PostgreSQL transaction locks the order before a rider is selected or assigned.
2. The worker verifies that the order is still READY and unassigned.
3. Candidate rider rows use locking with `SKIP LOCKED` to reduce contention between workers.
4. Active assigned orders plus unexpired pending reservations count toward rider capacity.
5. A partial unique index permits only one PENDING offer per order.
6. Acceptance validates the offer, order, active account, online presence and capacity under locks. Expiry is checked again using the database wall clock after lock waits.
7. Assignment and offer acceptance commit together. Concurrent or expired attempts receive a conflict instead of a second assignment.

**Recovery:** Redis queue entries are hints, not the authoritative record. The worker also scans durable READY orders, so lost queue hints or worker restarts do not permanently strand unassigned orders. Fresh candidates are preferred over previously offered riders when retrying.

## 7. Rider locations and real-time tracking

```mermaid
flowchart TD
    R["Rider GPS or manual location"] -->|Every 5 seconds in active tracking| API["POST /api/riders/:id/location"]
    API --> AUTH["Authenticate rider and validate coordinates"]
    AUTH --> G[("Redis GEO: riders:geo")]
    AUTH --> P[("Presence key: 60-second TTL")]
    P --> O{"Fresh presence key?"}
    O -->|Yes| ON["Eligible for dispatch"]
    O -->|No| OFF["Offline; excluded from dispatch"]
    AUTH --> DB[("PostgreSQL active orders")]
    DB --> ETA["Compute distance-based ETA"]
    G --> ETA
    ETA --> PUB["Redis pub/sub: track order ID"]
    DB --> SSE["Authenticated SSE gateway"]
    PUB --> SSE
    C["Customer tracking page"] -->|Bearer-authenticated subscription| SSE
    SSE -->|Initial snapshot, live events and periodic reconciliation| C
```

- Redis writes GEO position and refreshes the presence key together in a transactional pipeline.
- The worker uses radius-based `GEOSEARCH` and batched presence reads; rider availability expires after 60 seconds without a ping.
- PostgreSQL retains assignment and order status; the SSE gateway sends snapshots and live status, payment, assignment and location updates.
- Tracking access and account validity are rechecked during active streams.
- ETA uses geographic distances and an estimated travel speed. Before pickup, it accounts for the path through the pickup location; after pickup, the remaining delivery distance. Optional batching uses route-aware distance estimates. It is not a live road-traffic prediction.
- Redis pub/sub is transient. Periodic snapshots reconcile current state after missed live events.

## 8. Grounded order support

```mermaid
flowchart TD
    A["Customer asks: Where is my order? or Why is it late?"] --> B["POST /api/support/ask"]
    B --> C["Authenticate and authorize order access"]
    C --> D["Select supported tool"]
    D --> E["lookup_order"]
    D --> F["explain_delay"]
    E --> G["Read current authorized order snapshot"]
    F --> G
    G --> H[("PostgreSQL: order and payment")]
    G --> I[("Redis: rider location and presence")]
    H --> J["Determine current status and delay reason"]
    I --> J
    J --> K["Render grounded response"]
    K --> L["Return status, tool, reason and ETA"]
```

With `SUPPORT_AI_ENABLED=false`, the local deterministic tool selector and renderer work without an API key. Optional model-based tool selection is available in the code, but the default local mode does not depend on a paid AI service. Both tools use actual authorized order data rather than inventing order status.

## 9. Optional advanced dispatch policies

```mermaid
flowchart TD
    A["Eligible online riders"] --> B{"Batching enabled?"}
    B -->|No| C["Standard rider capacity rules"]
    B -->|Yes| D["Check pickup proximity, dropoff proximity and route savings"]
    D --> E["Limit to two compatible active or reserved orders, or lower rider capacity"]
    C --> F{"Surge-aware assignment enabled?"}
    E --> F
    F -->|No| H["Baseline distance-based ranking with retry history"]
    F -->|Yes| G["Apply bounded demand/supply zone scoring"]
    G --> I["Selected candidate"]
    H --> I
    I --> J["Transactional availability, capacity and offer checks"]
```

Batching is optional and prioritizes compatible routes rather than arbitrary additional orders. Demand-aware assignment adds a bounded scoring adjustment based on geographic zones. It does not change customer food prices. Both features are controlled by environment flags and default to off.

## 10. PostgreSQL data model

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ ORDERS : prepares
    USERS o|--o{ ORDERS : delivers
    USERS ||--o| RESTAURANT_PROFILES : owns
    USERS ||--o{ MENU_ITEMS : manages
    USERS ||--o{ MENU_CATEGORIES : defines
    ORDERS ||--o{ ORDER_ITEMS : contains
    MENU_ITEMS ||--o{ ORDER_ITEMS : referenced_by
    ORDERS ||--o{ PAYMENT_EVENTS : records
    ORDERS ||--o{ DISPATCH_OFFERS : generates
    USERS ||--o{ DISPATCH_OFFERS : receives
    ORDERS ||--o| ORDER_REVIEWS : has
    USERS ||--o{ ORDER_REVIEWS : customer
    USERS ||--o{ ORDER_REVIEWS : restaurant
    USERS o|--o{ ORDER_REVIEWS : rider
    USERS ||--o{ ACCOUNT_AUDIT : administrator
    USERS ||--o{ ACCOUNT_AUDIT : target

    USERS {
        uuid id PK
        text role
        int capacity
        text email
        text password_hash
        text account_state
        int token_version
    }
    ORDERS {
        uuid id PK
        uuid customer_id FK
        uuid restaurant_id FK
        uuid rider_id FK
        text status
        decimal total
        text payment_status
        float pickup_lat
        float pickup_lng
        float drop_lat
        float drop_lng
        text delivery_address
    }
    RESTAURANT_PROFILES {
        uuid restaurant_id PK, FK
        text pickup_address
        float pickup_lat
        float pickup_lng
    }
    MENU_CATEGORIES {
        uuid id PK
        uuid restaurant_id FK
        text name
    }
    MENU_ITEMS {
        uuid id PK
        uuid restaurant_id FK
        text name
        text category
        decimal price
        boolean available
        timestamp deleted_at
    }
    ORDER_ITEMS {
        uuid order_id PK, FK
        uuid menu_item_id PK, FK
        text item_name
        int quantity
        decimal unit_price
    }
    PAYMENT_EVENTS {
        text event_id PK
        uuid order_id FK
        decimal amount
        timestamp processed_at
    }
    DISPATCH_OFFERS {
        uuid id PK
        uuid order_id FK
        uuid rider_id FK
        text status
        timestamp expires_at
    }
    ORDER_REVIEWS {
        uuid order_id PK, FK
        uuid customer_id FK
        uuid restaurant_id FK
        uuid rider_id FK
        int restaurant_rating
        int rider_rating
        text comment
    }
    ACCOUNT_AUDIT {
        uuid id PK
        uuid admin_id FK
        uuid target_id FK
        text previous_state
        text new_state
        text reason
        timestamp created_at
    }
```

The ER diagram shows the principal columns and foreign keys, not every migration column. Menu item categories are stored as text, scoped to a restaurant; there is no category foreign key.

### Additional durable tables

| Table | Purpose |
| --- | --- |
| `idempotency_keys` | Actor-scoped key, request hash, stored status code and response body; prevents duplicate order creation. |
| `schema_migrations` | Tracks applied migration names, checksums and application times. |

### Redis data model

| Key / channel | Type | Purpose |
| --- | --- | --- |
| `riders:geo` | GEO sorted set | Latest known rider coordinates and nearby-rider searches. |
| `rider:last_seen:<rider_id>` | Expiring string | Online presence, default TTL 60 seconds. |
| `queue:dispatch` | List | Asynchronous dispatch hints. |
| `track:<order_id>` | Pub/sub channel | Live tracking and status notifications. |

## 11. Required API contract

| Method | Endpoint | Responsibility |
| --- | --- | --- |
| POST | `/api/orders` | Idempotent creation using the Idempotency-Key header. |
| POST | `/api/orders/{order_id}/status` | Validate and apply legal state transitions. |
| GET | `/api/orders/{order_id}` | Authorized order details including id, status and total. |
| GET | `/api/orders/{order_id}/track` | Authenticated SSE tracking. |
| POST | `/api/riders/{rider_id}/location` | Update rider GEO position and presence. |
| GET | `/api/riders/{rider_id}/offers` | Retrieve pending offers containing offer_id and order_id. |
| POST | `/api/riders/{rider_id}/offers/{offer_id}/accept` | Atomically accept an unexpired valid offer. |
| POST | `/api/payments/webhook` | Verify signed mock payment events. |
| POST | `/api/eval/actors` | Create evaluation actors with IDs, tokens and rider capacities when enabled. |
| POST | `/api/support/ask` | Grounded support through lookup_order and explain_delay. |
| GET | `/api/health` | Check service connectivity. |
| GET | `/docs` | Interactive OpenAPI documentation. |

For full request and response schemas, use the OpenAPI documentation and [README.md](README.md). Test hooks retain the evaluation contract. The hosted evaluation environment must configure the specified test webhook secret and enable evaluation hooks; these hooks and the mock provider must not be exposed in a real-money production environment.

## 12. Code organization

```text
app/
├── config/         # Settings, PostgreSQL and Redis configuration
├── controllers/    # HTTP-facing operations
├── routes/         # API route registration
├── middleware/     # Cross-cutting request handling
├── schemas/        # Validated request and response models
├── services/       # Business rules, dispatch, payment and tracking
├── repositories/   # Database access and transactional queries
├── core/           # Security, errors, geography and route policies
├── scripts/        # Migrations, startup, smoke tests and simulator
├── main.py         # FastAPI entry point
└── worker.py       # Independent dispatch process
frontend/           # React application with modular components and pages
migrations/         # Versioned PostgreSQL schema changes
tests/              # Automated and opt-in live integration tests
```

HTTP routes delegate to controllers and services. Repository operations encapsulate persistence; business invariants live in services and SQL constraints. This modular monolith keeps the demo simple without coupling dispatch execution to HTTP requests.

## 13. Cloud deployment architecture

```mermaid
flowchart TD
    DEV["GitHub repository"] -->|Deploy frontend| FE["Render Static Site<br/>React production build"]
    DEV -->|Deploy backend| WEB["Render Web Service"]
    CLIENT["Browser"] -->|HTTPS| FE
    CLIENT -->|HTTPS REST and SSE| API
    subgraph WEBPROC["Web Service process supervisor"]
        START["python -m app.scripts.cloud_start"]
        START --> VALID["Validate remote URLs and environment"]
        VALID --> MIG["Apply unapplied PostgreSQL migrations"]
        MIG --> BOOT["Optional administrator bootstrap"]
        BOOT --> API["Uvicorn API process"]
        BOOT --> WORK["Independent dispatch worker process"]
    end
    WEB --> START
    API <-->|Private connection| PG[("Render PostgreSQL")]
    WORK <-->|Transactional dispatch| PG
    API <-->|Private connection| REDIS[("Render Key Value")]
    WORK <-->|Queue and GEO| REDIS
```

The zero-budget deployment runs a separate API and worker under one supervisor so it does not require a paid background-worker service. The supervisor stops the service if either child fails. Cloud database credentials, Redis URL and JWT signing secret belong in private Render environment variables, not in Git. The frontend receives only its public API base URL.

Local development can run the API and dispatch worker independently or use the supplied Docker Compose configuration. See [DEPLOYMENT_RENDER.md](DEPLOYMENT_RENDER.md) for deployment instructions.

## 14. Architecture decisions and trade-offs

| Decision | Benefit | Trade-off / limitation |
| --- | --- | --- |
| Modular FastAPI application | Clear layers, async I/O, OpenAPI and one backend deployment. | API and worker share the free cloud instance's limited resources. |
| PostgreSQL for order state | ACID transactions, durable assignments, constraints and row locking. | Contended transactions require short critical sections, indexes and monitoring. |
| Redis GEO and expiring presence | Fast nearby-rider lookup and inexpensive high-frequency location updates. | Ephemeral presence/location can disappear on restart; riders must send fresh pings. |
| Queue hints plus database fallback | HTTP requests do not perform dispatch, and lost hints can be recovered. | Periodic scanning adds database load; production-scale tuning is necessary. |
| Pending capacity reservation | Prevents offering more work than the rider can handle. | A pending offer temporarily holds capacity until accepted or expired. |
| SSE | Simple one-way browser tracking over HTTP. | Reconnect and periodic snapshots are needed; not a durable event log. |
| Geographic ETA | No paid maps or routing dependency. | Does not reflect road traffic, road network or actual travel conditions. |
| Grounded local support | No AI API key required and status remains data-backed. | Limited intent handling compared with an unrestricted conversational model. |
| Mock payment provider | Testable signature, timestamp and replay behavior. | No actual payment capture, refund or settlement. |
| Free Render demo | Public evaluation without hosting fees. | Cold starts, sleep, memory limits and database expiry; not an always-on production service. |

## 15. Verification and known limitations

Reported local results:

- Automated test suite: **67 passed, 1 skipped**, with a dependency deprecation warning.
- Separate opt-in live integration test: **real offer acceptance race and rider capacity passed**.
- Core smoke test: concurrent idempotency, conflicting payload, signed payment, replay handling, assignment, delivery and support passed.
- Operations smoke test: block/unlock/token revocation/soft-delete, custom categories and menu permissions passed.
- Bonus smoke test: two compatible assignments, route precedence, authenticated SSE location and ETA, and persisted deliveries passed.
- Frontend Vite production build succeeded. Render backend and frontend deployment logs reported successful deployments.

These are not a measured throughput guarantee. The full evaluation load of 300 orders and 100 riders in two minutes, the 50,000-orders/day design target, and a fresh hosted end-to-end run still need independent verification. The cloud deployment's free database has an expiry date and its free Key Value instance has limited memory and no persistence. The frontend build log also reported npm dependency audit vulnerabilities; review and remediation remain necessary before production use.

The live environment is an evaluation demo using synthetic data, mock payments and configurable test hooks. Production would require hardened credentials and payment integration, disabled evaluation hooks, continuous services, observability, backups, dependency remediation, load testing and a road-routing ETA service.
