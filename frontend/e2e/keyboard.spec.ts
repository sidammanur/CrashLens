/** The whole local flow from the keyboard alone: Tab to each control and press it (only the system file dialog is
 * answered by the test, as a person would pick a file in it). Fails on any console or page error. */
import { expect, test, type Page } from '@playwright/test'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const SAMPLE_CLIP = resolve(dirname(fileURLToPath(import.meta.url)), '../../samples/left-turn/dashcam.mp4')

/** Press Tab until the focused element's accessible name (or text) matches, then return; fails after 120 presses. */
async function tabTo(page: Page, name: RegExp): Promise<void> {
  for (let k = 0; k < 120; k++) {
    await page.keyboard.press('Tab')
    const label = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null
      if (!el || el === document.body) return ''
      return (el.getAttribute('aria-label') ?? el.textContent ?? '').trim()
    })
    if (name.test(label)) {
      const visible = await page.evaluate(() => { const r = (document.activeElement as HTMLElement).getBoundingClientRect(); return r.width > 0 && r.height > 0 })
      expect(visible, `${name} is focused but not visible`).toBe(true)
      return
    }
  }
  throw new Error(`never reached ${name} with Tab`)
}

test('keyboard only: drop screen, Clip, Moment, Lane, Other car, Result', async ({ page }) => {
  const errors: string[] = []
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/')
  await tabTo(page, /^Pick a file$/)
  const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.keyboard.press('Enter')])
  await chooser.setFiles(SAMPLE_CLIP)
  await tabTo(page, /^Start$/)
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/case=/, { timeout: 60_000 })

  await expect(page.getByRole('button', { name: "That's it" })).toBeVisible({ timeout: 180_000 })
  if (await page.getByRole('heading', { name: 'Find the moment they hit' }).count()) {
    await tabTo(page, /^Time in the clip$/) // one frame per arrow press: on to 5.0 s, the sample's impact (truth.json)
    const slider = page.getByRole('slider', { name: 'Time in the clip' })
    for (let k = 0; k < 400 && Number(await slider.inputValue()) < 4.99; k++) await page.keyboard.press('ArrowRight')
    await expect(slider).toHaveAttribute('aria-valuetext', /^5\.0/)
  }
  await tabTo(page, /^That's it$/)
  await page.keyboard.press('Enter')

  await expect(page.getByRole('heading', { name: 'Mark your lane' })).toBeVisible({ timeout: 180_000 })
  await tabTo(page, /^near-left corner$/) // a corner moves with the arrow keys
  const corner = page.getByRole('slider', { name: 'near-left corner' })
  const before = await corner.getAttribute('aria-valuetext')
  await page.keyboard.press('ArrowUp')
  await expect.poll(() => corner.getAttribute('aria-valuetext')).not.toBe(before)
  await page.keyboard.press('ArrowDown')
  await tabTo(page, /^Next, the other car$/)
  await page.keyboard.press('Enter')
  await expect(page.getByRole('navigation', { name: 'Steps' }).locator('[aria-current="step"]')).toContainText('Other car')
  if (await page.getByRole('button', { name: 'Yes', exact: true }).count()) {
    await tabTo(page, /^Yes$/)
    await page.keyboard.press('Enter')
  }
  if (await page.getByRole('button', { name: 'Work it out' }).isDisabled()) {
    await tabTo(page, /^Impact$/)
    await page.keyboard.press('Enter')
    await tabTo(page, /this is the other car/)
    await page.keyboard.press('Enter')
  }
  await tabTo(page, /^Work it out$/)
  await page.keyboard.press('Enter')

  // the result: Show me, then a closed section opened from the keyboard
  await expect(page.locator('summary', { hasText: 'Every rule it checked' })).toBeVisible({ timeout: 300_000 })
  await tabTo(page, /^Show me$/)
  await page.keyboard.press('Enter')
  await tabTo(page, /^Every rule it checked/)
  await page.keyboard.press('Enter')
  await expect(page.locator('details:has(> summary:has-text("Every rule it checked"))')).toHaveAttribute('open', '')
  expect(errors, errors.join('\n')).toEqual([])
})
