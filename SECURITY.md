# Security Policy

## Supported Status

AGN is a proposed engineering baseline. It is not currently a production-certified security platform. Implemented components will have their supported versions documented separately.

## Reporting a Vulnerability

Report suspected vulnerabilities privately to:

- **Liban Egal**
- **Email:** egalliban0@gmail.com
- **Organisation:** Axis Ledger Lab Ltd, United Kingdom

Please include:

- Affected component and version or commit
- Reproduction steps
- Impact assessment
- Relevant logs or evidence with secrets removed
- Suggested remediation, if available

Do not disclose vulnerabilities publicly before coordinated remediation.

## Security Expectations

- OAuth 2.1 and OpenID Connect
- Role-based and attribute-based access control
- Least-privilege permissions
- Consent-aware data exchange
- Encryption in transit and at rest
- Secure secret and key management
- Key rotation and replay protection
- Audit logging and traceability
- Data minimisation and deletion controls
- Human approval for consequential actions
- Agent permission boundaries
- Transaction reconciliation
- Dependency and supply-chain validation

## Data Handling

Do not include real traveller identity, payment, passport, booking, refund, or provider credential data in issues, tests, logs, screenshots, or pull requests. Use synthetic or explicitly authorised sandbox data.

## Disclosure

The maintainers will assess reports, agree remediation timelines where possible, and credit reporters only with permission.
