
import asyncio
import logging
import time

from app.services.queue_service import webhook_queue
from app.services.retry_service import retry_service
from app.services.enrichment_service import enrich_order
from app.db.database import SessionLocal
from app.models.webhook_event import WebhookEvent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def process_enrichment(payload):
    if not payload.get("sku") or not payload.get("shipment_id"):
        raise ValueError("Payload is missing SKU or shipment ID")

    return await enrich_order(
        payload["sku"],
        payload["shipment_id"]
    )


async def process_job(job):
    tenant_id = job["tenant_id"]
    event_id = job["event_id"]
    payload = job["payload"]

    db = SessionLocal()

    try:
        result = await retry_service.execute_with_retry(
            lambda: process_enrichment(payload),
            tenant_id=tenant_id,
            event_id=event_id,
            payload=payload
        )

        event = db.query(WebhookEvent).filter_by(
            tenant_id=tenant_id,
            event_id=event_id
        ).first()

        if event:
            event.status = (
                "failed"
                if isinstance(result, dict) and result.get("status") == "failed"
                else "processed"
            )
            db.commit()

        logger.info("Processed event %s: %s", event_id, result)

    except Exception:
        db.rollback()
        logger.exception("Failed to process event %s", event_id)

    finally:
        db.close()


def start_worker():
    logger.info("Webhook worker started")

    while True:
        try:
            job = webhook_queue.dequeue()

            if job:
                asyncio.run(process_job(job))
            else:
                time.sleep(1)

        except Exception:
            logger.exception("Worker error")
            time.sleep(2)


if __name__ == "__main__":
    start_worker()
