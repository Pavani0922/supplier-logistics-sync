import json
from app.core.redis_client import redis_client

QUEUE_NAME = "supplier_webhook_queue"


class WebhookQueue:

    def enqueue(self, tenant_id: str, event_id: str, payload: dict):
        job = {
            "tenant_id": tenant_id,
            "event_id": event_id,
            "payload": payload
        }

        redis_client.rpush(QUEUE_NAME, json.dumps(job))
        return True

    def dequeue(self):
        result = redis_client.lpop(QUEUE_NAME)

        if not result:
            return None

        return json.loads(result)


webhook_queue = WebhookQueue()