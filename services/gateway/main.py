import re
import uuid
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field
import jwt

from .store import Store, utc_now
from ..crypto.pqc import mlkem_status, mlkem_demo

app = FastAPI(
    title="AGN Mock UTP Gateway",
    version="0.1.0",
    description="Sandbox gateway for AGN interoperability and evidence workflows.",
)

store = Store()
JWT_SECRET = os.getenv("AGN_JWT_SECRET", "agn-sandbox-development-secret")
JWT_ISSUER = os.getenv("AGN_JWT_ISSUER", "agn-sandbox")


class UTPEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    type: str = Field(min_length=1)
    source: str = Field(min_length=1)
    correlationId: str = Field(min_length=1)
    timestamp: str
    schemaVersion: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    data: dict
    consentReference: str | None = None
    authorizationReference: str | None = None
    providerReferences: list[str] | None = None
    traceContext: dict | None = None

    def validate_timestamp(self) -> None:
        if not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
            self.timestamp,
        ):
            raise ValueError("timestamp must be UTC ISO-8601")


class JourneyCreate(BaseModel):
    travellerName: str = Field(min_length=1)
    origin: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    consentReference: str = Field(min_length=1)


class JourneyAction(BaseModel):
    status: Literal[
        "estimated",
        "predicted",
        "recommended",
        "submitted",
        "humanApproved",
        "providerConfirmed",
        "executed",
        "blocked",
    ]
    evidence: str = Field(min_length=1)


class ConsentCreate(BaseModel):
    subject: str = Field(min_length=1)
    scope: str = Field(min_length=1)
    evidence: str = Field(min_length=1)


class TokenRequest(BaseModel):
    grant_type: Literal["client_credentials"] = "client_credentials"
    client_id: str = Field(min_length=1)
    scope: str = "journey.read journey.write consent.write audit.read"


def require_sandbox_authorization(authorization: str | None = Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")
        try:
            claims = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"],
                audience="agn-sandbox",
                issuer=JWT_ISSUER,
            )
            subject = claims.get("sub")
            if not subject:
                raise HTTPException(status_code=401, detail="invalid token subject")
            return subject
        except jwt.InvalidTokenError as exc:
            raise HTTPException(status_code=401, detail="invalid or expired sandbox token") from exc

    required = os.getenv("AGN_SANDBOX_TOKEN")
    if required:
        raise HTTPException(status_code=401, detail="sandbox bearer token required")
    return "sandbox-operator"


@app.get("/health")
def health():
    return {"status": "ok", "service": "agn-mock-gateway", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/v1/crypto/pqc/status")
def pqc_status():
    return mlkem_status().__dict__


@app.post("/v1/crypto/pqc/demo")
def pqc_demo(actor: str = Depends(require_sandbox_authorization)):
    result = mlkem_demo()
    store.add_audit(
        "pqc_demo",
        "crypto",
        "ML-KEM-768",
        result.detail or "PQC demonstration executed",
        actor,
    )
    return result.__dict__


@app.get("/.well-known/openid-configuration")
def oidc_configuration():
    return {
        "issuer": JWT_ISSUER,
        "token_endpoint": "/v1/identity/token",
        "jwks_uri": "/v1/identity/jwks",
        "grant_types_supported": ["client_credentials"],
        "scopes_supported": [
            "journey.read",
            "journey.write",
            "consent.write",
            "audit.read",
        ],
        "token_endpoint_auth_methods_supported": ["client_secret_post"],
    }


@app.post("/v1/identity/token")
def issue_sandbox_token(request: TokenRequest):
    now = datetime.now(timezone.utc)
    scopes = sorted(set(request.scope.split()))
    claims = {
        "iss": JWT_ISSUER,
        "aud": "agn-sandbox",
        "sub": request.client_id,
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "scope": " ".join(scopes),
    }
    token = jwt.encode(claims, JWT_SECRET, algorithm="HS256")
    store.add_audit(
        "issue_token",
        "identity",
        request.client_id,
        "Sandbox OIDC client_credentials token issued",
        request.client_id,
    )
    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": 1800,
        "scope": " ".join(scopes),
    }


