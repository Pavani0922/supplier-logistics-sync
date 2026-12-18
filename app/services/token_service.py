
import os
import time
import secrets
import threading
from typing import Dict

from dotenv import load_dotenv

load_dotenv()


class MockOAuth2Provider:
    """
    Simulates an OAuth2 token endpoint.
    Replace with the supplier's real OAuth2 API in production.
    """

    def request_access_token(
        self,
        tenant_id: str,
        client_id: str,
        client_secret: str
    ) -> dict:
        if not client_id or not client_secret:
            raise ValueError("OAuth2 client credentials are required")

        return {
            "access_token": secrets.token_urlsafe(32),
            "token_type": "Bearer",
            "expires_in": 3600
        }


class TokenService:

    def __init__(self, provider=None, refresh_buffer=60):
        self.provider = provider or MockOAuth2Provider()
        self.refresh_buffer = refresh_buffer
        self.tokens: Dict[str, dict] = {}
        self.lock = threading.Lock()

        self.credentials = {
            "tenant_001": {
                "client_id": os.getenv("TENANT_001_CLIENT_ID"),
                "client_secret": os.getenv("TENANT_001_CLIENT_SECRET")
            },
            "tenant_002": {
                "client_id": os.getenv("TENANT_002_CLIENT_ID"),
                "client_secret": os.getenv("TENANT_002_CLIENT_SECRET")
            },
            "tenant_003": {
                "client_id": os.getenv("TENANT_003_CLIENT_ID"),
                "client_secret": os.getenv("TENANT_003_CLIENT_SECRET")
            }
        }

    def get_access_token(self, tenant_id: str) -> str:
        with self.lock:
            token_data = self.tokens.get(tenant_id)

            if (
                token_data
                and token_data["expires_at"] > time.time() + self.refresh_buffer
            ):
                return token_data["access_token"]

            credentials = self.credentials.get(tenant_id)

            if not credentials:
                raise ValueError("Unknown tenant")

            response = self.provider.request_access_token(
                tenant_id,
                credentials["client_id"],
                credentials["client_secret"]
            )

            expires_in = int(response.get("expires_in", 3600))

            if expires_in <= 0 or not response.get("access_token"):
                raise ValueError("Invalid OAuth2 token response")

            self.tokens[tenant_id] = {
                "access_token": response["access_token"],
                "token_type": response.get("token_type", "Bearer"),
                "expires_at": time.time() + expires_in
            }

            return response["access_token"]

    def refresh_token(self, tenant_id: str) -> str:
        with self.lock:
            self.tokens.pop(tenant_id, None)

        return self.get_access_token(tenant_id)


token_service = TokenService()
