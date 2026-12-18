
import asyncio
import time
from typing import Callable, Awaitable

from app.db.database import SessionLocal
from app.models.webhook_event import DeadLetterEvent


class RetryService:

    def __init__(self, max_retries=3, base_delay=1):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.dead_letter_queue = []

    async def execute_with_retry(
        self,
        task: Callable[[], Awaitable],
        tenant_id: str = "unknown",
        event_id: str = "unknown",
        payload: dict | None = None
    ):

        last_error = None

        for attempt in range(self.max_retries + 1):

            try:
                return await task()

            except Exception as error:

                last_error = str(error)

                if attempt == self.max_retries:

                    failed_record = {
                        "tenant_id": tenant_id,
                        "event_id": event_id,
                        "payload": payload or {},
                        "error_message": last_error,
                        "retry_count": attempt,
                        "status": "pending"
                    }

                    self.dead_letter_queue.append(failed_record)

                    db = SessionLocal()

                    try:
                        dlq_event = DeadLetterEvent(**failed_record)
                        db.add(dlq_event)
                        db.commit()

                    except Exception:
                        db.rollback()

                    finally:
                        db.close()

                    return {
                        "status": "failed",
                        "message": "Moved to Dead Letter Queue",
                        "error": last_error
                    }

                delay = self.base_delay * (2 ** attempt)
                await asyncio.sleep(delay)


retry_service = RetryService()
