# AGN Implementation Evidence Register

## Status Rules

| Status | Evidence Required |
|---|---|
| PROPOSED | Design or specification artifact |
| IN_PROGRESS | Tracked implementation and test work |
| IMPLEMENTED | Source code and passing component tests |
| INTEGRATED | Dependencies connected and passing integration tests |
| ACCEPTED | Acceptance criteria and recorded review evidence |
| PROVIDER_CONFIRMED | Authoritative provider confirmation for a specific transaction or event |

## Repository Baseline

| Component | Status | Evidence |
|---|---|---|
| UTP specification | PROPOSED | `protocol/agn-utp/specification/UTP-SPECIFICATION.md` |
| UTP envelope schema | PROPOSED | `protocol/agn-utp/schemas/message-envelope.schema.json` |
| UTP structural conformance test | IMPLEMENTED | `tests/test_utp_schema.py` |
| CI validation workflow | IMPLEMENTED | `.github/workflows/ci.yml` |
| Mock OpenAPI gateway contract | IMPLEMENTED | `protocol/agn-utp/openapi.yaml` |
| Sandbox API and dashboard | IMPLEMENTED | `services/gateway/main.py` |
| Sandbox Docker deployment | IMPLEMENTED | `Dockerfile`, `docker-compose.yml` |
| Sandbox API test suite | IMPLEMENTED | `tests/test_gateway.py` |
| Persistent SQLite sandbox state | IMPLEMENTED | `Store` and Docker volume |
| Consent grant and revocation records | IMPLEMENTED | `/v1/consents` endpoints |
| Hash-linked audit evidence | IMPLEMENTED | `/v1/audit` and `store.verify_audit_chain()` |
| Sandbox bearer authorization | IMPLEMENTED | `AGN_SANDBOX_TOKEN` environment variable |
| Mock OIDC client-credentials issuer | IMPLEMENTED | `/.well-known/openid-configuration` and `/v1/identity/token` |
| Post-quantum KEM module | IN_PROGRESS | `services/crypto/pqc.py`; native liboqs runtime is optional |
| Provider integrations | PROPOSED | No provider access or acceptance evidence |

No item may advance without traceable evidence. Mock behaviour is not proof of production provider connectivity.