@app.get("/v1/identity/jwks")
def sandbox_jwks():
    return {
        "keys": [
            {
                "kty": "oct",
                "kid": "agn-sandbox-hs256",
                "alg": "HS256",
                "use": "sig",
            }
        ]
    }


@app.post("/v1/utp/messages", status_code=202)
def submit_message(envelope: UTPEnvelope, actor: str = Depends(require_sandbox_authorization)):
    try:
        envelope.validate_timestamp()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if envelope.providerReferences:
        for ref in envelope.providerReferences:
            if not ref:
                raise HTTPException(status_code=422, detail="providerReferences cannot contain empty values")

    record = envelope.model_dump()
    record["receivedAt"] = utc_now()
    record["status"] = "accepted"
    with store.lock, store.connect() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO utp_messages (id, envelope_json, status, received_at) VALUES (?, ?, ?, ?)",
            (envelope.id, json.dumps(record), "accepted", record["receivedAt"]),
        )
    store.add_audit("submit", "utp_message", envelope.id, "UTP envelope accepted in sandbox", actor)
    return {"id": envelope.id, "status": "accepted"}


@app.get("/v1/utp/messages")
def list_messages():
    with store.connect() as connection:
        rows = connection.execute("SELECT envelope_json FROM utp_messages ORDER BY received_at DESC").fetchall()
    items = [json.loads(row["envelope_json"]) for row in rows]
    return {"items": items, "count": len(items)}


