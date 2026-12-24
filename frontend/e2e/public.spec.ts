/** The built public site (VITE_STATIC=1, base /CrashLens/), as GitHub Pages serves it. These check what a reader sees,
 * not the component tree: the wrong-driver chart has visible marks that add up to the published totals, and the
 * Run it yourself commands are four separate lines that never get cut off on a phone. */
import { expect, test, type Page } from '@playwright/test'

const HOME = '/CrashLens/'

/** Each trial row: its three bar segments' share (flex-grow) and whether the segment is drawn (has width and paint). */
async function trialRows(page: Page) {
  return page.locator('.trial').evaluateAll((rows) => rows.map((row) => {
    const segs = [...row.querySelectorAll('.bar > span')] as HTMLElement[]
    return segs.map((s) => {
      const cs = getComputedStyle(s), r = s.getBoundingClientRect()
      return { n: Number(cs.flexGrow), drawn: r.width > 0 && r.height > 0 && cs.backgroundImage !== 'none' }
    })
  }))
}

for (const width of [1440, 390]) {
  test.describe(`public site at ${width} px`, () => {
    test.use({ viewport: { width, height: 900 } })

    test('the wrong-driver chart: 16 rows with visible marks adding up to 733 right, 2,461 no verdict, 6 wrong', async ({ page }) => {
      await page.goto(HOME)
      await page.locator('#trials').scrollIntoViewIfNeeded()
      const rows = await trialRows(page)
      expect(rows).toHaveLength(16)
      for (const segs of rows) {
        expect(segs).toHaveLength(3)
        expect(segs.reduce((a, s) => a + s.n, 0)).toBe(200) // 200 runs per crash
        for (const s of segs) if (s.n > 0) expect(s.drawn).toBe(true) // every non-zero share is painted
      }
      const total = (k: number) => rows.reduce((a, segs) => a + segs[k].n, 0)
      expect([total(0), total(1), total(2)]).toEqual([733, 2461, 6])
    })

    test('Run it yourself: four commands, each on its own line, none cut off', async ({ page }) => {
      await page.goto(HOME)
      const pre = page.locator('#run pre')
      await pre.scrollIntoViewIfNeeded()
      const lines = (await pre.innerText()).split('\n').map((l) => l.trim()).filter(Boolean)
      expect(lines.filter((l) => l.startsWith('$ '))).toEqual([
        '$ git clone https://github.com/sidammanur/CrashLens.git', '$ cd CrashLens', '$ make setup', '$ make dev'])
      expect(lines.at(-1)).toBe('then open localhost:5173')
      // anything wider than the box must scroll inside it, and the page itself never scrolls sideways
      const box = await pre.evaluate((el) => ({ over: el.scrollWidth > el.clientWidth, scroll: getComputedStyle(el).overflowX }))
      if (box.over) expect(['auto', 'scroll']).toContain(box.scroll)
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    })

    test('nothing with text is clipped without a way to scroll', async ({ page }) => {
      await page.goto(HOME)
      const clipped = await page.evaluate(() => [...document.querySelectorAll('body *')].filter((el) => {
        const e = el as HTMLElement, cs = getComputedStyle(e)
        if (!e.innerText?.trim() || cs.display === 'none' || cs.visibility === 'hidden') return false
        const hides = cs.overflowX === 'hidden' || cs.overflowX === 'clip'
        return hides && e.scrollWidth > e.clientWidth + 1 && e.closest('[aria-hidden="true"]') === null
      }).map((e) => `${e.tagName}.${(e as HTMLElement).className}`.slice(0, 80)))
      expect(clipped).toEqual([])
    })
  })
}

test.describe('public site: the hero', () => {
  test.use({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' })

  test('dragging the white car swaps in a simulated dashcam still; the measured gap shows the real frame', async ({ page }) => {
    await page.goto(HOME)
    const cam = page.locator('.cam img'), caption = page.locator('.cam > div').last()
    await expect(caption).toHaveText('Dashcam, just before B turns')
    await expect(page.getByRole('link', { name: 'Analyze a video' })).toHaveAttribute('href', '#run') // public: Run it yourself
    await expect(page.locator('#run')).toBeVisible()
    const gap = page.getByRole('slider', { name: 'Time gap between the cars' }).first()
    await gap.focus()
    await page.keyboard.press('End') // 4 s
    await expect(caption).toHaveText('Simulated, 4.00 s gap') // the stills load after the page; the caption waits for them
    await expect(cam).toHaveAttribute('src', /landing\/hero\/gap\/g400\.jpg$/)
    await expect(cam).toHaveJSProperty('complete', true)
    await expect(gap).toHaveAttribute('aria-valuetext', /No verdict/) // the verdict is the engine's, unchanged
  })
})

