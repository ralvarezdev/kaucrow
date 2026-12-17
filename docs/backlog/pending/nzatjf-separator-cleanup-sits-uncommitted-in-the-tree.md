---
title: Separator cleanup sits uncommitted in the working tree
priority: p3
section: comment-hygiene
topics:
    - comments
    - cleanup
---
Written by the 2026-12-16 separator sweep. The decorative separator sweep rewrote comments in the files below
on top of work that was already uncommitted. The edits are comment-only: a
separator run was dropped and its label kept (`# -- x ----` -> `# x`), or a
separator-only line was deleted. When reviewing the diff of these files, the
comment lines are this cleanup and the rest is the operator's own work.

The rewrite is idempotent: rerun the comment-hygiene skill's
`strip_separators.py --root . --tracked-only` to check, `--fix` to finish
files it left alone because they were dirty. Close this item once the tree
is committed.

Files (5):
- `mockups/cosmos-preview/index.html`
- `mockups/cosmos-preview/main.ts`
- `web/src/album/components/SceneSwitcher.module.css`
- `web/src/album/components/SceneSwitcher.tsx`
- `web/src/album/components/SupportDialog.module.css`

## Status 2026-12-17

- separator-cleanup files committed since the note: 0 of 5
- still uncommitted in the tree: 5 file(s)
  - `mockups/cosmos-preview/index.html`
  - `mockups/cosmos-preview/main.ts`
  - `web/src/album/components/SceneSwitcher.module.css`
  - `web/src/album/components/SceneSwitcher.tsx`
  - `web/src/album/components/SupportDialog.module.css`
- test caps in this repo: 
  - f65cb97 chore(test): add a capped test wrapper
