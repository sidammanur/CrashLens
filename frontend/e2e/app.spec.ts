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
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/on B|driver B/) // the headline by outcome
  await expect(page.getByText(/Not legal advice/).first()).toBeVisible()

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
  // Show me moves the playhead to the moment the result is about
  await page.getByRole('button', { name: 'Show me' }).click()

  // a dispute: the submit button says it is recomputing while the (delayed) request runs
  await page.locator('summary', { hasText: 'Every rule it checked' }).click()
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

test('landing: the hero gap, then the samples page (side by side first, Compare and its split in Options)', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await expect(page.getByText('Drop a clip here').first()).toBeVisible() // localhost still opens on the drop screen
  await page.getByRole('link', { name: 'About' }).click() // the public landing, previewed locally (?page=site)
  await expect(page).toHaveURL(/\?page=site$/)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Dashcam footage')
  const gap = page.getByRole('slider', { name: 'Time gap between the cars' }).first()
  await expect(gap).toHaveAttribute('aria-valuetext', /1\.76 seconds\. B had to yield/)
  await gap.focus()
  await page.keyboard.press('End') // 4 s, past where the left-turn rule stops
  await expect(gap).toHaveAttribute('aria-valuetext', /No verdict/)
  await expect(page.getByText('The left-turn rule stops at 3.3 s').first()).toBeVisible()
  // on this computer the landing sends you to the drop screen: no "Run it yourself", the logo and the button go home
  await expect(page.locator('#run')).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Analyze a video' })).toHaveAttribute('href', '/')
  await page.getByRole('link', { name: 'CrashLens' }).first().click()
  await expect(page.getByText('Drop a clip here').first()).toBeVisible()

  await page.goto('/?page=samples')
  const samples = page.getByRole('region', { name: 'Samples' })
  // B within 1.5 m: red-light, left-turn and rear-end; lane-change stays off the public site
  await expect(samples.getByRole('radiogroup', { name: 'Sample' }).getByRole('radio')).toHaveText(
    ['Cross traffic runs a red light', 'Left turn across oncoming traffic', 'Following too closely'])
  await expect(samples.getByTestId('sample-outcome')).toContainText('Driver B is probably mostly at fault')
  await expect(samples.getByTestId('error-note')).toHaveText('Car B is 4.5 ft from where it really was, 0.3 s before the impact.')
  await expect(samples.getByTestId('corners-note')).toContainText('Lane corners placed exactly')
  await expect(samples.getByTestId('lights-note')).toHaveText("The red lights in view face driver B. CrashLens reads only A's light and works out B's from it.")
  await expect(samples.getByRole('group', { name: 'Reconstruction, from above' })).toBeVisible()
  await samples.getByText('Options', { exact: true }).click()
  await samples.getByRole('radio', { name: 'Compare' }).click()
  // the split, dragged with the mouse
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
  await samples.getByRole('radio', { name: 'Left turn across oncoming traffic' }).click()
  await expect(samples.getByTestId('lights-note')).toHaveText('The red lights in view face the cross street, not either driver. Both drivers had green.')
  await page.getByRole('link', { name: 'Open the full result' }).click()
  await expect(page).toHaveURL(/case=sample-left-turn/)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Mostly driver B')
  await expect(page.getByTestId('lights-note')).toContainText('face the cross street')
  done()
})