@app.post("/v1/journeys", status_code=201)
def create_journey(payload: JourneyCreate, actor: str = Depends(require_sandbox_authorization)):
    journey_id = str(uuid.uuid4())
    journey = {
        "id": journey_id,
        "travellerName": payload.travellerName,
        "origin": payload.origin,
        "destination": payload.destination,
        "consentReference": payload.consentReference,
        "status": "estimated",
        "events": [
            {
                "status": "estimated",
                "evidence": "Sandbox journey created",
                "timestamp": utc_now(),
            }
        ],
    }
    with store.lock, store.connect() as connection:
        connection.execute(
            """INSERT INTO journeys
               (id, traveller_name, origin, destination, consent_reference, status, events_json, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                journey_id,
                journey["travellerName"],
                journey["origin"],
                journey["destination"],
                journey["consentReference"],
                "estimated",
                json.dumps(journey["events"]),
                utc_now(),
            ),
        )
    store.add_audit("create", "journey", journey_id, "Sandbox journey created", actor)
    return journey


@app.get("/v1/journeys")
def list_journeys():
    with store.connect() as connection:
        rows = connection.execute("SELECT * FROM journeys ORDER BY updated_at DESC").fetchall()
    items = []
    for row in rows:
        items.append({
            "id": row["id"],
            "travellerName": row["traveller_name"],
            "origin": row["origin"],
            "destination": row["destination"],
            "consentReference": row["consent_reference"],
            "status": row["status"],
            "events": json.loads(row["events_json"]),
        })
    return {"items": items, "count": len(items)}


@app.patch("/v1/journeys/{journey_id}")
def update_journey(
    journey_id: str,
    action: JourneyAction,
    actor: str = Depends(require_sandbox_authorization),
):
    with store.connect() as connection:
        row = connection.execute("SELECT * FROM journeys WHERE id = ?", (journey_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="journey not found")

    events = json.loads(row["events_json"])
    events.append(
        {
            "status": action.status,
            "evidence": action.evidence,
            "timestamp": utc_now(),
        }
    )
    with store.lock, store.connect() as connection:
        connection.execute(
            "UPDATE journeys SET status = ?, events_json = ?, updated_at = ? WHERE id = ?",
            (action.status, json.dumps(events), utc_now(), journey_id),
        )
    store.add_audit("transition", "journey", journey_id, action.evidence, actor)
    journey = {
        "id": row["id"],
        "travellerName": row["traveller_name"],
        "origin": row["origin"],
        "destination": row["destination"],
        "consentReference": row["consent_reference"],
        "status": action.status,
        "events": events,
    }
    return journey


@app.post("/v1/consents", status_code=201)
def create_consent(payload: ConsentCreate, actor: str = Depends(require_sandbox_authorization)):
    consent_id = str(uuid.uuid4())
    created_at = utc_now()
    with store.lock, store.connect() as connection:
        connection.execute(
            """INSERT INTO consents
               (id, subject, scope, status, evidence, created_at, revoked_at)
               VALUES (?, ?, ?, ?, ?, ?, NULL)""",
            (consent_id, payload.subject, payload.scope, "active", payload.evidence, created_at),
        )
    store.add_audit("grant", "consent", consent_id, payload.evidence, actor)
    return {
        "id": consent_id,
        "subject": payload.subject,
        "scope": payload.scope,
        "status": "active",
        "evidence": payload.evidence,
        "createdAt": created_at,
    }


@app.post("/v1/consents/{consent_id}/revoke")
def revoke_consent(consent_id: str, evidence: str, actor: str = Depends(require_sandbox_authorization)):
    revoked_at = utc_now()
    with store.lock, store.connect() as connection:
        row = connection.execute("SELECT id FROM consents WHERE id = ?", (consent_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="consent not found")
        connection.execute(
            "UPDATE consents SET status = 'revoked', revoked_at = ? WHERE id = ?",
            (revoked_at, consent_id),
        )
    store.add_audit("revoke", "consent", consent_id, evidence, actor)
    return {"id": consent_id, "status": "revoked", "revokedAt": revoked_at}


@app.get("/v1/audit")
def list_audit():
    with store.connect() as connection:
        rows = connection.execute("SELECT * FROM audit_events ORDER BY sequence ASC").fetchall()
    items = [dict(row) for row in rows]
    return {
        "items": items,
        "count": len(items),
        "chainValid": store.verify_audit_chain(),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AGN Sandbox</title>
  <style>
    :root { color-scheme: dark; --cyan:#65e3ff; --gold:#f6c768; --ink:#07111f; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:linear-gradient(135deg,#07111f,#10243a); color:#eef7ff; }
    main { max-width:980px; margin:auto; padding:48px 24px; }
    .hero { border:1px solid #244764; border-radius:24px; padding:40px; background:#0b1a2bcc; box-shadow:0 24px 80px #0005; }
    h1 { margin:0 0 8px; font-size:clamp(42px,8vw,84px); letter-spacing:-0.05em; }
    .tag { color:var(--cyan); font-weight:800; letter-spacing:.12em; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin-top:24px; }
    .card { border:1px solid #244764; border-radius:16px; padding:20px; background:#0d2033; }
    .card strong { color:var(--gold); }
    form { display:grid; gap:12px; margin-top:24px; }
    input,button { border-radius:10px; padding:12px; border:1px solid #385772; font:inherit; }
    input { background:#091727; color:white; }
    button { background:var(--cyan); color:#06101a; font-weight:800; cursor:pointer; }
  </style>
</head>
<body>
<main>
  <section class="hero">
    <div class="tag">Aegis Global Nomad · Sandbox</div>
    <h1>AGN 11.0</h1>
    <p>Universal Travel Protocol gateway, journey evidence, and human-controlled orchestration.</p>
    <div class="grid">
      <div class="card"><strong>CONNECT</strong><p>UTP message acceptance and provider references.</p></div>
      <div class="card"><strong>INTELLIGENCE</strong><p>Journey records with traceable status events.</p></div>
      <div class="card"><strong>ORCHESTRATION</strong><p>Evidence and approval-aware state transitions.</p></div>
    </div>
  </section>
  <section class="card">
    <h2>Create sandbox journey</h2>
    <form id="journey-form">
      <input name="travellerName" placeholder="Traveller name" required>
      <input name="origin" placeholder="Origin" required>
      <input name="destination" placeholder="Destination" required>
      <input name="consentReference" placeholder="Consent reference" required>
      <button type="submit">Create journey</button>
    </form>
    <pre id="result">Status: waiting</pre>
  </section>
</main>
<script>
document.querySelector('#journey-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget));
  const response = await fetch('/v1/journeys', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
  });
  document.querySelector('#result').textContent = await response.text();
});
</script>
</body>
</html>"""
    )
