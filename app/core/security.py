
import hmac
import hashlib


def verify_webhook_signature(
    payload: bytes,
    secret: str,
    received_signature: str
) -> bool:

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(
        expected_signature,
        received_signature
    )
