
import unittest
import hmac
import hashlib

from app.core.security import verify_webhook_signature


class TestWebhookSecurity(unittest.TestCase):

    def test_valid_signature(self):
        payload = b'{"order_id": "ORD101"}'
        secret = "supplier_secret"

        signature = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).hexdigest()

        result = verify_webhook_signature(
            payload, secret, signature
        )

        self.assertTrue(result)

    def test_invalid_signature(self):
        payload = b'{"order_id": "ORD101"}'
        secret = "supplier_secret"
        wrong_signature = "invalid_signature"

        result = verify_webhook_signature(
            payload, secret, wrong_signature
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
