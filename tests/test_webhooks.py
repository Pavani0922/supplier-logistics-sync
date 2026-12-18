
import unittest
import json
import hmac
import hashlib

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.api import webhooks
from app.db.database import Base, get_db


# In-memory test database
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


class TestWebhookAPI(unittest.TestCase):

    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        self.client = TestClient(app)

        self.tenant_id = "tenant_001"
        self.secret = "supplier_secret_001"

        self.headers = {
            "x-tenant-id": self.tenant_id,
            "Content-Type": "application/json"
        }

        self.payload = {
            "event_id": "TEST1001",
            "event_type": "order.created",
            "sku": "SKU101",
            "shipment_id": "SHIP101"
        }

        self.json_payload = json.dumps(
            self.payload,
            separators=(",", ":")
        ).encode("utf-8")

        self.signature = hmac.new(
            self.secret.encode("utf-8"),
            self.json_payload,
            hashlib.sha256
        ).hexdigest()

        self.headers["x-signature"] = self.signature

        self.lock_patch = unittest.mock.patch.object(
            webhooks.lock_service,
            "acquire_lock",
            return_value=("test-lock", "test-token")
        )

        self.release_patch = unittest.mock.patch.object(
            webhooks.lock_service,
            "release_lock",
            return_value=True
        )

        self.rate_patch = unittest.mock.patch.object(
            webhooks.rate_limiter,
            "allow_request",
            return_value=True
        )

        self.token_patch = unittest.mock.patch.object(
            webhooks.token_service,
            "get_access_token",
            return_value="test-access-token"
        )

        self.queue_patch = unittest.mock.patch.object(
            webhooks.webhook_queue,
            "enqueue",
            return_value=True
        )

        self.lock_patch.start()
        self.release_patch.start()
        self.rate_patch.start()
        self.token_patch.start()
        self.queue_patch.start()

    def tearDown(self):
        self.lock_patch.stop()
        self.release_patch.stop()
        self.rate_patch.stop()
        self.token_patch.stop()
        self.queue_patch.stop()

        self.client.close()

    def test_valid_webhook(self):
        response = self.client.post(
            "/webhooks/supplier",
            content=self.json_payload,
            headers=self.headers
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["status"], "queued")

    def test_invalid_signature(self):
        invalid_headers = self.headers.copy()
        invalid_headers["x-signature"] = "invalid_signature"

        response = self.client.post(
            "/webhooks/supplier",
            content=self.json_payload,
            headers=invalid_headers
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json()["detail"],
            "Invalid webhook signature"
        )

    def test_duplicate_webhook(self):
        first_response = self.client.post(
            "/webhooks/supplier",
            content=self.json_payload,
            headers=self.headers
        )

        second_response = self.client.post(
            "/webhooks/supplier",
            content=self.json_payload,
            headers=self.headers
        )

        self.assertEqual(first_response.status_code, 202)
        self.assertEqual(second_response.status_code, 202)

        self.assertEqual(
            second_response.json()["status"],
            "duplicate"
        )

    def test_xml_webhook(self):
        xml_payload = (
            b"<order>"
            b"<event_id>XML1001</event_id>"
            b"<event_type>order.created</event_type>"
            b"<sku>SKU101</sku>"
            b"<shipment_id>SHIP101</shipment_id>"
            b"</order>"
        )

        xml_signature = hmac.new(
            self.secret.encode("utf-8"),
            xml_payload,
            hashlib.sha256
        ).hexdigest()

        xml_headers = {
            "x-tenant-id": self.tenant_id,
            "x-signature": xml_signature,
            "Content-Type": "application/xml"
        }

        response = self.client.post(
            "/webhooks/supplier",
            content=xml_payload,
            headers=xml_headers
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["status"], "queued")


if __name__ == "__main__":
    unittest.main()
