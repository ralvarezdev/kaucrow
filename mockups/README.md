# Mockups and previews

Design proposals for the site, each a runnable preview. They are throwaway: none of them is part of the app or its build, and they read the album's photos in place from `web/public/photos`, so they carry no copies.

| Proposal | What it explores | Open it |
|---|---|---|
| `motion-preview/` | Loading, scene transitions, photo, lightbox and header motion (A–D). Built into the app. | Open `index.html` in a browser. |
| `gallery-preview/` | Six ways to show the whole gallery as one view: constellation field, memory sphere, overview grid, corridor, table pile, stained-glass crow. | Open `index.html` in a browser. |
| `cosmos-preview/` | The chosen direction in three.js: one sky of zones you zoom into, the ThinkPad as the overview grid, the Arch star as home, four ways to define zones, and a guided journey. | `task proposals:cosmos`, then http://localhost:5199 (WebGL will not load textures from `file://`). |
| `claude-design/` | The original mockups the site was made from. | Open the HTML in a browser. |

The Cosmos zones are placeholders until each photo has a `zone` field.

## Dated round

| Collection | Date | Status | Page | Notes |
|---|---|---|---|---|
| `claude-design` | 2026-10-14 | shipped | `2026-10-14/memorial-album.html` | Original generated canvas, compressed to shared boards under `boards/` and `assets/`. |

Generated preview output (`.vite/`, `node_modules/`, capture shots) is ignored by `mockups/.gitignore`.
New rounds link `_shared/v1/` (tokens, stock chrome, fonts, preview bar, verifier) and carry a short round `README.md`.
