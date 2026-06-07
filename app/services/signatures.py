import hashlib
import hmac


def build_signature(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def validate_signature(secret: str, body: bytes, signature: str | None) -> bool:
    if not signature:
        return False

    expected = build_signature(secret, body)
    clean_signature = signature.removeprefix("sha256=").strip()
    return hmac.compare_digest(expected, clean_signature)

