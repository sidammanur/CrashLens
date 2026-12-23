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
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Driver B') // the verdict as a sentence

  // replay controls: each click must visibly do something
  const time = page.getByRole('slider', { name: 'Time' })
  const t0 = await time.getAttribute('aria-valuetext')
  await page.getByRole('button', { name: 'Play' }).click()
  await expect(page.getByRole('button', { name: 'Pause' })).toBeVisible()
  await expect.poll(async () => time.getAttribute('aria-valuetext')).not.toBe(t0)
  await page.getByRole('button', { name: 'Pause' }).click()
  await expect(page.getByRole('button', { name: 'Play' })).toBeVisible()
  // this demo case has no footage: it opens on the 3D view, where the camera choices live
  await page.getByText('Options', { exact: true }).click()
  const chase = page.getByRole('radio', { name: 'Chase' })
  await chase.click()
  await expect(chase).toHaveAttribute('aria-checked', 'true')
  await page.getByRole('radio', { name: '0.5×' }).click()
  await expect(page.getByRole('radio', { name: '0.5×' })).toHaveAttribute('aria-checked', 'true')
  await page.getByText('Options', { exact: true }).click()

  // a dispute: the submit button says it is recomputing while the (delayed) request runs
  await slow(page, '**/api/cases/*/disputes')
  await page.getByRole('button', { name: 'Dispute the light on entry (driver B)' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Light colour').selectOption('green_arrow')
  await dialog.getByRole('button', { name: /submit dispute/i }).click()
  await expect(dialog.getByRole('button', { name: 'Recomputing…' })).toBeVisible()
  await expect(dialog).toBeHidden()
  await page.getByText('Facts, disputes and corrections').click() // a closed section after the rules
  const log = page.getByRole('region', { name: 'Dispute log' })
  await expect(log).toContainText('contested')
  await slow(page, '**/api/cases/*/disputes', 900)
  await page.getByRole('button', { name: 'Reset demo' }).click()
  await expect(page.getByRole('button', { name: 'Resetting…' })).toBeVisible()
  await expect(log).toContainText('No disputes yet')
  done()
})

test('landing: the hero toy, then the samples viewer (Compare first, the split drag, modes, switching, the deep link)', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Dashcam footage')
  const hero = page.getByRole('region', { name: 'CrashLens' })
  await expect(hero.getByRole('img', { name: /left turn/i })).toBeVisible() // the still, shown at once
  const gap = hero.getByRole('slider', { name: 'Gap to the oncoming car' })
  await expect(gap).toHaveAttribute('aria-valuetext', /1\.54 seconds, measured\. Left-turn rule applies\./)
  await gap.focus()
  for (let k = 0; k < 25; k++) await page.keyboard.press('ArrowRight')
  await expect(gap).toHaveAttribute('aria-valuetext', /what if\. Left-turn rule does not apply\./)
  await expect(hero.getByText(/No other rule applies, so there's no verdict\./)).toBeVisible()
  await hero.getByRole('button', { name: 'Back to the measured case' }).click()
  await expect(gap).toHaveAttribute('aria-valuetext', /1\.54 seconds, measured/)

  const samples = page.getByRole('region', { name: 'Samples' })
  await samples.scrollIntoViewIfNeeded()
  await expect(samples.getByRole('radio', { name: 'Compare' })).toHaveAttribute('aria-checked', 'true')
  await expect(samples.getByTestId('sample-outcome')).toContainText('Driver B is probably mostly at fault. Low confidence.')
  // the side-by-side split, dragged with the mouse
  const split = samples.getByRole('slider', { name: /Split between the footage and the reconstruction/ })
  await expect(split).toHaveAttribute('aria-valuenow', '50')
  const box = (await split.locator('..').boundingBox())!
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.25, box.y + box.height / 2, { steps: 5 })
  await page.mouse.up()
  await expect.poll(async () => Number(await split.getAttribute('aria-valuenow'))).toBeLessThan(35)
  await samples.getByRole('radio', { name: 'Footage' }).click()
  await expect(samples.getByRole('slider', { name: /Split/ })).toBeHidden()
  await samples.getByRole('radio', { name: 'Reconstruction' }).click()
  await expect(samples.locator('canvas')).toBeVisible()

  // switching samples updates the address; the lane-change sample says what the code concludes (it abstains)
  await samples.getByRole('radio', { name: 'Unsafe lane change' }).click()
  await expect(page).toHaveURL(/sample=lane-change/)
  await expect(samples.getByTestId('sample-outcome')).toContainText("No verdict: B already looked inside A's lane when first seen")
  await expect(samples.getByText(/545\.060/)).toHaveCount(0) // never a verdict the code doesn't produce
  await page.goto('/?sample=left-turn#samples')
  await expect(page.getByTestId('sample-outcome')).toContainText('No verdict')
  await page.getByRole('link', { name: 'Open the full result' }).click()
  await expect(page).toHaveURL(/case=sample-left-turn/)
  done()
})

