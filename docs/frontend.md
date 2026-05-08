# Frontend (Phase 3+)

The frontend is a small Vite + React 19 app. This document captures the
intended architecture so implementation in Phase 3 has a clear contract.

## Scope

- A dashboard that shows the latest digest.
- A settings screen that manages topics and feeds.
- A manual "Generate digest" button that triggers the backend pipeline.
- An editorial visual identity — hand-written CSS, no UI kit.

## Routing

Routes are file-based via [TanStack Router](https://tanstack.com/router):

| File | Path | Purpose |
|------|------|---------|
| `src/routes/__root.tsx` | — | Persistent layout: header, nav, footer. |
| `src/routes/index.tsx` | `/` | Digest dashboard. |
| `src/routes/settings.tsx` | `/settings` | Topic and feed management. |

Internal navigation always uses `<Link>` from TanStack Router. Plain
`<a>` is reserved for external links.

## Data layer

Every API call goes through TanStack Query — never a raw `fetch` inside
a component. The contract:

- `useQuery` for reads. Always render explicit loading, error, and
  empty states.
- `useMutation` for writes. After success, invalidate the relevant
  query keys.
- Query keys are arrays, scoped tightly:
  - `["digest", "latest"]`
  - `["topics"]`
  - `["feeds", topicId]`
- `staleTime: 1000 * 60 * 5` for digest queries — they update at most
  once a day, no need to refetch on every focus.

The HTTP client lives in `src/api/client.ts` and wraps fetch with typed
helpers (`getLatestDigest()`, `createTopic()`, ...).

## Component layout

```
src/components/
  DigestCard.tsx     # one cluster: headline + bullets
  TopicChip.tsx      # pill for a topic, used as a filter
  FilterBar.tsx      # row of TopicChips + state
  FeedForm.tsx       # add a new feed
```

Each component stays under ~80 lines. When it grows, split.

## Visual direction

The brief is "editorial and distinctive". Practical guardrails:

- Strong typography — a serif for headlines, a clean sans for body.
- Generous vertical rhythm. Don't pack the page edge to edge.
- Colour is functional, not decorative. Use accent colour sparingly.
- Mobile is a real layout, not a squished desktop.

Layout fidelity is verified during Phase 3 with the
[`frontend-design`](https://) and `web-design-guidelines` skills.

## Build & dev

```bash
pnpm install
pnpm --filter frontend dev    # vite dev server, default :5173
pnpm --filter frontend build  # production build
```

The dev server proxies `/api/*` to the backend at `http://localhost:8000`
(see `vite.config.ts` once it is added).
