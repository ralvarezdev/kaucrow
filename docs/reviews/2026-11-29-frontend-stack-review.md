---
status: done
project: kaucrow
date: 2026-11-29
related: []
---

# Frontend stack review: web/

Scope: `web/` against the frontend baseline from the 2026-11-29 cross-project stack survey. Checked against the
working tree.

## Findings

- No deviations. `web/package.json` has React Three Fiber and drei over `three` for the scene, zustand for client state,
  Vite 8, TypeScript 7, Vitest 5 with Testing Library, and Biome (`"lint": "biome check ."`). `web/tsconfig.json` sets
  `strict`, `noUncheckedIndexedAccess` and `exactOptionalPropertyTypes`. There is no server state, so no TanStack Query
  is needed; R3F + zustand fits a scene-driven app.

## Corrections to the survey

- None; the survey's matrix row matches.

## Follow-ups

- None.
