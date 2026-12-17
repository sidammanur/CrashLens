/** End-to-end flows through the real app and API. Every test fails on a console error or an uncaught page error, on a
 * button that does nothing visible, and on a slow request that shows no loading state (requests are delayed on purpose
 * to look for one). */
import { expect, test, type Page, type Route } from '@playwright/test'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const SAMPLE_CLIP = resolve(dirname(fileURLToPath(import.meta.url)), '../../samples/left-turn/dashcam.mp4')

/** Collect console errors and page errors; assert none at the end. */
function guard(page: Page): () => void {
  const errors: string[] = []
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()} @ ${m.location().url}`) })
  page.on('pageerror', (e) => errors.push(`page: ${e.message}`))
  return () => expect(errors, errors.join('\n')).toEqual([])
}

/** Delay matching API calls so a missing loading state can't hide behind a fast response. */
async function slow(page: Page, glob: string, ms = 900) {
  await page.route(glob, async (route: Route) => { await new Promise((r) => setTimeout(r, ms)); await route.continue() })
}

test('sample case: replay controls, then a dispute that recomputes and resets', async ({ page }) => {
  const done = guard(page)
  await page.addInitScript(() => sessionStorage.setItem('crashlens.openedCases', JSON.stringify(['demo-left-turn'])))
  await page.goto('/?case=demo-left-turn')
  await expect(page.getByLabel(/Driver B: .* responsible/)).toBeVisible()

  // replay controls: each click must visibly do something
  const time = page.getByLabel('Current time')
  const t0 = await time.textContent()
  await page.getByRole('button', { name: 'Play' }).click()
  await expect(page.getByRole('button', { name: 'Pause' })).toBeVisible()
  await expect.poll(async () => time.textContent()).not.toBe(t0)
  await page.getByRole('button', { name: 'Pause' }).click()
  await expect(page.getByRole('button', { name: 'Play' })).toBeVisible()
  const chase = page.getByRole('radio', { name: 'Chase' })
  await chase.click()
  await expect(chase).toHaveAttribute('aria-checked', 'true')
  await page.getByRole('radio', { name: '0.5×' }).click()
  await expect(page.getByRole('radio', { name: '0.5×' })).toHaveAttribute('aria-checked', 'true')

  // a dispute: the submit button says it is recomputing while the (delayed) request runs
  await slow(page, '**/api/cases/*/disputes')
  await page.getByRole('button', { name: 'Dispute the light on entry (driver B)' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Light colour').selectOption('green_arrow')
  await dialog.getByRole('button', { name: /submit dispute/i }).click()
  await expect(dialog.getByRole('button', { name: 'Recomputing…' })).toBeVisible()
  await expect(dialog).toBeHidden()
  const log = page.getByRole('region', { name: 'Dispute log' })
  await expect(log).toContainText('contested')
  await slow(page, '**/api/cases/*/disputes', 900)
  await page.getByRole('button', { name: 'Reset demo' }).click()
  await expect(page.getByRole('button', { name: 'Resetting…' })).toBeVisible()
  await expect(log).toContainText('No disputes yet')
  done()
})

test('sample viewer: one live viewer under the hero, modes, the Compare drag, switching, the deep link, the full case', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Dashcam footage')
  const hero = page.getByRole('region', { name: 'CrashLens' })
  await expect(hero.getByRole('img', { name: /reconstruction of the rendered red-light sample/i })).toBeVisible()
  await expect(hero.locator('canvas')).toHaveCount(0) // the hero is a still: no live 3D there
  await hero.getByRole('link', { name: /See it on a sample/ }).click()
  const viewer = page.getByRole('region', { name: 'Samples' }).getByRole('region', { name: 'Sample viewer' })
  await expect(viewer).toBeInViewport()
  await expect(page.locator('canvas')).toHaveCount(1, { timeout: 30_000 }) // exactly one live 3D canvas on the landing
  // no local real clips in this data folder: the note a public build shows
  await expect(viewer.getByText('Real-footage samples are available when you run CrashLens locally.')).toBeVisible()
  await expect(viewer.getByRole('radio', { name: 'Compare' })).toHaveAttribute('aria-checked', 'true')
  await expect(viewer.getByText(/^[AB] –$/)).toHaveCount(0) // no empty speed chips

  // the side-by-side split, dragged with the mouse
  const split = viewer.getByRole('slider', { name: /Split between the footage and the reconstruction/ })
  await expect(split).toHaveAttribute('aria-valuenow', '50')
  const box = (await viewer.locator('[style*="aspect-ratio"]').first().boundingBox())!
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.25, box.y + box.height / 2, { steps: 5 })
  await page.mouse.up()
  await expect.poll(async () => Number(await split.getAttribute('aria-valuenow'))).toBeLessThan(35)

  // modes, speed and the clock
  await viewer.getByRole('radio', { name: 'Truth' }).click()
  await expect(viewer.getByText(/B position error \d+\.\d m, 0\.3 s before impact/)).toBeVisible()
  await viewer.getByRole('radio', { name: 'Footage' }).click()
  await expect(viewer.getByRole('slider', { name: /Split/ })).toBeHidden()
  await viewer.getByRole('radio', { name: 'Reconstruction' }).click()
  await expect(viewer.locator('canvas')).toBeVisible()
  await viewer.getByRole('radio', { name: '0.5×' }).click()
  await expect(viewer.getByRole('radio', { name: '0.5×' })).toHaveAttribute('aria-checked', 'true')

  // switching samples updates the address; the lane-change sample shows what the code concludes on it (it abstains)
  await viewer.getByRole('radio', { name: 'Unsafe lane change' }).click()
  await expect(page).toHaveURL(/sample=lane-change/)
  await expect(viewer.getByText(/^Abstains: B already looked inside A's lane when first seen/)).toBeVisible()
  await expect(viewer.getByText(/545\.060/)).toHaveCount(0) // never a verdict the code doesn't produce
  await viewer.getByRole('button', { name: 'Jump to impact' }).click()
  const impactT = (await (await page.request.get('/samples/lane-change/scene.json')).json()).impact.t as number
  await expect(viewer.getByText(`${impactT.toFixed(1)} s`, { exact: true })).toBeVisible() // the clock is at its impact

  // the deep link opens that sample; the samples page has the same viewer; the full case opens from it
  await page.goto('/?sample=left-turn#samples')
  await expect(page.getByRole('region', { name: 'Sample viewer' }).getByText('Insufficient evidence')).toBeVisible()
  await page.goto('/?page=samples&sample=lane-change')
  const onPage = page.getByRole('region', { name: 'Sample viewer' })
  await expect(onPage.getByText(/^Abstains: B already looked inside A's lane/)).toBeVisible()
  await onPage.getByRole('link', { name: 'Open the full case →' }).click()
  await expect(page).toHaveURL(/case=sample-lane-change/)
  await expect(page.getByRole('radio', { name: 'Compare' })).toHaveAttribute('aria-checked', 'true')
  done()
})

test('a case of your own: add evidence, then export the report', async ({ page }) => {
  const done = guard(page)
  await page.addInitScript(() => sessionStorage.setItem('crashlens.openedCases', JSON.stringify(['e2e-left-turn'])))
  await page.goto('/?case=e2e-left-turn')
  await expect(page.getByLabel(/Driver B: .* responsible/)).toBeVisible()
  const panel = page.getByRole('region', { name: /Add evidence/i }).first()
  await panel.scrollIntoViewIfNeeded()
  await page.getByLabel('Evidence type').selectOption('witness')
  await page.getByLabel(/statement/i).first().fill('The other driver turned without stopping.')
  await slow(page, '**/api/cases/*/evidence')
  await page.getByRole('button', { name: 'Add evidence' }).click()
  await expect(page.getByRole('button', { name: 'Adding…' })).toBeVisible()
  await expect(page.getByText('The other driver turned without stopping.').first()).toBeVisible()

  const exportLink = page.getByRole('link', { name: /Export report/ })
  const [download] = await Promise.all([page.waitForEvent('download'), exportLink.click()])
  expect(download.suggestedFilename()).toMatch(/\.zip$/)
  done()
})

test('your own video: landing, the three upload steps, the impact, calibration, the optional evidence step, results', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await page.getByRole('link', { name: /Analyze a video/ }).first().click()
  await expect(page).toHaveURL(/page=analyze/)
  const form = page.getByRole('form', { name: 'Upload dashcam video' })
  await expect(form.getByRole('group')).toHaveCount(3)
  const submit = page.getByRole('button', { name: 'Upload and analyze' })
  await expect(submit).toBeDisabled() // nothing to upload yet
  await page.locator('#video-file').setInputFiles(SAMPLE_CLIP)
  await page.getByLabel('Where did it happen?').selectOption('intersection_signal')
  await page.getByLabel(/Posted limit/).fill('35')
  await submit.click()
  await expect(page.getByRole('progressbar', { name: 'Upload progress' })).toBeVisible()
  await expect(page).toHaveURL(/case=/, { timeout: 60_000 })
  // the analysis runs; then the impact
  const useDetected = page.getByRole('button', { name: /Use detected impact|Set impact to current time/ }).first()
  await expect(useDetected).toBeVisible({ timeout: 180_000 })
  await slow(page, '**/api/cases/*/impact')
  if (!/Use detected impact/.test(await useDetected.innerText())) {
    // nothing detected: seek to the sample's true impact (truth.json, t = 5.0 s) rather than mark the clip's first frame
    await page.locator('video').first().evaluate((v: HTMLVideoElement) => { v.currentTime = 5.0 })
    await expect(useDetected).toContainText('5.0')
  }
  await useDetected.click()
  await expect(page.getByRole('button', { name: 'Confirming…' }).first()).toBeVisible()
  await expect(page.getByRole('slider', { name: 'near-left corner' })).toBeVisible({ timeout: 180_000 })
  await expect(page.getByRole('navigation', { name: 'Steps' })).toContainText('Calibrate')

  // submit the calibration (picking the other vehicle if a tap is required)
  const reconstruct = page.getByRole('button', { name: 'Reconstruct the crash' })
  if (await reconstruct.isDisabled()) { // no vehicle is clearly approaching: tap one on the impact frame, as a user would
    await page.getByRole('button', { name: 'Impact', exact: true }).click()
    await page.getByRole('button', { name: /mark as the other vehicle/ }).first().click()
  }
  await reconstruct.click()

  // the optional evidence step, shown while the analysis runs: evidence added here is part of the first verdict
  await expect(page.getByRole('heading', { name: 'Add evidence before the verdict' })).toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole('navigation', { name: 'Steps' }).locator('[aria-current="step"]')).toContainText('Evidence (optional)')
  await page.getByLabel('Evidence type').selectOption('witness')
  await page.getByLabel(/statement/i).first().fill('Added before the verdict.')
  await page.getByRole('button', { name: 'Add evidence' }).click()
  await expect(page.getByText('Added before the verdict.').first()).toBeVisible()
  // skippable while it runs; once done it offers the results
  await page.getByRole('button', { name: /Skip this step|See the results/ }).click()
  await expect(page.getByRole('heading', { name: 'Add evidence before the verdict' })).toBeHidden()
  // the evidence added before the verdict is on the results page (it may still be analysing; give it time)
  await expect(page.getByRole('heading', { name: /Add evidence and export/ })).toBeVisible({ timeout: 300_000 })
  await expect(page.getByRole('listitem', { name: /^Evidence / }).filter({ hasText: 'Witness statement' })).toHaveCount(1)
  done()
})