test('a case of your own: add evidence, then export the report', async ({ page }) => {
  const done = guard(page)
  await page.addInitScript(() => sessionStorage.setItem('crashlens.openedCases', JSON.stringify(['e2e-left-turn'])))
  await page.goto('/?case=e2e-left-turn')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Driver B')
  await page.getByText('Add evidence and export', { exact: true }).click() // a closed section after the rules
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

test('your own video: landing, the drop area then questions, the impact, calibration, the optional evidence step, results', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await page.getByRole('link', { name: /Analyze a video/ }).first().click()
  await expect(page).toHaveURL(/page=analyze/)
  const submit = page.getByRole('button', { name: 'Upload and analyze' })
  await expect(submit).toBeHidden() // a drop area and nothing else until there is a video
  await page.locator('#video-file').setInputFiles(SAMPLE_CLIP)
  await page.getByLabel('Where did it happen?').selectOption('intersection_signal')
  await page.getByRole('button', { name: 'More questions' }).click()
  await page.getByRole('button', { name: 'More questions' }).click()
  await page.getByText('Speed limit, weather and road surface (optional)').click()
  await page.getByLabel(/Posted limit/).fill('35')
  await submit.click()
  await expect(page.getByRole('progressbar', { name: 'Upload progress' })).toBeVisible()
  await expect(page).toHaveURL(/case=/, { timeout: 60_000 })
  // the analysis runs; then the impact
  const useDetected = page.getByRole('button', { name: "That's it" }).first()
  await expect(useDetected).toBeVisible({ timeout: 180_000 })
  await slow(page, '**/api/cases/*/impact')
  if (await page.getByRole('heading', { name: 'Find the moment they hit' }).count()) {
    // nothing detected: seek to the sample's true impact (truth.json, t = 5.0 s) rather than mark the clip's first frame
    await page.locator('video').first().evaluate((v: HTMLVideoElement) => { v.currentTime = 5.0 })
    await page.getByRole('slider', { name: 'Time in the clip' }).fill('5.0')
  }
  await useDetected.click()
  await expect(page.getByRole('button', { name: 'Saving…' }).first()).toBeVisible()
  await expect(page.getByRole('slider', { name: 'near-left corner' })).toBeVisible({ timeout: 180_000 })
  await expect(page.getByRole('navigation', { name: 'Steps' })).toContainText('Calibrate')

  // the lane is marked; step 2 is the other vehicle (tapped if a tap is required), then submit
  await page.getByRole('button', { name: 'Next: the other vehicle' }).click()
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
  await expect(page.getByText('Add evidence and export', { exact: true })).toBeVisible({ timeout: 300_000 })
  await page.getByText('Add evidence and export', { exact: true }).click()
  await expect(page.getByRole('listitem', { name: /^Evidence / }).filter({ hasText: 'Witness statement' })).toHaveCount(1)
  done()
})

test('samples: the footage stays in step with the 3D playhead in Compare (paused, after scrubbing, after replay)', async ({ page }) => {
  const done = guard(page)
  await page.goto('/#samples')
  const samples = page.getByRole('region', { name: 'Samples' })
  await samples.scrollIntoViewIfNeeded()
  const names = await samples.getByRole('radiogroup', { name: 'Sample' }).getByRole('radio').allInnerTexts()
  expect(names.length).toBeGreaterThan(0)
  const offsetOf = async (slug: string) => ((await (await page.request.get(`/samples/${slug}/scene.json`)).json()).clip_offset_s ?? 0) as number
  for (const name of names) {
    await samples.getByRole('radio', { name }).click()
    const slug = new URL(page.url()).searchParams.get('sample') ?? ''
    await expect(samples.getByRole('radio', { name: 'Compare' })).toHaveAttribute('aria-checked', 'true')
    const video = samples.locator('video')
    await expect(video).toHaveCount(1)
    await video.evaluate((v: HTMLVideoElement) => new Promise((r) => (v.readyState >= 1 ? r(null) : v.addEventListener('loadedmetadata', () => r(null), { once: true }))))
    const offset = await offsetOf(slug)
    const time = samples.getByRole('slider', { name: 'Time' })
    const gap = async () => {
      const head = Number(await time.inputValue())
      const v = await video.evaluate((el: HTMLVideoElement) => el.currentTime)
      return Math.abs(v - (head + offset))
    }
    await expect.poll(gap, { message: `${name}: paused` }).toBeLessThan(0.1)
    await time.fill('2.5') // scrub
    await expect.poll(gap, { message: `${name}: after scrubbing` }).toBeLessThan(0.1)
    await samples.getByRole('button', { name: 'Play' }).click()
    await page.waitForTimeout(1200)
    await samples.getByRole('button', { name: 'Pause' }).click()
    await expect.poll(gap, { message: `${name}: after replay` }).toBeLessThan(0.1)
  }
  done()
})
