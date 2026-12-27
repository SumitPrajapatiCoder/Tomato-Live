# Tomato Live — System Architecture

## Technology Stack

- Frontend: React, Vite
- Backend: Python, FastAPI
- Database: PostgreSQL
- Cache and Queue: Redis
- Authentication: JWT
- Realtime Communication: Server-Sent Events (SSE)
- Deployment: Render
- CI/CD: GitHub Actions

## System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[(PostgreSQL)]
    B --> D[(Redis)]
    D --> E[Async Dispatch Worker]
    E --> C
    E --> D
    D --> F[SSE Tracking Gateway]
    F --> A
    B --> G[Grounded Order Support]
    G --> C
    G --> D
```

## Order Processing

Orders follow a validated state machine:

PLACED → ACCEPTED → READY → PICKED_UP → DELIVERED

Order creation uses idempotency keys to prevent duplicate
requests. Payment confirmation is required before acceptance.

## Rider Dispatch

The dispatch worker processes orders asynchronously.
Redis GEO queries identify nearby riders. PostgreSQL
transactions, row-level locking and capacity reservations
prevent double assignment and rider capacity violations.

Offers expire after 30 seconds. Riders without a recent
location ping for 60 seconds are treated as offline.
Unassigned READY orders are retried by the worker.

## Realtime Tracking

Authenticated SSE streams provide order status, rider location
and dynamically calculated distance-based ETA updates.

## Payment Security

Payment webhooks are verified using HMAC-SHA256 signatures,
timestamp validation and idempotent event processing.

## Order Support

Grounded support retrieves authorized order information from
PostgreSQL and Redis to answer order status and delay questions.
The default implementation does not require an external AI API.

## Bonus Features

- Compatible two-order route batching
- Surge-aware rider assignment
- Route-aware ETA
- Account moderation and audit logging
- Restaurant menu management and customer feedback

The advanced dispatch policies are configurable.

## Deployment

Frontend: Render Static Site.

Backend: Render Web Service running independent API and
dispatch worker processes.

PostgreSQL and Redis-compatible Key Value are hosted on Render.

## Testing and Limitations

- 67 automated tests passed.
- Live dispatch race and capacity tests passed locally.
- Two-order batching and authenticated SSE tests passed locally.
- Frontend production build completed successfully.

ETA is distance-based, not live road traffic-based.
The free hosting configuration has cold-start and resource
limitations. Production-scale throughput requires additional
load testing and infrastructure.