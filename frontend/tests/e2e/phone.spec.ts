import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

// The whole app on a 360 x 800 phone, in English and in Spanish (Mac check, Dec 23: tabs 26 px tall, header buttons
// 36 to 42 px, 13 px text on the full planner, the app's name cut off). Every tab is opened: the quick answer, the full
// planner with every part it can show (a design file, a picture, a color row, a setting for one run, the clear
// question, the exports and every working section), the saved results and one result, Settings and lists with every
// section and list, Accounts, in solo and in team mode, and the guide. On each, through the real page:
// - nothing is wider than the screen, and the page never scrolls sideways (a table or a grid may scroll inside its
//   own box);
// - every visible button, link, field, dropdown and tab is at least 44 px tall, and an icon-only one 44 px wide too;
// - no visible text is under 14 px;
// - no word stands one letter per line, and every field is wide enough to show its whole value;
// - the app's name in the header shows whole.

const words = (lang: 'en' | 'es') => JSON.parse(readFileSync(fileURLToPath(new URL(`../../src/locales/${lang}.json`, import.meta.url)), 'utf8'))

interface Report { overflow: number, wide: string[], tight: string[], small: string[], broken: string[], narrow: string[], title: string[] }
const clean: Report = { overflow: 0, wide: [], tight: [], small: [], broken: [], narrow: [], title: [] }

// Measured in the page. Allowed, each with its reason:
// - a checkbox or a radio button inside its label: the label is the tap target, and it is the box measured;
// - anything inside a box that clips it sideways (a table's or a grid's own scroll box) counts as inside the screen
//   when that box itself is, since what it hides is scrolled to, not cut off;
// - a fixed bar (the slim answer bar, a toast) is placed against the screen, not in the page, and does not widen it;
// - a hidden file field (sr-only, 1 px) is not visible: its button is the tap target;
// - a grid's cells and in-cell editors keep the 32 px rows of visual standard rule 4, and are not opened here.
async function measure(page: Page): Promise<Report> {
  return page.evaluate(() => {
    const vw = window.innerWidth
    const report = { overflow: Math.max(0, document.documentElement.scrollWidth - vw), wide: [] as string[], tight: [] as string[], small: [] as string[], broken: [] as string[], narrow: [] as string[], title: [] as string[] }
    const visible = (el: Element) => {
      const box = el.getBoundingClientRect()
      const style = getComputedStyle(el)
      return box.width > 1 && box.height > 1 && style.visibility !== 'hidden' && style.display !== 'none' && Number.parseFloat(style.opacity) > 0
    }
    const name = (el: Element) => `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}.${[...el.classList].slice(0, 3).join('.')}: ${(el.textContent || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40)}`
    const fixed = (el: Element) => {
      for (let at: Element | null = el; at; at = at.parentElement) {
        if (getComputedStyle(at).position === 'fixed')
          return true
      }
      return false
    }
    const clipped = (el: Element) => {
      for (let at = el.parentElement; at && at !== document.body; at = at.parentElement) {
        const style = getComputedStyle(at)
        if (style.overflowX !== 'visible') {
          const box = at.getBoundingClientRect()
          if (box.right <= vw + 0.5 && box.left >= -0.5)
            return true
        }
      }
      return false
    }
    for (const el of document.body.querySelectorAll('*')) {
      if (!visible(el))
        continue
      const box = el.getBoundingClientRect()
      const style = getComputedStyle(el)
      if ((box.right > vw + 0.5 || box.left < -0.5) && !fixed(el) && !clipped(el))
        report.wide.push(`${Math.round(box.left)}..${Math.round(box.right)} ${name(el)}`)
      const size = Number.parseFloat(style.fontSize)
      for (const node of el.childNodes) {
        const text = node.nodeType === Node.TEXT_NODE ? node.textContent!.trim() : ''
        if (!text)
          continue
        if (size < 14)
          report.small.push(`${size}px ${name(el)}`)
        // A word one letter per line: a text holding a word of more than 3 letters, drawn narrower than about two
        // letters (a bracket or a sign alone, as in "= ((", is no word)
        const range = document.createRange()
        range.selectNodeContents(node)
        const drawn = range.getBoundingClientRect()
        if (/\p{L}{4}/u.test(text) && drawn.width > 0 && drawn.width < size * 1.2)
          report.broken.push(`${Math.round(drawn.width)}px wide ${name(el)}`)
      }
      if (el.matches('button, a[href], input:not([type="hidden"]), select, textarea, [role="tab"]')) {
        const target = el.matches('input[type="checkbox"], input[type="radio"]') && el.closest('label') ? el.closest('label')! : el
        const tbox = target.getBoundingClientRect()
        const iconOnly = !el.matches('input, select, textarea') && !(el.textContent ?? '').trim()
        if (tbox.height < 44 || (iconOnly && tbox.width < 44))
          report.tight.push(`${Math.round(tbox.width)}x${Math.round(tbox.height)} ${name(el)}`)
      }
      // A field shows its whole value: the value, drawn in the field's own font, fits between its paddings
      if (el instanceof HTMLInputElement && el.value && !['checkbox', 'radio', 'file', 'date', 'password'].includes(el.type)) {
        const pen = document.createElement('canvas').getContext('2d')!
        pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
        const room = el.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight)
        const need = pen.measureText(el.value).width
        if (need > room + 0.5)
          report.narrow.push(`${Math.round(need)} > ${Math.round(room)} ${name(el)} "${el.value.slice(0, 30)}"`)
      }
    }
    const h1 = document.querySelector('header h1')
    if (!h1 || h1.scrollWidth > h1.clientWidth)
      report.title.push(h1 ? `${h1.scrollWidth} > ${h1.clientWidth} ${name(h1)}` : 'no title')
    return report
  })
}

