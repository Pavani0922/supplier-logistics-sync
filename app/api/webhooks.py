
import json
import os

from dotenv import load_dotenv
from defusedxml import ElementTree as ET
from fastapi import APIRouter, Request, Header, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.security import verify_webhook_signature
from app.db.database import get_db
from app.models.webhook_event import WebhookEvent, DeadLetterEvent
from app.services.token_service import token_service
from app.services.rate_limiter import rate_limiter
from app.services.lock_service import lock_service
from app.services.queue_service import webhook_queue
from app.services.retry_service import retry_service
from app.services.enrichment_service import enrich_order

load_dotenv()

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

TENANT_SECRETS = {
    "tenant_001": os.getenv("TENANT_001_WEBHOOK_SECRET"),
    "tenant_002": os.getenv("TENANT_002_WEBHOOK_SECRET"),
    "tenant_003": os.getenv("TENANT_003_WEBHOOK_SECRET")
}


def parse_xml_payload(payload: bytes) -> dict:
    try:
        root = ET.fromstring(payload)
        return {child.tag: child.text for child in root}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid XML payload")


def parse_payload(payload: bytes, content_type: str) -> dict:
    try:
        if "application/json" in content_type:
            data = json.loads(payload)
        elif "application/xml" in content_type or "text/xml" in content_type:
            data = parse_xml_payload(payload)
        else:
            raise HTTPException(
                status_code=415,
                detail="Unsupported content type. Use JSON or XML."
            )

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=400,
                detail="Payload must contain an object"
            )

        return data

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid payload")


@router.post(
    "/supplier",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": [
                            "event_id",
                            "event_type",
                            "sku",
                            "shipment_id"
                        ],
                        "properties": {
                            "event_id": {"type": "string"},
                            "event_type": {"type": "string"},
                            "sku": {"type": "string"},
                            "shipment_id": {"type": "string"}
                        }
                    }
                },
                "application/xml": {
                    "schema": {"type": "string"}
                }
            }
        }
    }
)
async def receive_supplier_webhook(
    request: Request,
    x_signature: str = Header(default=None),
    x_tenant_id: str = Header(default=None),
    db: Session = Depends(get_db)
):
    payload = await request.body()
    content_type = request.headers.get("content-type", "")

    if not x_signature or not x_tenant_id:
        raise HTTPException(
            status_code=400,
            detail="Missing signature or tenant ID"
        )

    tenant_secret = TENANT_SECRETS.get(x_tenant_id)

    if not tenant_secret:
        raise HTTPException(status_code=401, detail="Unknown tenant")

    if not verify_webhook_signature(
        payload,
        tenant_secret,
        x_signature
    ):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    data = parse_payload(payload, content_type)

    if not data.get("event_id") or not data.get("event_type"):
        raise HTTPException(
            status_code=400,
            detail="event_id and event_type are required"
        )

    event_id = str(data["event_id"])

    try:
        lock_data = lock_service.acquire_lock(x_tenant_id, event_id)
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Distributed locking service unavailable"
        )

    if not lock_data:
        raise HTTPException(
            status_code=409,
            detail="Webhook is already being processed"
        )

    try:
        existing = db.query(WebhookEvent).filter_by(
            tenant_id=x_tenant_id,
            event_id=event_id
        ).first()

        if existing:
            if existing.status == "queue_failed":
                try:
                    webhook_queue.enqueue(x_tenant_id, event_id, data)
                    existing.status = "queued"
                    db.commit()

                    return {
                        "message": "Webhook successfully queued",
                        "event_id": event_id,
                        "status": "queued"
                    }

                except Exception:
                    db.rollback()
                    raise HTTPException(
                        status_code=503,
                        detail="Unable to enqueue webhook"
                    )

            return {
                "message": "Duplicate webhook ignored",
                "event_id": event_id,
                "status": "duplicate"
            }

        token_service.get_access_token(x_tenant_id)

        if not rate_limiter.allow_request(x_tenant_id):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded"
            )

        event = WebhookEvent(
            tenant_id=x_tenant_id,
            event_id=event_id,
            event_type=data["event_type"],
            payload=data,
            status="received"
        )

        try:
            db.add(event)
            db.commit()
            db.refresh(event)

        except IntegrityError:
            db.rollback()
            return {
                "message": "Duplicate webhook ignored",
                "event_id": event_id,
                "status": "duplicate"
            }

        try:
            webhook_queue.enqueue(x_tenant_id, event_id, data)
            event.status = "queued"
            db.commit()

        except Exception:
            db.rollback()

            event = db.query(WebhookEvent).filter_by(
                tenant_id=x_tenant_id,
                event_id=event_id
            ).first()

            if event:
                event.status = "queue_failed"
                db.commit()

            raise HTTPException(
                status_code=503,
                detail="Webhook saved but queue unavailable. Retry delivery."
            )

        return {
            "message": "Webhook received and queued for processing",
            "event_id": event_id,
            "tenant_id": x_tenant_id,
            "status": "queued"
        }

    finally:
        try:
            lock_service.release_lock(lock_data)
        except Exception:
            pass


@router.get("/dlq")
def get_dead_letter_events(db: Session = Depends(get_db)):
    events = db.query(DeadLetterEvent).all()

    return {
        "total": len(events),
        "events": [
            {
                "id": event.id,
                "tenant_id": event.tenant_id,
                "event_id": event.event_id,
                "error_message": event.error_message,
                "retry_count": event.retry_count,
                "status": event.status
            }
            for event in events
        ]
    }


@router.post("/dlq/{event_id}/retry")
async def retry_dead_letter_event(
    event_id: str,
    tenant_id: str,
    db: Session = Depends(get_db)
):
    dlq_event = db.query(DeadLetterEvent).filter_by(
        event_id=event_id,
        tenant_id=tenant_id,
        status="pending"
    ).first()

    if not dlq_event:
        raise HTTPException(
            status_code=404,
            detail="Pending dead letter event not found"
        )

    if not isinstance(dlq_event.payload, dict):
        raise HTTPException(status_code=400, detail="Invalid dead letter payload")

    if (
        not dlq_event.payload.get("sku")
        or not dlq_event.payload.get("shipment_id")
    ):
        raise HTTPException(
            status_code=400,
            detail="Cannot retry: payload is missing SKU or shipment ID"
        )

    try:
        lock_data = lock_service.acquire_lock(tenant_id, event_id)
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Distributed locking service unavailable"
        )

    if not lock_data:
        raise HTTPException(
            status_code=409,
            detail="Event is already being processed"
        )

    try:
        result = await retry_service.execute_with_retry(
            lambda: enrich_order(
                dlq_event.payload["sku"],
                dlq_event.payload["shipment_id"]
            ),
            tenant_id=tenant_id,
            event_id=event_id,
            payload=dlq_event.payload
        )

        if isinstance(result, dict) and result.get("status") == "failed":
            dlq_event.retry_count += 1
            db.commit()

            return {
                "message": "Retry failed",
                "event_id": event_id,
                "status": "pending",
                "result": result
            }

        dlq_event.status = "resolved"
        dlq_event.retry_count += 1

        original_event = db.query(WebhookEvent).filter_by(
            tenant_id=tenant_id,
            event_id=event_id
        ).first()

        if original_event:
            original_event.status = "processed"

        db.commit()

        return {
            "message": "Dead letter event successfully retried",
            "event_id": event_id,
            "status": "resolved",
            "result": result
        }

    finally:
        try:
            lock_service.release_lock(lock_data)
        except Exception:
            pass
