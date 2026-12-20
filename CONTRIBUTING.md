# Contributing to AGN

Thank you for contributing to Aegis Global Nomad.

## Scope

Contributions are welcome for specifications, schemas, adapters, identity and consent controls, tests, documentation, and mock integrations.

## Before You Start

1. Read `README.md` and the relevant specification.
2. Label changes as `PROPOSED`, `IN_PROGRESS`, `IMPLEMENTED`, `INTEGRATED`, `ACCEPTED`, or `PROVIDER_CONFIRMED` only when evidence supports the status.
3. Use mock or sandbox systems for travel operations.
4. Do not submit consequential bookings, cancellations, refunds, or identity changes without explicit provider authorisation.

## Development Workflow

```bash
git switch -c feature/your-change
# Make focused changes
git add .
git diff --cached
git commit -m "feat: describe the change"
git push origin feature/your-change
```

Open a pull request with:

- Purpose and affected components
- Relevant design decisions
- Test results and acceptance evidence
- Security, privacy, and provider assumptions
- Backward compatibility considerations

## Requirements

- Keep changes focused and documented.
- Add automated tests for implemented behaviour.
- Never commit secrets, API keys, personal data, or provider credentials.
- Do not claim international standard adoption or provider confirmation.
- Treat all external providers and standards as independently owned.

## Pull Request Review

Maintainers may request specification changes, tests, threat analysis, or evidence. Changes that affect permissions, financial workflows, identity, or consequential actions require explicit security and approval review.

## Contact

- Founder: Liban Egal
- Email: egalliban0@gmail.com
- Organisation: Axis Ledger Lab Ltd, United Kingdom