// Every part of a screen that can be checked at once is, so one run names every miss.
async function check(page: Page, screen: string) {
  // The grids size their columns once the fonts are in; let the layout settle first
  await page.evaluate(() => document.fonts.ready)
  await page.waitForTimeout(150)
  expect.soft(await measure(page), screen).toEqual(clean)
}

async function openFolds(scope: Locator) {
  for (const section of ['math', 'rows', 'heads', 'settings-used']) {
    const toggle = scope.getByTestId(section).getByTestId('fold-toggle')
    if (await toggle.count() && await toggle.getAttribute('aria-expanded') === 'false') {
      await toggle.click()
      await expect(toggle).toHaveAttribute('aria-expanded', 'true')
    }
  }
}

// The same made-up DST logo as calculator.spec.ts: 30 stitches, a trim, a color stop, 20 stitches, the end.
function dstLogo() {
  const header = Buffer.alloc(512, 0x20)
  header.write('LA:phone logo', 0, 'latin1')
  const records = [
    ...Array.from({ length: 30 }, () => [0x01, 0x00, 0x03]),
    [0x01, 0x00, 0x83],
    [0x01, 0x00, 0x83],
    [0x01, 0x00, 0x83],
    [0x00, 0x00, 0xC3],
    ...Array.from({ length: 20 }, () => [0x80, 0x00, 0x03]),
    [0x00, 0x00, 0xF3],
  ]
  return Buffer.concat([header, Buffer.from(records.flat())])
}
const THREE_SHAPES = readFileSync(fileURLToPath(new URL('../fixtures/three-shapes.png', import.meta.url)))

async function tab(page: Page, label: string) {
  await page.getByRole('tab', { name: label, exact: true }).click()
  await expect(page.getByRole('tab', { name: label, exact: true })).toHaveAttribute('aria-selected', 'true')
}

