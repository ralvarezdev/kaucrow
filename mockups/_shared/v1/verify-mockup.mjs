#!/usr/bin/env node
// Browser verification for one dated mockup round, shared by mockup rounds in this repo.
//
// Usage (run from a package that has playwright-core and axe-core installed):
//   PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chrome node mockups/_shared/v1/verify-mockup.mjs \
//     mockups/ui-proposals/2026-12-14 [--out /tmp/mockup-shots] [--no-shots]
//
// It reads each page's `pv-config` JSON and enumerates every axis-value combination by query
// string (never clicks). For each combination at 1440x900 and 390x844 it runs the full
// WCAG 2.2 AA axe rule set, checks console/page errors and horizontal overflow, and optionally
// writes a screenshot. Exit code 1 on axe violations, console/page errors or overflow.

import { createRequire } from 'node:module'
import { createServer } from 'node:http'
import { mkdirSync, readFileSync, readdirSync, existsSync } from 'node:fs'
import { extname, join, normalize, relative, resolve, sep } from 'node:path'

const args = process.argv.slice(2)
if (!args[0] || args[0].startsWith('--')) {
  console.error(
    'Usage: node verify-mockup.mjs <round-dir> [--root <mockups-root>] [--out <dir>] [--no-shots]',
  )
  process.exit(2)
}
const roundDir = resolve(args[0])
let flags = { out: null, shots: true, root: null }
for (let i = 1; i < args.length; i++) {
  const a = args[i]
  if (a === '--no-shots') flags.shots = false
  else if (a === '--out') flags.out = args[++i]
  else if (a === '--root') flags.root = args[++i]
  else {
    console.error(`unknown argument: ${a}`)
    process.exit(2)
  }
}
if (!existsSync(roundDir)) {
  console.error(`round directory not found: ${roundDir}`)
  process.exit(2)
}

// The static server root is the mockups root that holds _shared/ (or --root).
let servedRoot = flags.root ? resolve(flags.root) : roundDir
if (!flags.root) {
  while (servedRoot !== resolve(servedRoot, '..') && !existsSync(join(servedRoot, '_shared'))) {
    servedRoot = resolve(servedRoot, '..')
  }
}

const require = createRequire(resolve(process.cwd(), 'package.json'))
let chromium
let axeSource
try {
  ;({ chromium } = require('playwright-core'))
  axeSource = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8')
} catch (err) {
  console.error(
    'verify-mockup needs playwright-core and axe-core in the current package (run from a directory with node_modules, or set the package cwd).',
  )
  console.error(String(err?.message ?? err))
  process.exit(2)
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
}
const server = createServer((req, res) => {
  try {
    const urlPath = decodeURIComponent(new URL(req.url ?? '/', 'http://local').pathname)
    const target = resolve(servedRoot, '.' + normalize('/' + urlPath))
    if (!target.startsWith(servedRoot + sep) && target !== servedRoot) {
      res.writeHead(403)
      res.end('forbidden')
      return
    }
    if (!existsSync(target)) {
      res.writeHead(404)
      res.end('not found')
      return
    }
    const body = readFileSync(target)
    res.writeHead(200, { 'content-type': MIME[extname(target).toLowerCase()] ?? 'application/octet-stream' })
    res.end(body)
  } catch {
    res.writeHead(500)
    res.end('error')
  }
})
await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
const port = server.address().port
const pageUrl = (file) =>
  `http://127.0.0.1:${port}/${relative(servedRoot, file).split(sep).join('/')}`

function combosFor(text) {
  const match = text.match(
    /<script[^>]*id=["']pv-config["'][^>]*>([\s\S]*?)<\/script>/i,
  )
  if (!match) return [{}]
  let config
  try {
    config = JSON.parse(match[1])
  } catch {
    return [{}]
  }
  const axes = Array.isArray(config.axes) ? config.axes : []
  if (axes.length === 0) return [{}]
  return axes.reduce(
    (acc, axis) => {
      const values = (axis.values ?? []).map((v) => v.v)
      return acc.flatMap((base) =>
        values.map((v) => ({ ...base, [axis.key]: v })),
      )
    },
    [{}],
  )
}
const labelOf = (c) =>
  Object.keys(c).length ? Object.entries(c).map(([k, v]) => `${k}-${v}`).join('_') : 'default'

const pages = readdirSync(roundDir)
  .filter((f) => f.endsWith('.html'))
  .sort()
const outDir = flags.out ? resolve(flags.out) : null
if (outDir && flags.shots) mkdirSync(outDir, { recursive: true })

const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined,
})
let checks = 0
let violations = 0
let consoleErrors = 0
let pageErrors = 0
let overflows = 0
let shots = 0

for (const name of pages) {
  const file = join(roundDir, name)
  const combos = combosFor(readFileSync(file, 'utf8'))
  for (const combo of combos) {
    for (const [width, height] of [
      [1440, 900],
      [390, 844],
    ]) {
      const theme = combo.theme === 'dark' ? 'dark' : 'light'
      const ctx = await browser.newContext({
        viewport: { width, height },
        colorScheme: theme,
        ...(width <= 480 ? { hasTouch: true, isMobile: true } : {}),
      })
      const page = await ctx.newPage()
      const cErr = []
      const pErr = []
      page.on('console', (m) => {
        if (m.type() === 'error') cErr.push(m.text())
      })
      page.on('pageerror', (e) => pErr.push(e.message))
      const qs = new URLSearchParams(combo).toString()
      const url = pageUrl(file) + (qs ? `?${qs}` : '')
      await page.goto(url, { waitUntil: 'networkidle' })
      await page.waitForTimeout(400)
      await page.addScriptTag({ content: axeSource })
      const result = await page.evaluate(() =>
        axe.run(document, {
          runOnly: {
            type: 'tag',
            values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'],
          },
          resultTypes: ['violations'],
        }),
      )
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      checks++
      const tag = `${name} ${labelOf(combo)} ${width}x${height}`
      if (result.violations.length) {
        violations += result.violations.length
        for (const vi of result.violations) {
          console.log(
            `AXE ${tag} [${vi.impact}] ${vi.id} ${vi.nodes.length}n :: ${vi.nodes
              .slice(0, 2)
              .map((n) => (Array.isArray(n.target) ? n.target.join(' ') : n.target))
              .join(' | ')}`,
          )
        }
      }
      if (overflow > 1) {
        overflows++
        console.log(`OVERFLOW ${tag}: ${overflow}px`)
      }
      if (cErr.length) {
        consoleErrors += cErr.length
        console.log(`CONSOLE ${tag}: ${cErr.slice(0, 2).join(' || ')}`)
      }
      if (pErr.length) {
        pageErrors += pErr.length
        console.log(`PAGEERROR ${tag}: ${pErr.slice(0, 2).join(' || ')}`)
      }
      if (flags.shots && outDir) {
        const stem = name.replace(/\.html$/, '')
        await page.screenshot({
          path: join(outDir, `${stem}__${labelOf(combo)}__${width}.png`),
          fullPage: true,
        })
        shots++
      }
      await ctx.close()
    }
  }
}
await browser.close()
server.close()
console.log(
  JSON.stringify({ checks, violations, consoleErrors, pageErrors, overflows, shots }),
)
process.exit(violations || consoleErrors || pageErrors || overflows ? 1 : 0)
