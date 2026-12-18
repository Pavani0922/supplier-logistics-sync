
import uuid
from contextlib import contextmanager

from app.core.redis_client import redis_client


class RedisDistributedLock:

    RELEASE_SCRIPT = """
    if redis.call('GET', KEYS[1]) == ARGV[1] then
        return redis.call('DEL', KEYS[1])
    end
    return 0
    """

    def __init__(self, timeout=30):
        self.timeout = timeout

    def acquire_lock(self, tenant_id: str, event_id: str):
        key = f"webhook_lock:{tenant_id}:{event_id}"
        lock_token = str(uuid.uuid4())

        acquired = redis_client.set(
            key,
            lock_token,
            nx=True,
            ex=self.timeout
        )

        if acquired:
            return key, lock_token

        return None

    def release_lock(self, lock_data):
        if not lock_data:
            return False

        key, lock_token = lock_data

        result = redis_client.eval(
            self.RELEASE_SCRIPT,
            1,
            key,
            lock_token
        )

        return bool(result)

    @contextmanager
    def lock(self, tenant_id: str, event_id: str):
        lock_data = self.acquire_lock(tenant_id, event_id)

        if not lock_data:
            raise RuntimeError("Webhook is already being processed")

        try:
            yield
        finally:
            self.release_lock(lock_data)


lock_service = RedisDistributedLock(timeout=30)
