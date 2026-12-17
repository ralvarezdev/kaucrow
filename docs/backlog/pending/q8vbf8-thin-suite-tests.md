---
title: Add tests where the suite is too thin to trust
priority: p3
section: kaucrow
topics:
    - coverage
    - test
---
Baseline audit found 19 test files for 79 sources. Cover the logic that changes most (by git log) first; do not add tests for generated or trivial code. Acceptance: the changed-most files have a logic test.

Moved from ralvaskills#q8vbf8.
