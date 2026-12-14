# Mockup shared library - v1 (2026-12-14)

Versioned assets shared by new mockup rounds in this repo. A round links this folder with
relative paths (`../../_shared/v1/...`); it does not copy it. Old rounds stay on their own
frozen copies. Breaking changes create `_shared/v2/` instead of editing v1.

## Files

- `tokens.css` - paper/ink tokens, light/dark themes, action palette and density axes, reset,
  document header and navigation, section/caption helpers. Also defines the Inter and JetBrains
  Mono faces from `fonts/`.
- `mockup.css` - stock mockup chrome: document controls, desktop frame/sidebar/topbar, phone
  frame/sheets, notes cards, gallery, spec tables and capture-friendly media rules.
- `pv-bar.css` / `pv-bar.js` - preview dock used by pages with options. Configure axes in
  `<script type="application/json" id="pv-config">` before loading `pv-bar.js`.
- `fonts/` - shared self-hosted font files (Inter, JetBrains Mono).
- `verify-mockup.mjs` - browser verifier for a dated round: reads `pv-config`, enumerates every
  axis combination by query string, runs full WCAG 2.2 AA axe at 1440x900 and 390x844, checks
  console/page errors and horizontal overflow, and optionally writes screenshots.

## Linking from a round

```html
<link rel="stylesheet" href="../../_shared/v1/tokens.css">
<link rel="stylesheet" href="../../_shared/v1/mockup.css">
<link rel="stylesheet" href="round.css">
<link rel="stylesheet" href="../../_shared/v1/pv-bar.css">
<script src="../../_shared/v1/pv-bar.js"></script>
```

Keep round-specific screen classes in the round's `round.css`; keep tokens, frames, controls,
notes/gallery and the preview dock here.

## Verifying a round

Static checks (no dependencies, from the skill):

```sh
python3 <path-to-mockup-architect>/scripts/check_mockups.py mockups \
  --round mockups/ui-proposals/YYYY-MM-DD
```

Browser checks (needs `playwright-core` and `axe-core` in the current package, plus Chromium):

```sh
cd web   # or whichever package has the browser deps
PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chrome \
  node ../mockups/_shared/v1/verify-mockup.mjs \
  ../mockups/ui-proposals/YYYY-MM-DD --out /tmp/mockup-shots
```

Use `--no-shots` to skip images. Do not commit capture output; put only deliberate reference
images in the round folder.
