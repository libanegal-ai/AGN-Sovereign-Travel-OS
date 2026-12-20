import base64
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class PQCResult:
    enabled: bool
    algorithm: str
    public_key: Optional[str] = None
    ciphertext: Optional[str] = None
    shared_secret_length: Optional[int] = None
    detail: Optional[str] = None


def mlkem_status() -> PQCResult:
    try:
        import oqs
    except ImportError:
        return PQCResult(
            enabled=False,
            algorithm="ML-KEM-768",
            detail="liboqs-python is not installed",
        )

    try:
        mechanisms = oqs.get_enabled_kem_mechanisms()
    except Exception as exc:
        return PQCResult(
            enabled=False,
            algorithm="ML-KEM-768",
            detail=f"liboqs runtime unavailable: {exc}",
        )

    if "ML-KEM-768" not in mechanisms:
        return PQCResult(
            enabled=False,
            algorithm="ML-KEM-768",
            detail="ML-KEM-768 is not enabled by the installed liboqs runtime",
        )

    return PQCResult(
        enabled=True,
        algorithm="ML-KEM-768",
        detail="ML-KEM-768 is enabled",
    )


def mlkem_demo() -> PQCResult:
    status = mlkem_status()
    if not status.enabled:
        return status

    import oqs

    with oqs.KeyEncapsulation("ML-KEM-768") as kem:
        public_key = kem.generate_keypair()
        ciphertext, shared_secret = kem.encap_secret(public_key)
        decapsulated_secret = kem.decap_secret(ciphertext)

    if shared_secret != decapsulated_secret:
        return PQCResult(
            enabled=False,
            algorithm="ML-KEM-768",
            detail="ML-KEM encapsulation and decapsulation did not match",
        )

    return PQCResult(
        enabled=True,
        algorithm="ML-KEM-768",
        public_key=base64.b64encode(public_key).decode("ascii"),
        ciphertext=base64.b64encode(ciphertext).decode("ascii"),
        shared_secret_length=len(shared_secret),
        detail="Encapsulation and decapsulation succeeded",
    )