for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  test.describe(`at 360 px in ${lang}`, () => {
    test.use({ viewport: { width: 360, height: 800 } })

    test('every tab fits the phone: no sideways scroll, 44 px tap targets, no text under 14 px, the name whole', async ({ page }) => {
      test.setTimeout(120_000)
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
      await page.goto('/')
      await expect(page.getByTestId('simple-form')).toBeVisible()
      await check(page, 'quick answer')

      // The full planner on the sample, every working section open
      await tab(page, w.tabs.calculate)
      await expect(page.getByTestId('job-form')).toBeVisible()
      await expect(page.getByTestId('answer-value')).toBeVisible()
      await openFolds(page.getByRole('tabpanel'))
      await check(page, 'full planner, the sample')

      // An order of one's own with all the planner can show: a design file, a picture with its regions, a color row
      // and a setting for this run only
      await page.getByTestId('start-own').click()
      const form = page.getByTestId('job-form')
      const file = page.waitForEvent('filechooser')
      await page.getByTestId('design-file-pick').click()
      await (await file).setFiles({ name: 'phone-logo.dst', mimeType: 'application/octet-stream', buffer: dstLogo() })
      await expect(page.getByTestId('design-file-summary')).toBeVisible()
      const picture = page.waitForEvent('filechooser')
      await page.getByTestId('picture-pick').click()
      await (await picture).setFiles({ name: 'three-shapes.png', mimeType: 'image/png', buffer: THREE_SHAPES })
      await page.getByTestId('picture-width').fill('4')
      await expect(page.getByTestId('picture-regions')).toBeVisible()
      await form.locator('#job-quantity').fill('100')
      await page.getByTestId('add-color').click()
      const one = page.getByTestId('one-run')
      await one.locator('#one-pick').selectOption({ index: 1 })
      await one.getByRole('button', { name: w.job.oneRunAdd, exact: true }).click()
      await expect(one.locator('.orow').first()).toBeVisible()
      await form.locator('#job-name').fill(`Phone ${lang}`)
      await page.getByTestId('save').click()
      await expect(page.getByTestId('exports')).toBeVisible()
      await openFolds(page.getByRole('tabpanel'))
      // The clear question closes once the focus leaves it, so it is asked last
      await page.getByTestId('clear-order').click()
      await expect(page.getByTestId('clear-question')).toBeVisible()
      await check(page, 'full planner, an order of one\'s own')
      await page.getByTestId('clear-keep').click()

      // The saved results, then the one just saved
      await tab(page, w.tabs.results)
      const row = page.getByRole('tabpanel').locator('.ag-row', { hasText: `Phone ${lang}` })
      await expect(row).toHaveCount(1)
      await check(page, 'saved results')
      await row.click({ position: { x: 20, y: 10 } })
      await expect(page.getByTestId('result-name')).toHaveText(`Phone ${lang}`)
      await openFolds(page.getByTestId('result'))
      await check(page, 'a saved result')

      // Settings and lists: every group and every list shows at once, with their Add and Remove buttons
      await tab(page, w.tabs.settings)
      await expect(page.getByTestId('settings')).toBeVisible()
      await expect(page.locator('[data-list="hoops"] .ag-row').first()).toBeVisible()
      await check(page, 'settings and lists')

      await tab(page, w.tabs.accounts)
      await expect(page.getByTestId('accounts')).toBeVisible()
      await check(page, 'accounts, solo mode')

      await tab(page, w.tabs.guide)
      await expect(page.getByTestId('guide')).toBeVisible()
      await check(page, 'guide')
    })

    test('Accounts in team mode fits the phone too', async ({ page }) => {
      // Team mode's own screen, drawn from made-up accounts, so the shared database stays in solo mode for the other
      // tests
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.route('**/api/me', route => route.fulfill({ json: { mode: 'team', signed_in: true, username: 'admin', role: 'admin' } }))
      await page.route('**/api/users', route => route.fulfill({ json: [
        { id: 1, username: 'admin', role: 'admin', active: true },
        { id: 2, username: 'line-leader', role: 'creator', active: true },
        { id: 3, username: 'planner', role: 'poweruser', active: false },
      ] }))
      await page.goto('/')
      await tab(page, w.tabs.accounts)
      await expect(page.getByTestId('users-table')).toBeVisible()
      await check(page, 'accounts, team mode')
    })
  })
}
