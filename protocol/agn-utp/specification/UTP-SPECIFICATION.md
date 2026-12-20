# Universal Travel Protocol (UTP)

**Status:** PROPOSED

## Overview

The Universal Travel Protocol (UTP) is an AGN-proposed interoperability specification for structured travel information and events. UTP is not currently an adopted international standard and may complement existing standards such as IATA NDC, IATA ONE Order, OpenTravel, GTFS, REST, webhooks, OAuth 2.1, and OpenID Connect.

## Scope

UTP defines a proposed:

- Message envelope
- Canonical resource model
- Provider identity reference
- Correlation identifier
- Consent reference
- Authorisation reference
- Version identifier
- Event timestamp
- Transaction state
- Error and reconciliation model

## Envelope Requirements

Every UTP message should carry:

- `id`: globally unique message identifier
- `type`: event or resource type
- `source`: authoritative source identity
- `correlationId`: workflow correlation identifier
- `timestamp`: UTC creation timestamp
- `schemaVersion`: UTP schema version
- `data`: message payload

Optional fields include:

- `consentReference`
- `authorizationReference`
- `providerReferences`
- `traceContext`

## Outcome States

UTP implementations must distinguish:

- `estimated`
- `predicted`
- `recommended`
- `submitted`
- `humanApproved`
- `providerConfirmed`
- `executed`
- `blocked`

A submitted or approved action must not be reported as provider-confirmed until an authoritative provider confirmation is recorded.

## Security Requirements

- Authenticate sender and recipient identities.
- Authorise every operation and data scope.
- Verify consent and replay protection.
- Encrypt data in transit and at rest.
- Preserve audit and reconciliation evidence.
- Apply least-privilege access.

## Conformance

Conformance claims require automated schema validation, source and provider identity tests, state-transition tests, security tests, and traceable acceptance evidence.
