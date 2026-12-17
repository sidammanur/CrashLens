// Renders CrashLens's own 3D replay of synthetic sample cases for the landing page (rule panels, crash-type cards and
// the Open Graph image). Usage:
//   node e2e/capture-renders.mjs <base-url> <out-dir> slug=caseId:camera:time ...
// e.g. rear-end=ac6886a1f9dc:chase:4.4. Writes <slug>.jpg (the replay canvas only, no page chrome); refuses to overwrite.
import { chromium } from '@playwright/test'
import { existsSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'

const [base, out, ...jobs] = process.argv.slice(2)
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 })
for (const job of jobs) {
  const [slug, spec] = job.split('=')
  const [caseId, camera, time] = spec.split(':')
  const file = join(out, `${slug}.jpg`)
  if (existsSync(file)) { console.error(`refusing to overwrite ${file}`); continue }
  const page = await ctx.newPage()
  await page.addInitScript((id) => sessionStorage.setItem('crashlens.openedCases', JSON.stringify([id])), caseId)
  await page.goto(`${base}/?case=${caseId}`)
  await page.waitForSelector('canvas', { timeout: 90_000 })
  await page.locator('input[aria-label="Replay time"]').evaluate((el, t) => {
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
    set.call(el, t); el.dispatchEvent(new Event('input', { bubbles: true }))
  }, time)
  await page.getByRole('radio', { name: camera === 'top' ? 'Top-down' : camera[0].toUpperCase() + camera.slice(1) }).click()
  // the honesty link stays in the app; a still image is captioned on the landing page instead
  await page.addStyleTag({ content: 'a[href="?page=how-it-works"]{display:none!important}' })
  await page.waitForTimeout(4000)
  await page.locator('canvas').first().screenshot({ path: file, type: 'jpeg', quality: 82 })
  console.log('wrote', file)
  await page.close()
}
await browser.close()
