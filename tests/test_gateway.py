from fastapi.testclient import TestClient

from services.gateway.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_complete_journey_workflow():
    created = client.post(
        "/v1/journeys",
        json={
            "travellerName": "Sandbox Traveller",
            "origin": "London",
            "destination": "Nairobi",
            "consentReference": "consent-test-001",
        },
    )
    assert created.status_code == 201
    journey = created.json()

    updated = client.patch(
        f"/v1/journeys/{journey['id']}",
        json={"status": "humanApproved", "evidence": "Human approval recorded in sandbox"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "humanApproved"
    assert updated.json()["events"][-1]["evidence"] == "Human approval recorded in sandbox"


def test_utp_message_acceptance():
    response = client.post(
        "/v1/utp/messages",
        json={
            "id": "019b0000-0000-7000-8000-000000000002",
            "type": "agn.travel.journey.updated",
            "source": "provider:sandbox:transport",
            "correlationId": "journey-test-002",
            "timestamp": "2026-12-20T00:00:00Z",
            "schemaVersion": "1.0.0",
            "data": {"journeyId": "journey-test-002", "status": "estimated"},
            "consentReference": "consent-test-002",
            "providerReferences": ["provider:booking:TEST123"],
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"


def test_invalid_utp_message_rejected():
    response = client.post(
        "/v1/utp/messages",
        json={
            "id": "missing",
            "schemaVersion": "latest",
            "data": [],
        },
    )
    assert response.status_code == 422


def test_consent_and_hash_chain():
    consent = client.post(
        "/v1/consents",
        json={
            "subject": "sandbox-traveller",
            "scope": "journey.read",
            "evidence": "Explicit sandbox consent recorded",
        },
    )
    assert consent.status_code == 201
    assert consent.json()["status"] == "active"

    audit = client.get("/v1/audit")
    assert audit.status_code == 200
    assert audit.json()["chainValid"] is True
    assert audit.json()["count"] >= 1


def test_oidc_client_credentials_token():
    token_response = client.post(
        "/v1/identity/token",
        json={
            "grant_type": "client_credentials",
            "client_id": "agn-demo-client",
            "scope": "journey.write audit.read",
        },
    )
    assert token_response.status_code == 200
    token = token_response.json()["access_token"]

    journey = client.post(
        "/v1/journeys",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "travellerName": "OIDC Traveller",
            "origin": "London",
            "destination": "Tokyo",
            "consentReference": "consent-oidc-001",
        },
    )
    assert journey.status_code == 201


def test_pqc_status_is_explicit():
    response = client.get("/v1/crypto/pqc/status")
    assert response.status_code == 200
    body = response.json()
    assert body["algorithm"] == "ML-KEM-768"
    assert isinstance(body["enabled"], bool)
