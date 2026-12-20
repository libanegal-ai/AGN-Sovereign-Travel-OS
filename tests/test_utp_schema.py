import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "protocol" / "agn-utp" / "schemas" / "message-envelope.schema.json"


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_required_envelope(envelope: dict) -> list[str]:
    schema = load_json(SCHEMA_PATH)
    errors = []

    for key in schema["required"]:
        if key not in envelope:
            errors.append(f"missing required property: {key}")

    for key in ("id", "type", "source", "correlationId", "schemaVersion"):
        if key in envelope and (not isinstance(envelope[key], str) or not envelope[key]):
            errors.append(f"{key} must be a non-empty string")

    if "schemaVersion" in envelope:
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", envelope["schemaVersion"]):
            errors.append("schemaVersion must use major.minor.patch format")

    if "timestamp" in envelope:
        if not isinstance(envelope["timestamp"], str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
            envelope["timestamp"],
        ):
            errors.append("timestamp must be an ISO-8601 UTC string")

    if "data" in envelope and not isinstance(envelope["data"], dict):
        errors.append("data must be an object")

    if "providerReferences" in envelope:
        refs = envelope["providerReferences"]
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref for ref in refs):
            errors.append("providerReferences must be an array of non-empty strings")

    return errors


def main() -> None:
    valid = {
        "id": "019b0000-0000-7000-8000-000000000001",
        "type": "agn.travel.journey.updated",
        "source": "provider:sandbox:transport",
        "correlationId": "journey-0001",
        "timestamp": "2026-12-20T00:00:00Z",
        "schemaVersion": "1.0.0",
        "data": {"journeyId": "journey-0001", "status": "estimated"},
        "consentReference": "consent-0001",
        "providerReferences": ["provider:booking:ABC123"],
    }

    invalid = {
        "id": "missing-the-rest",
        "schemaVersion": "latest",
        "data": [],
    }

    valid_errors = validate_required_envelope(valid)
    invalid_errors = validate_required_envelope(invalid)

    assert not valid_errors, f"valid envelope rejected: {valid_errors}"
    assert invalid_errors, "invalid envelope was unexpectedly accepted"

    schema = load_json(SCHEMA_PATH)
    assert schema["title"] == "AGN UTP Message Envelope"

    print("UTP envelope structural conformance checks passed")


if __name__ == "__main__":
    main()
