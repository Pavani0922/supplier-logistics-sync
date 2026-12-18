
import unittest
from unittest.mock import patch

from app.services.token_service import TokenService


class TestTokenService(unittest.TestCase):

    def setUp(self):
        self.service = TokenService()

    def test_token_generation(self):
        token = self.service.get_access_token("tenant_001")

        self.assertIsNotNone(token)
        self.assertEqual(len(token), 43)

    def test_token_reuse(self):
        token1 = self.service.get_access_token("tenant_001")
        token2 = self.service.get_access_token("tenant_001")

        self.assertEqual(token1, token2)

    def test_different_tenants_get_different_tokens(self):
        token1 = self.service.get_access_token("tenant_001")
        token2 = self.service.get_access_token("tenant_002")

        self.assertNotEqual(token1, token2)

    def test_expired_token_refresh(self):
        with patch("app.services.token_service.time.time") as mock_time:
            mock_time.return_value = 1000

            token1 = self.service.get_access_token("tenant_001")

            mock_time.return_value = 5000

            token2 = self.service.get_access_token("tenant_001")

        self.assertNotEqual(token1, token2)


if __name__ == "__main__":
    unittest.main()
