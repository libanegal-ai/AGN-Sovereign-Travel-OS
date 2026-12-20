import re
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(
    title="AGN Mock UTP Gateway",
    version="0.1.0",
    description="Sandbox gateway for AGN interoperability and evidence workflows.",
)

messages: dict[str, dict] = {}
journeys: dict[str, dict] = {}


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


@app.get("/health")
def health():
    return {"status": "ok", "service": "agn-mock-gateway", "time": datetime.now(timezone.utc).isoformat()}


@app.post("/v1/utp/messages", status_code=202)
def submit_message(envelope: UTPEnvelope):
    try:
        envelope.validate_timestamp()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if envelope.providerReferences:
        for ref in envelope.providerReferences:
            if not ref:
                raise HTTPException(status_code=422, detail="providerReferences cannot contain empty values")

    record = envelope.model_dump()
    record["receivedAt"] = datetime.now(timezone.utc).isoformat()
    record["status"] = "accepted"
    messages[envelope.id] = record
    return {"id": envelope.id, "status": "accepted"}


@app.get("/v1/utp/messages")
def list_messages():
    return {"items": list(messages.values()), "count": len(messages)}


@app.post("/v1/journeys", status_code=201)
def create_journey(payload: JourneyCreate):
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
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ],
    }
    journeys[journey_id] = journey
    return journey


@app.get("/v1/journeys")
def list_journeys():
    return {"items": list(journeys.values()), "count": len(journeys)}


@app.patch("/v1/journeys/{journey_id}")
def update_journey(journey_id: str, action: JourneyAction):
    if journey_id not in journeys:
        raise HTTPException(status_code=404, detail="journey not found")

    journey = journeys[journey_id]
    journey["status"] = action.status
    journey["events"].append(
        {
            "status": action.status,
            "evidence": action.evidence,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    return journey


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
