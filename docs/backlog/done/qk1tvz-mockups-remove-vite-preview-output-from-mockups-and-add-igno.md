---
title: 'Mockups: remove Vite preview output from mockups and add ignore rules'
priority: p2
section: kaucrow
topics:
    - mockups
    - maintenance
---
Audit: `mockups/` is 9.5 MB / 25 files, and `cosmos-preview/.vite/deps` contains 4.7 MB of generated Vite output (`three.js`, source map, dependencies). Only 9 of 25 files are tracked, so this is local/preview clutter under mockups; two preview files are locally modified. There is a root README but no mockup round metadata or `.gitignore`.

Remove/relocate `cosmos-preview/.vite` and any other build/dependency output from `mockups/` (or ignore it explicitly), add `mockups/.gitignore` for preview/capture output, keep only source/index files and reference images, and document the preview projects in the README.

Done when generated `.vite` files are gone or ignored and the tracked/working mockup tree is small and documented.

Done 2026-12-14: `cosmos-preview/.vite` removed, `mockups/.gitignore` added, round README + root README updated, `_shared/v1` seeded, canvas 2.0 MB -> 0.8 MB; tree 9.5 MB -> 1.1 MB; local preview edits preserved; round static check passes.
