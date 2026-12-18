
import time
from collections import defaultdict

from app.core.redis_client import redis_client


class TokenBucketRateLimiter:
    """
    In-memory token bucket retained for unit testing.
    """

    def __init__(self, capacity=5, refill_rate=1):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.buckets = defaultdict(
            lambda: {
                "tokens": capacity,
                "last_refill": time.time()
            }
        )

    def allow_request(self, tenant_id: str) -> bool:
        bucket = self.buckets[tenant_id]

        current_time = time.time()
        elapsed = current_time - bucket["last_refill"]

        bucket["tokens"] = min(
            self.capacity,
            bucket["tokens"] + elapsed * self.refill_rate
        )

        bucket["last_refill"] = current_time

        if bucket["tokens"] >= 1:
            bucket["tokens"] -= 1
            return True

        return False


class RedisTokenBucketRateLimiter:
    """
    Redis-based distributed token bucket rate limiter.
    All application instances share the same tenant bucket.
    """

    LUA_SCRIPT = """
    local key = KEYS[1]
    local capacity = tonumber(ARGV[1])
    local refill_rate = tonumber(ARGV[2])

    local redis_time = redis.call('TIME')
    local now = tonumber(redis_time[1]) +
                tonumber(redis_time[2]) / 1000000

    local values = redis.call(
        'HMGET', key, 'tokens', 'last_refill'
    )

    local tokens = tonumber(values[1])
    local last_refill = tonumber(values[2])

    if tokens == nil then
        tokens = capacity
        last_refill = now
    end

    local elapsed = math.max(0, now - last_refill)

    tokens = math.min(
        capacity,
        tokens + elapsed * refill_rate
    )

    local allowed = 0

    if tokens >= 1 then
        tokens = tokens - 1
        allowed = 1
    end

    redis.call(
        'HSET', key,
        'tokens', tokens,
        'last_refill', now
    )

    redis.call('EXPIRE', key, 3600)

    return allowed
    """

    def __init__(self, capacity=5, refill_rate=1):
        if capacity <= 0 or refill_rate <= 0:
            raise ValueError("Capacity and refill rate must be positive")

        self.capacity = capacity
        self.refill_rate = refill_rate

    def allow_request(self, tenant_id: str) -> bool:
        key = f"rate_limit:{tenant_id}"

        result = redis_client.eval(
            self.LUA_SCRIPT,
            1,
            key,
            self.capacity,
            self.refill_rate
        )

        return bool(result)


# The API uses Redis. Unit tests can still use the in-memory class.
rate_limiter = RedisTokenBucketRateLimiter(
    capacity=5,
    refill_rate=1
)
