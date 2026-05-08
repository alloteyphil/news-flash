# ADR-0002: Thin routers, deep services

## Status

Accepted (Phase 1).

## Context

A common FastAPI pattern is to put DB queries directly in the route
handler. That keeps individual files short but tends to:

- Spread schema knowledge across every endpoint.
- Couple HTTP error mapping to query construction.
- Make services impossible to reuse from non-HTTP entry points (CLI
  seeds, schedulers, tests).

## Decision

Persistence logic lives in [`backend/crud.py`](../../backend/crud.py)
as plain functions over `Session`. Persistence raises
`NotFoundError` / `ConflictError` instead of HTTP exceptions. Routers
in [`backend/routers/`](../../backend/routers) are thin: they translate
HTTP <-> service calls and translate domain exceptions to status codes
with a `detail` field. The seam is the `crud` interface, not the HTTP
URL.

## Consequences

- Tests can exercise behaviour through `crud` directly without spinning
  up FastAPI for unit-level checks.
- The scheduler and seed script reuse the same persistence interface.
- Routers stay small enough to read at a glance. The Phase 1 routers
  are all under 50 lines.

## Alternatives considered

- **Inline DB calls in handlers.** Faster to scaffold, but pays back
  poorly the moment a second caller appears. Rejected.
- **Repository pattern with classes per entity.** More machinery than
  this small domain needs in Phase 1. Revisit if persistence grows
  complex.
