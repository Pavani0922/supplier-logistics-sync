
import unittest
from unittest.mock import patch

from app.services.rate_limiter import TokenBucketRateLimiter


class TestRateLimiter(unittest.TestCase):

    def test_allows_requests_within_capacity(self):
        limiter = TokenBucketRateLimiter(capacity=5, refill_rate=1)

        for _ in range(5):
            self.assertTrue(limiter.allow_request("tenant_001"))

    def test_blocks_requests_after_capacity(self):
        limiter = TokenBucketRateLimiter(capacity=5, refill_rate=1)

        for _ in range(5):
            limiter.allow_request("tenant_001")

        self.assertFalse(limiter.allow_request("tenant_001"))

    def test_separate_tenant_buckets(self):
        limiter = TokenBucketRateLimiter(capacity=1, refill_rate=1)

        self.assertTrue(limiter.allow_request("tenant_001"))
        self.assertTrue(limiter.allow_request("tenant_002"))

    def test_refills_tokens(self):
        limiter = TokenBucketRateLimiter(capacity=1, refill_rate=1)

        with patch("app.services.rate_limiter.time.time") as mock_time:
            mock_time.return_value = 1000
            self.assertTrue(limiter.allow_request("tenant_001"))

            mock_time.return_value = 1002
            self.assertTrue(limiter.allow_request("tenant_001"))


if __name__ == "__main__":
    unittest.main()
