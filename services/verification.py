import hashlib
import secrets


def generate_verification_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_verification_code(code: str) -> str:
    return hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()


def verify_verification_code(
    code: str,
    expected_hash: str,
) -> bool:
    actual_hash = hash_verification_code(code)

    return secrets.compare_digest(
        actual_hash,
        expected_hash,
    )