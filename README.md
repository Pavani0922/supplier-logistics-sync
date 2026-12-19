# Multi-Tenant Supplier & Logistics Webhook Sync Service

A FastAPI-based backend service that receives supplier webhooks, verifies HMAC-SHA256 signatures, prevents duplicate events, and processes order enrichment asynchronously using Redis.

## Live Deployment

- **Public API:** https://supplier-logistics-sync.onrender.com
- **Swagger API Documentation:** https://supplier-logistics-sync.onrender.com/docs
- **Health Check:** https://supplier-logistics-sync.onrender.com/health
- **GitHub Repository:** https://github.com/Pavani0922/supplier-logistics-sync

## Features

- Multi-tenant webhook ingestion.
- HMAC-SHA256 signature verification.
- JSON and XML payload support.
- Duplicate event detection using tenant ID and event ID.
- Redis-based distributed locking.
- Redis token bucket rate limiting.
- Simulated OAuth2 access token generation and refresh.
- Asynchronous webhook processing with a Redis queue.
- Parallel inventory and shipping enrichment.
- Exponential backoff retry mechanism.
- Database-backed Dead Letter Queue (DLQ).
- Corrected payload support for DLQ recovery.
- Docker Compose support.
- Automated unit and integration tests.

## Technology Stack

- Python 3.12
- FastAPI
- SQLAlchemy
- SQLite
- Redis
- Docker and Docker Compose
- unittest
- defusedxml

## Project Structure

```text
supplier-logistics-sync/
├── app/
│   ├── api/
│   │   └── webhooks.py
│   ├── core/
│   │   ├── redis_client.py
│   │   └── security.py
│   ├── db/
│   │   └── database.py
│   ├── models/
│   │   └── webhook_event.py
│   ├── services/
│   │   ├── enrichment_service.py
│   │   ├── lock_service.py
│   │   ├── queue_service.py
│   │   ├── rate_limiter.py
│   │   ├── retry_service.py
│   │   └── token_service.py
│   ├── worker.py
│   └── main.py
├── tests/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.12
- Docker Desktop
- Docker Compose
- Redis

## Run Using Docker

Build and start the application:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

Check API health:

```bash
curl http://localhost:8000/health
```

Open API documentation:

http://localhost:8000/docs

## Run Locally

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start Redis separately, then run the API:

```bash
uvicorn app.main:app --reload
```

Start the worker in another terminal:

```bash
python -m app.worker
```

## Webhook API

### Receive Supplier Webhook

**Endpoint:** `POST /webhooks/supplier`

Required headers:

- `x-tenant-id`
- `x-signature`
- `Content-Type`

Example JSON payload:

```json
{
  "event_id": "ORDER2001",
  "event_type": "order.created",
  "sku": "SKU101",
  "shipment_id": "SHIP101"
}
```

Successful response:

```json
{
  "message": "Webhook received and queued for processing",
  "event_id": "ORDER2001",
  "tenant_id": "tenant_001",
  "status": "queued"
}
```

The signature is calculated using HMAC-SHA256 with the tenant's shared secret and the exact raw request body.

### View Dead Letter Queue

**Endpoint:** `GET /webhooks/dlq`

Returns failed webhook processing records.

### Retry Dead Letter Event

**Endpoint:** `POST /webhooks/dlq/{event_id}/retry`

Required query parameters:

- `tenant_id`
- `sku`
- `shipment_id`

Example:

```text
POST /webhooks/dlq/ORDER4002/retry?tenant_id=tenant_001&sku=SKU1001&shipment_id=SHIP3001
```

The endpoint retries a pending dead letter event using the corrected payload and marks successfully recovered events as resolved.

## Processing Architecture

1. Supplier sends a webhook.
2. API verifies the HMAC signature.
3. Tenant and event identifiers are checked.
4. Redis distributed lock prevents concurrent processing.
5. Duplicate events are ignored.
6. Rate limiter controls incoming requests per tenant.
7. Event is stored in the database.
8. Event is added to the Redis queue.
9. Background worker retrieves the event.
10. Inventory and shipping information are fetched concurrently.
11. Failed operations are retried using exponential backoff.
12. Permanently failed operations are recorded in the DLQ.
13. Failed events can be retried with corrected payload data.

## Run Tests

Run all automated tests:

```bash
./venv/bin/python -m unittest discover -s tests -v
```

**Test result:** 22 automated tests passed.

Tests cover webhook ingestion, signature validation, token handling, rate limiting, retries, and enrichment.

## Configuration

The application uses environment variables:

- `REDIS_URL`: Redis connection URL.
- `DATABASE_URL`: SQLAlchemy database connection URL.
- `TENANT_001_WEBHOOK_SECRET`: Tenant webhook secret.
- `TENANT_002_WEBHOOK_SECRET`: Tenant webhook secret.
- `TENANT_003_WEBHOOK_SECRET`: Tenant webhook secret.
- Tenant client IDs and client secrets for simulated OAuth2 authentication.

Use `.env` for local configuration. Never commit actual credentials to GitHub. Refer to `.env.example` for configuration placeholders.

## Demo Data and Deployment Limitations

- OAuth2 authentication is simulated using a mock provider.
- Inventory and shipping information use simulated datasets.
- Supplier credentials and tenant secrets are demo configuration values.
- The public demo is deployed on Render's free tier.
- The free web service may spin down after inactivity.
- The current deployment uses temporary SQLite storage, so database records may be lost after service restarts or redeployments.
- The free Redis-compatible service does not provide persistent storage.
- The current Redis list queue uses polling and does not yet provide durable job acknowledgement and recovery after a worker crash.
- SQLite is used for local development; PostgreSQL and persistent infrastructure are recommended for production deployments.

## Future Improvements

- Integrate real supplier OAuth2 APIs.
- Add durable queue acknowledgement and recovery.
- Use PostgreSQL for production persistence.
- Add production secret management.
- Add monitoring and structured logging.
- Implement automated deployment pipelines.

## License

Developed as a Software Engineering Intern assignment.