test('a case of your own: add evidence, then export the report', async ({ page }) => {
  const done = guard(page)
  await page.addInitScript(() => sessionStorage.setItem('crashlens.openedCases', JSON.stringify(['e2e-left-turn'])))
  await page.goto('/?case=e2e-left-turn')
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/on B|driver B/)
  await page.locator('summary', { hasText: 'Add evidence' }).click() // closed, after the numbers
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

test('your own video: drop a clip, the Clip questions, Moment, Lane, Other car, evidence while it works, Result', async ({ page }) => {
  const done = guard(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Drop a clip here')
  await expect(page.getByRole('region', { name: 'Samples' })).toContainText('No clip? Use one of these')
  await page.locator('#video-file').setInputFiles(SAMPLE_CLIP)
  await expect(page.getByText('dashcam.mp4')).toBeVisible()
  await page.getByLabel('Where was it?').selectOption('intersection_signal')
  // rear cameras are refused in one line, and Start stays off
  await page.locator('summary', { hasText: 'More details' }).click()
  await page.getByLabel('Which way does the camera face?').selectOption('rear')
  await expect(page.getByRole('alert')).toHaveText("Rear-facing cameras don't work yet.")
  await expect(page.getByRole('button', { name: 'Start' })).toBeDisabled()
  await page.getByLabel('Which way does the camera face?').selectOption('front')
  await page.getByLabel(/Posted limit/).fill('35')
  await page.getByRole('button', { name: 'Start' }).click()
  await expect(page).toHaveURL(/case=/, { timeout: 60_000 })
  // the analysis runs; then the moment
  const thatsIt = page.getByRole('button', { name: "That's it" })
  await expect(thatsIt).toBeVisible({ timeout: 180_000 })
  await expect(page.getByRole('navigation', { name: 'Steps' }).locator('[aria-current="step"]')).toContainText('Moment')
  await slow(page, '**/api/cases/*/impact')
  if (await page.getByRole('heading', { name: 'Find the moment they hit' }).count()) {
    // nothing detected: go to the sample's true impact (truth.json, t = 5.0 s) rather than the clip's first frame
    await page.getByRole('slider', { name: 'Time in the clip' }).fill('5.0')
  }
  await thatsIt.click()
  await expect(page.getByRole('button', { name: 'Saving…' })).toBeVisible()
  await expect(page.getByRole('slider', { name: 'near-left corner' })).toBeVisible({ timeout: 180_000 })
  await expect(page.getByRole('heading', { name: 'Mark your lane' })).toBeVisible()
  await expect(page.getByRole('navigation', { name: 'Steps' }).locator('[aria-current="step"]')).toContainText('Lane')

  // the other car: confirm the suggestion, or tap one on the impact frame as a user would
  await page.getByRole('button', { name: 'Next, the other car' }).click()
  await expect(page.getByRole('navigation', { name: 'Steps' }).locator('[aria-current="step"]')).toContainText('Other car')
  if (await page.getByRole('button', { name: 'Yes', exact: true }).count()) await page.getByRole('button', { name: 'Yes', exact: true }).click()
  const workItOut = page.getByRole('button', { name: 'Work it out' })
  if (await workItOut.isDisabled()) {
    await page.getByRole('button', { name: 'Impact', exact: true }).click()
    await page.getByRole('button', { name: /this is the other car/ }).first().click()
  }
  await workItOut.click()

  // while it works: one line offers evidence; added here, it is part of the first result
  await page.getByRole('button', { name: /Got a police report or photos/ }).click({ timeout: 30_000 })
  await page.getByLabel('Evidence type').selectOption('witness')
  await page.getByLabel(/statement/i).first().fill('Added while it worked.')
  await page.getByRole('button', { name: 'Add evidence' }).click()
  await expect(page.getByText('Added while it worked.').first()).toBeVisible()
  // the result (give the analysis time)
  await expect(page.locator('summary', { hasText: 'Every rule it checked' })).toBeVisible({ timeout: 300_000 })
  await expect(page.getByText(/Not legal advice/).first()).toBeVisible()
  // the uploaded clip's footage arrives after the scene: the replay still opens side by side, video playing in it
  await expect(page.getByRole('group', { name: 'Reconstruction, from above' })).toBeVisible()
  await expect(page.getByRole('group', { name: 'Footage' }).locator('video')).toHaveAttribute('src', /\/api\/cases\/.+\/video/)
  await page.locator('summary', { hasText: 'Add evidence' }).click()
  await expect(page.getByRole('listitem', { name: /^Evidence / }).filter({ hasText: 'Witness statement' })).toHaveCount(1)
  done()
})

test('samples: the footage stays in step with the 3D playhead in Compare (paused, after scrubbing, after replay)', async ({ page }) => {
  const done = guard(page)
  for (const slug of ['left-turn', 'red-light', 'rear-end', 'lane-change']) { // every sample, opened as a result
    await page.goto(`/?case=sample-${slug}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await page.getByText('Options', { exact: true }).click()
    await page.getByRole('radio', { name: 'Compare' }).click()
    await page.getByText('Options', { exact: true }).click()
    const video = page.locator('video')
    await expect(video).toHaveCount(1)
    await video.evaluate((v: HTMLVideoElement) => new Promise((r) => (v.readyState >= 1 ? r(null) : v.addEventListener('loadedmetadata', () => r(null), { once: true }))))
    const offset = ((await (await page.request.get(`/samples/${slug}/scene.json`)).json()).clip_offset_s ?? 0) as number
    const time = page.getByRole('slider', { name: 'Time' })
    const gap = async () => {
      const head = Number(await time.inputValue())
      const v = await video.evaluate((el: HTMLVideoElement) => el.currentTime)
      return Math.abs(v - (head + offset))
    }
    await expect.poll(gap, { message: `${slug}: paused` }).toBeLessThan(0.1)
    await time.fill('2.5') // scrub
    await expect.poll(gap, { message: `${slug}: after scrubbing` }).toBeLessThan(0.1)
    await page.getByRole('button', { name: 'Play' }).click()
    await page.waitForTimeout(1200)
    await page.getByRole('button', { name: 'Pause' }).click()
    await expect.poll(gap, { message: `${slug}: after replay` }).toBeLessThan(0.1)
  }
  done()
})
