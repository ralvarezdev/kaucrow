---
title: Plan the major dependency upgrades
priority: p3
section: kaucrow
topics:
    - deps
    - major-upgrades
---
Revisión de majors el 2026-12-16 (informe `/tmp/opencode/sweep/major-review-2026-12-16.tsv`; copia durable `~/Dev/sweep-2026-12-16/major-review-2026-12-16.tsv`). Formato: **actual → última del mismo major → última major**.

Hallazgos en este repo: **2 pares repo/paquete**, **2 paquetes únicos**.

**TypeScript/JS**
- `@testing-library/jest-dom`: 7.0.1 → 7.0.1 → **8.0.0**
- `jsdom`: 30.1.3 → 30.1.3 → **31.3.0**

**Notas de migración y orden sugerido**
- jest-dom 8 va con Vitest 5/jsdom 31; revisar setup y matchers.
- jsdom 31 va con Vitest 5; revisar requisitos de Node y APIs DOM en tests.

Gate: aplicar majors en PRs pequeños por bloque (tooling/tests, runtime, CLI/API), sin mezclar cambios de runtime con tooling; `build`/`typecheck`/`test`/`lint` verdes en cada paso. No tocar tareas/snapshots generados.
