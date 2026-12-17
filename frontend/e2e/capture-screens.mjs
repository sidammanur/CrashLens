// Captures every screen at 1440 and 390 (both 1x: a 2x phone capture of a long page exceeds the screenshot limit) for the UI audit. Usage:
//   node e2e/capture-screens.mjs <base-url> <out-dir> <results-case-id>
// Needs a running app (make dev, or the side servers) whose data has the results case and the bundled sample. The
// output is full-size and stays local (docs/ui-audit/redesign/full/ is gitignored); commit only downscaled copies.
import { chromium } from '@playwright/test'
import { existsSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'

const [base = 'http://localhost:5173', out = 'screens', caseId = ''] = process.argv.slice(2)
if (existsSync(out)) { console.error(`refusing to overwrite ${out}: pick a new folder`); process.exit(1) }
mkdirSync(out, { recursive: true })

// the platform GPU: SwiftShader can't capture a full page this long (the landing is ~10 000 px at 1440)
const browser = await chromium.launch()
const sizes = [{ w: 1440, h: 900, dpr: 1 }, { w: 390, h: 844, dpr: 1 }]

async function replayReady(page) {
  await page.waitForSelector('input[aria-label="Replay time"]', { timeout: 60_000 })
  await page.waitForSelector('canvas', { timeout: 60_000 })
  await page.locator('input[aria-label="Replay time"]').evaluate((el) => {
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
    set.call(el, '4.0'); el.dispatchEvent(new Event('input', { bubbles: true }))
  })
  const chase = page.getByRole('radio', { name: 'Chase' })
  if (await chase.count()) await chase.click()
  await page.waitForTimeout(3500)
}

const screens = [
  { name: 'landing', url: '/', prep: async (p) => { await p.waitForTimeout(2500) } },
  { name: 'how-it-works', url: '/?page=how-it-works', prep: async (p) => { await p.waitForTimeout(1500) } },
  { name: 'credits', url: '/?page=credits', prep: async (p) => { await p.waitForTimeout(1500) } },
  ...(caseId ? [
    { name: 'results', url: `/?case=${caseId}`, prep: replayReady },
    { name: 'calibration', url: `/?case=${caseId}`, prep: async (p) => {
      await replayReady(p)
      await p.getByRole('button', { name: 'Adjust the calibration' }).click()
      await p.waitForTimeout(3500)
    } },
  ] : []),
]

for (const s of sizes) {
  const ctx = await browser.newContext({ viewport: { width: s.w, height: s.h }, deviceScaleFactor: s.dpr, isMobile: s.w < 600, hasTouch: s.w < 600 })
  await ctx.addInitScript((id) => { if (id) sessionStorage.setItem('crashlens.openedCases', JSON.stringify([id])) }, caseId)
  for (const sc of screens) {
    const page = await ctx.newPage()
    await page.goto(base + sc.url)
    await sc.prep(page)
    // scroll through once so sections that reveal on entering the view are shown in the full-page capture
    await page.evaluate(async () => {
      for (let y = 0; y < document.documentElement.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 60)) }
    })
    await page.waitForTimeout(800)
    await page.evaluate(() => window.scrollTo(0, 0))
    const file = join(out, `${sc.name}-${s.w}.png`)
    await page.screenshot({ path: file, fullPage: true })
    console.log('wrote', file)
    await page.close()
  }
  await ctx.close()
}
await browser.close()
