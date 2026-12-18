# Multi-Tenant Supplier & Logistics Webhook Sync Service

A FastAPI-based backend service that receives supplier webhooks, verifies HMAC-SHA256 signatures, prevents duplicate events, and processes order enrichment asynchronously using Redis.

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
│   ├── test_enrichment_service.py
│   ├── test_rate_limiter.py
│   ├── test_retry_service.py
│   ├── test_security.py
│   ├── test_token_service.py
│   └── test_webhooks.py
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Prerequisites

- Python 3.12
- Docker Desktop
- Docker Compose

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

**Endpoint:** `POST /webhooks/dlq/{event_id}/retry?tenant_id=tenant_001`

Retries a pending dead letter event.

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

## Run Tests

Run all automated tests:

```bash
./venv/bin/python -m unittest discover -s tests -v
```

The current test suite contains 22 tests covering webhook ingestion, signature validation, token handling, rate limiting, retries, and enrichment.

## Configuration

The application uses these environment variables:

- `REDIS_URL`: Redis connection URL.
- `DATABASE_URL`: SQLAlchemy database connection URL.

Docker Compose provides local development defaults.

## Demo Data and Limitations

- OAuth2 is simulated using a mock provider.
- Inventory and shipping information use simulated datasets.
- Supplier credentials and tenant secrets are currently demo configuration values.
- The current Redis list queue uses polling and does not yet provide durable job acknowledgement and recovery after a worker crash.
- SQLite is used for local development; PostgreSQL is more appropriate for production deployments.

## Future Improvements

- Integrate real supplier OAuth2 APIs.
- Add durable queue acknowledgement and recovery.
- Use PostgreSQL for production persistence.
- Add production secret management.
- Add monitoring, structured logging, and deployment automation.

## License

Developed as a Software Engineering Intern assignment.
