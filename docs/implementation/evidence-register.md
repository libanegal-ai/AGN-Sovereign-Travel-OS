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
| Mock OpenAPI gateway contract | PROPOSED | `protocol/agn-utp/openapi.yaml` |
| Identity and consent foundation | PROPOSED | Repository architecture only |
| Provider integrations | PROPOSED | No provider access or acceptance evidence |

No item may advance without traceable evidence. Mock behaviour is not proof of production provider connectivity.
