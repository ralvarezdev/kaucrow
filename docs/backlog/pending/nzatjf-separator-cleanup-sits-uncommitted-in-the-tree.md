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

- committed since the note was written: 0 of 5 file(s)
- still uncommitted in the tree: 5 file(s)
  - `mockups/cosmos-preview/index.html`
  - `mockups/cosmos-preview/main.ts`
  - `web/src/album/components/SceneSwitcher.module.css`
  - `web/src/album/components/SceneSwitcher.tsx`
  - `web/src/album/components/SupportDialog.module.css`
