import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { expectResultGrids, expectRows, gridBoxes } from './helpers'

// The whole app on a 360 x 800 phone, in English and in Spanish (Mac check, Dec 23: tabs 26 px tall, header buttons
// 36 to 42 px, 13 px text on the full planner, the app's name cut off). Every tab is opened: the quick answer, the full
// planner with every part it can show (a design file, a picture, a color row, a setting for one run, the clear
// question, the exports and every working section), the saved results and one result, Settings and lists with every
// section and list, Accounts, in solo and in team mode, and the guide. On each, through the real page:
// - nothing is wider than the screen, and the page never scrolls sideways (a table or a grid may scroll inside its
//   own box);
// - every visible button, link, field, dropdown and tab is at least 44 px tall, and an icon-only one 44 px wide too;
// - no visible text is under 14 px;
// - no word stands one letter per line, and every field is wide enough to show its whole value, and its grey hint
//   (the placeholder an empty field shows, such as "Default: 1") whole, last digit included;
// - the app's name in the header shows whole.
// In team mode's Accounts, every dropdown (a user's role, the new account's role) shows its whole value too.

const words = (lang: 'en' | 'es') => JSON.parse(readFileSync(fileURLToPath(new URL(`../../src/locales/${lang}.json`, import.meta.url)), 'utf8'))

interface Report { overflow: number, wide: string[], tight: string[], small: string[], broken: string[], narrow: string[], hint: string[], title: string[] }
const clean: Report = { overflow: 0, wide: [], tight: [], small: [], broken: [], narrow: [], hint: [], title: [] }

// Measured in the page. Allowed, each with its reason:
// - a checkbox or a radio button inside its label: the label is the tap target, and it is the box measured;
// - anything inside a box that clips it sideways (a table's or a grid's own scroll box) counts as inside the screen
//   when that box itself is, since what it hides is scrolled to, not cut off;
// - a fixed bar (the slim answer bar, a toast) is placed against the screen, not in the page, and does not widen it;
// - a hidden file field (sr-only, 1 px) is not visible: its button is the tap target.
// A grid's rows and header are 48 px on a phone (visual standard rule 4, the owner's "Fix all three", Dec 23), and an
// editor opened in a Settings list's cell is measured like any other field (gridOnPhone, below).
async function measure(page: Page): Promise<Report> {
  return page.evaluate(() => {
    const vw = window.innerWidth
    const report = { overflow: Math.max(0, document.documentElement.scrollWidth - vw), wide: [] as string[], tight: [] as string[], small: [] as string[], broken: [] as string[], narrow: [] as string[], hint: [] as string[], title: [] as string[] }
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
        // A word one letter per line: a text holding a word of more than 3 letters, drawn on more than one line and
        // narrower than about two letters (a bracket or a sign alone, as in "= ((", is no word). A short word drawn
        // whole on one line, such as the guide's bold "fill", is not broken however narrow its letters are.
        const range = document.createRange()
        range.selectNodeContents(node)
        const drawn = range.getBoundingClientRect()
        if (/\p{L}{4}/u.test(text) && drawn.width > 0 && drawn.width < size * 1.2 && range.getClientRects().length > 1)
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
      // An empty field's grey hint shows whole too, drawn in the field's own font (a placeholder takes it), so a number
      // in it ("Predeterminado: 1") never loses its last digit to the box's edge (Mac check at 360 px, Dec 23). It is
      // broad on purpose: every placeholder is measured, text hints such as product and description included, since
      // a Spanish hint that doesn't fit its box on a phone is a fault too
      if (el instanceof HTMLInputElement && !el.value && el.placeholder && !['checkbox', 'radio', 'file', 'date', 'password'].includes(el.type)) {
        const pen = document.createElement('canvas').getContext('2d')!
        pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
        const room = el.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight)
        const need = pen.measureText(el.placeholder).width
        if (need > room + 0.5)
          report.hint.push(`${Math.round(need)} > ${Math.round(room)} ${name(el)} "${el.placeholder.slice(0, 40)}"`)
      }
    }
    const h1 = document.querySelector('header h1')
    if (!h1 || h1.scrollWidth > h1.clientWidth)
      report.title.push(h1 ? `${h1.scrollWidth} > ${h1.clientWidth} ${name(h1)}` : 'no title')
    return report
  })
}

// Every visible dropdown in the scope shows its whole value: the picked option's words, in the dropdown's own font,
// fit between its paddings with room left for its arrow (Chromium draws it 15 px wide with 4 px on each side; 20 px
// is allowed here). The Mac check at 360 px, Dec 23, found Accounts' role dropdowns squeezed to about 20 px in Spanish
// and 27 px in English, the role unreadable.
async function cutDropdowns(scope: Locator): Promise<string[]> {
  return scope.evaluate((root) => {
    const misses: string[] = []
    for (const el of root.querySelectorAll('select')) {
      const box = el.getBoundingClientRect()
      if (box.width <= 1 || box.height <= 1 || getComputedStyle(el).visibility === 'hidden')
        continue
      const style = getComputedStyle(el)
      const words = el.selectedOptions[0]?.textContent?.trim() ?? ''
      const pen = document.createElement('canvas').getContext('2d')!
      pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
      const room = el.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight) - 20
      const need = pen.measureText(words).width
      if (!words || need > room + 0.5)
        misses.push(`${Math.round(need)} > ${Math.round(room)} ${el.getAttribute('aria-label') || el.id}: "${words}"`)
    }
    return misses
  })
}

// Two made-up user names longer than the phone's name column, with no space in them (Mac check, Dec 24: a long name ran
// into its role dropdown): one with hyphens, where a line can break, and one with none, which must still wrap.
// Long enough that the phone's line (about 310 px at 360 px) cannot hold it, so its break after a hyphen is tested
const LONG_NAME = 'example-very-long-user-name-for-the-phone-with-hyphens-all-along'
const LONG_NAME_UNBROKEN = 'exampleverylongusernamewithnohyphensatallforthephone'

// Team mode's made-up accounts, drawn by the Accounts tests at 360 px and at 1280 px: short names, a long hyphenated one,
// one long word, and one person not active.
const TEAM_USERS = [
  { id: 1, username: 'admin', role: 'admin', active: true },
  { id: 2, username: 'line-leader', role: 'creator', active: true },
  { id: 3, username: 'planner', role: 'poweruser', active: false },
  { id: 4, username: LONG_NAME, role: 'reader', active: true },
  { id: 5, username: LONG_NAME_UNBROKEN, role: 'reader', active: true },
  { id: 6, username: 'sweepadmin', role: 'admin', active: true },
  { id: 7, username: 'example-poweruser', role: 'poweruser', active: true },
]

// Team mode's Accounts screen, drawn from TEAM_USERS, so the shared database stays in solo mode for the other tests.
async function openTeamAccounts(page: Page, lang: 'en' | 'es', tabLabel: string) {
  await page.addInitScript(l => localStorage.setItem('language', l), lang)
  await page.route('**/api/me', route => route.fulfill({ json: { mode: 'team', signed_in: true, username: 'admin', role: 'admin' } }))
  await page.route('**/api/users', route => route.fulfill({ json: TEAM_USERS }))
  await page.goto('/')
  await tab(page, tabLabel)
  await expect(page.getByTestId('users-table')).toBeVisible()
  await page.evaluate(() => document.fonts.ready)
}

// Each active box's name starts with the word a phone shows beside it ("Active", "Activa"; WCAG 2.5.3, label in name)
// and names the person; whether it is ticked says on or off.
async function expectActiveBoxes(page: Page, w: { accounts: { activeOf: string } }) {
  for (const user of TEAM_USERS) {
    const box = page.getByRole('checkbox', { name: w.accounts.activeOf.replace('{name}', user.username), exact: true })
    if (user.active)
      await expect(box).toBeChecked()
    else
      await expect(box).not.toBeChecked()
  }
}

// In each row of the users table, the name's drawn words (every line, when it wraps) keep at least 8 px clear of the
// role dropdown and never overlap it: 8 px or more to its left when the two sit side by side (wider than a phone), or
// 8 px or more above it when the phone stacks the row (the owner's "Fix all four", Dec 24).
async function nameGaps(table: Locator): Promise<string[]> {
  return table.evaluate((root) => {
    const misses: string[] = []
    for (const row of root.querySelectorAll('tbody tr')) {
      const cell = row.querySelector('td')
      const role = row.querySelector('select')
      if (!cell || !role)
        continue
      const range = document.createRange()
      range.selectNodeContents(cell)
      const name = range.getBoundingClientRect()
      const box = role.getBoundingClientRect()
      const sideBySide = name.bottom > box.top && name.top < box.bottom
      const gap = sideBySide ? box.left - name.right : box.top - name.bottom
      const overlap = name.right > box.left && name.left < box.right && name.bottom > box.top && name.top < box.bottom
      if (overlap || gap < 8)
        misses.push(`${Math.round(gap * 10) / 10} px ${sideBySide ? 'beside' : 'above'} "${(cell.textContent ?? '').trim()}"`)
    }
    return misses
  })
}

// Wider than a phone, every two neighbours in the users table keep 8 px or more between them (review of the last four
// spots, Dec 24: at 700 px and wider "Active" touched "Password", and each role dropdown touched its active box, 0 px
// apart): each column heading's drawn words and the next heading's, and in each row the role dropdown, the active box,
// the new password field and its button, each to the next one beside it. Two neighbours count only when they sit side
// by side (they share some height); the phone's stacked rows are left to nameGaps and the phone test.
async function columnGaps(table: Locator): Promise<string[]> {
  return table.evaluate((root) => {
    const misses: string[] = []
    const drawn = (el: Element) => {
      const range = document.createRange()
      range.selectNodeContents(el)
      return range.getBoundingClientRect()
    }
    const pairs = (boxes: { what: string, box: DOMRect }[]) => {
      for (let i = 0; i + 1 < boxes.length; i++) {
        const [a, b] = [boxes[i]!, boxes[i + 1]!]
        if (a.box.width <= 1 || b.box.width <= 1 || !(a.box.bottom > b.box.top && a.box.top < b.box.bottom))
          continue
        const gap = b.box.left - a.box.right
        if (gap < 8)
          misses.push(`${Math.round(gap * 10) / 10} px between ${a.what} and ${b.what}`)
      }
    }
    const head = root.querySelector('thead')
    if (head && getComputedStyle(head).position !== 'absolute')
      pairs([...head.querySelectorAll('th')].map(th => ({ what: `heading "${th.textContent!.trim()}"`, box: drawn(th) })))
    for (const row of root.querySelectorAll('tbody tr')) {
      const who = row.getAttribute('data-user')
      const controls = [row.querySelector('select'), row.querySelector('input[type="checkbox"]'), row.querySelector('input[type="password"]'), row.querySelector('button')]
      pairs(controls.filter(el => el).map(el => ({ what: `${el!.tagName.toLowerCase()}${el!.getAttribute('type') ? `[${el!.getAttribute('type')}]` : ''} of "${who}"`, box: el!.getBoundingClientRect() })))
    }
    return misses
  })
}

// Each user's name as the phone draws it, line by line (letters grouped by the line they are drawn on), with the most
// lines it may take: the name's width on one line, in the cell's own font, over the table's width less the cell's
// paddings and one letter's width (the most a line can leave unused when the name breaks inside a word), rounded up.
// The table's width, not the cell's, so a name column squeezed to a sliver counts as a fault.
async function nameLines(table: Locator): Promise<{ name: string, lines: string[], most: number }[]> {
  return table.evaluate((root) => {
    const out: { name: string, lines: string[], most: number }[] = []
    for (const row of root.querySelectorAll('tbody tr')) {
      const cell = row.querySelector('td')
      const text = cell?.firstChild ? [...cell.childNodes].find(node => node.nodeType === Node.TEXT_NODE && node.textContent!.trim()) : undefined
      if (!cell || !text)
        continue
      const raw = text.textContent!
      const lines: { top: number, letters: string }[] = []
      for (let i = 0; i < raw.length; i++) {
        if (!raw[i]!.trim())
          continue
        const range = document.createRange()
        range.setStart(text, i)
        range.setEnd(text, i + 1)
        const top = Math.round(range.getBoundingClientRect().top)
        const line = lines.find(l => Math.abs(l.top - top) < 4)
        if (line)
          line.letters += raw[i]
        else
          lines.push({ top, letters: raw[i]! })
      }
      const style = getComputedStyle(cell)
      const pen = document.createElement('canvas').getContext('2d')!
      pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
      const room = root.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight)
      const need = pen.measureText(raw.trim()).width
      out.push({ name: raw.trim(), lines: lines.sort((a, b) => a.top - b.top).map(l => l.letters), most: Math.ceil(need / (room - Number.parseFloat(style.fontSize))) })
    }
    return out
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

const LISTS = ['thread_items', 'hoops', 'machines', 'bobbins']

// On a phone every Settings list's rows and header are 48 px, and an editor opened in a cell (a name, then a number) is
// at least 44 px tall with text of at least 14 px, measured with the rest of the screen while it is open. Escape leaves
// the cell as stored.
async function gridOnPhone(page: Page, screen: string) {
  for (const list of LISTS)
    await expectRows(page.locator(`[data-list="${list}"]`), 48, 48, `${screen}, ${list}`)
  const machines = page.locator('[data-list="machines"]')
  for (const field of ['name', 'heads']) {
    const cell = machines.locator(`.ag-row[row-index="0"] [col-id="${field}"]`)
    const before = await cell.textContent()
    await cell.click()
    const editor = machines.locator('.ag-cell-inline-editing input')
    await expect(editor).toBeVisible()
    await expect(editor).toBeFocused()
    const drawn = await editor.evaluate((el) => {
      const box = el.getBoundingClientRect()
      return { height: box.height, font: Number.parseFloat(getComputedStyle(el).fontSize) }
    })
    expect.soft(drawn.height, `${screen}, the ${field} cell's editor height`).toBeGreaterThanOrEqual(44)
    expect.soft(drawn.font, `${screen}, the ${field} cell's editor text`).toBeGreaterThanOrEqual(14)
    await check(page, `${screen}, the ${field} cell's editor open`)
    await editor.press('Escape')
    await expect(machines.locator('.ag-cell-inline-editing')).toHaveCount(0)
    await expect(cell).toHaveText(before ?? '')
  }
}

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
      // The result's tables, built while folded, are 48 px too once opened (rule 4)
      await expectResultGrids(page.getByRole('tabpanel'), 48, 48, 'full planner, the sample')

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
      await gridOnPhone(page, 'settings and lists')

      await tab(page, w.tabs.accounts)
      await expect(page.getByTestId('accounts')).toBeVisible()
      await check(page, 'accounts, solo mode')

      await tab(page, w.tabs.guide)
      await expect(page.getByTestId('guide')).toBeVisible()
      await check(page, 'guide')
    })

    test('Accounts in team mode fits the phone too', async ({ page }) => {
      await openTeamAccounts(page, lang, w.tabs.accounts)
      await check(page, 'accounts, team mode')
      // Each user's role (seven users) and the new account's role show whole, in the language's own words
      const accounts = page.getByTestId('accounts')
      await expect(accounts.locator('select')).toHaveCount(8)
      await expect(page.getByLabel(w.accounts.roleOf.replace('{name}', 'planner'), { exact: true })).toHaveValue('poweruser')
      await page.evaluate(() => document.fonts.ready)
      expect.soft(await cutDropdowns(accounts), 'accounts, team mode: every dropdown shows its whole value').toEqual([])
      // Each user's name keeps clear of the role dropdown beside it, both long names included (Mac check, Dec 24), and
      // the page still does not scroll sideways
      await expect(page.locator(`[data-user="${LONG_NAME_UNBROKEN}"]`)).toBeVisible()
      expect.soft(await nameGaps(page.getByTestId('users-table')), 'accounts, team mode: every name keeps 8 px or more from its role').toEqual([])
      expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), 'accounts, team mode: no sideways page scroll').toBeLessThanOrEqual(0)
      // Names wrap where they sensibly can (Mac check, Dec 24: "sweepadmin" drawn on 4 lines, "example-poweruser" on 7):
      // a name that fits the phone's line is drawn on 1 line, a hyphenated one breaks only after a hyphen, and one long
      // word breaks inside itself only as often as the line's width makes it
      const drawn = await nameLines(page.getByTestId('users-table'))
      expect(drawn.map(d => d.name).sort()).toEqual(['admin', 'example-poweruser', LONG_NAME, LONG_NAME_UNBROKEN, 'line-leader', 'planner', 'sweepadmin'].sort())
      for (const short of ['admin', 'line-leader', 'planner', 'sweepadmin', 'example-poweruser'])
        expect.soft(drawn.find(d => d.name === short)?.lines, `accounts, team mode: "${short}" on one line`).toEqual([short])
      const hyphenated = drawn.find(d => d.name === LONG_NAME)!
      expect.soft(hyphenated.lines.join(''), 'accounts, team mode: the hyphenated name, every letter drawn').toBe(LONG_NAME)
      expect.soft(hyphenated.lines.length, `accounts, team mode: the hyphenated name wraps on a phone (${hyphenated.lines.join(' | ')})`).toBeGreaterThan(1)
      expect.soft(hyphenated.lines.slice(0, -1).filter(line => !line.endsWith('-')), `accounts, team mode: the hyphenated name breaks only after a hyphen (${hyphenated.lines.join(' | ')})`).toEqual([])
      const unbroken = drawn.find(d => d.name === LONG_NAME_UNBROKEN)!
      expect.soft(unbroken.lines.length, `accounts, team mode: the long word on no more lines than it needs (${unbroken.lines.join(' | ')})`).toBeLessThanOrEqual(unbroken.most)
      // The table itself needs no swipe either: the password field and its button are in reach (Mac check, Dec 24)
      expect.soft(await page.getByTestId('users-table').evaluate(el => el.scrollWidth - el.clientWidth), 'accounts, team mode: no sideways scroll inside the table').toBeLessThanOrEqual(0)
      await expectActiveBoxes(page, w)
    })
  })
}

// Wider than a phone, team mode's users table stays a table (review of the final recheck's pull request, Dec 24): the
// column headings show (not moved into the rows), each person's row is drawn as a table row, the active box's own word
// is hidden (its column heading says it), and every name keeps 8 px or more to the left of its role dropdown, the
// side-by-side case of nameGaps.
for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  test(`at 1280 px in ${lang}, Accounts in team mode keeps its table`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 })
    await openTeamAccounts(page, lang, w.tabs.accounts)
    const table = page.getByTestId('users-table')
    await expect(table.locator('thead tr')).toBeVisible()
    // sr-only would leave the headings 1 px wide, placed absolutely and clipped to nothing: visible to Playwright, not to
    // a reader
    expect(await table.locator('thead').evaluate((el) => {
      const box = el.getBoundingClientRect()
      const style = getComputedStyle(el)
      return { position: style.position, clipped: style.clip !== 'auto' && style.clip !== '', wide: box.width > 100, tall: box.height > 10 }
    }), `1280 px in ${lang}: the column headings drawn, not sr-only`).toEqual({ position: 'static', clipped: false, wide: true, tall: true })
    expect(await table.locator('thead th').allInnerTexts()).toEqual([w.signIn.username, w.accounts.role, w.accounts.active, w.signIn.password])
    const rows = table.locator('tbody tr')
    await expect(rows).toHaveCount(TEAM_USERS.length)
    expect(await rows.evaluateAll(all => all.map(row => getComputedStyle(row).display)), `1280 px in ${lang}: each row drawn as a table row`).toEqual(TEAM_USERS.map(() => 'table-row'))
    expect(await table.locator('label span').evaluateAll(all => all.map(span => getComputedStyle(span).display)), `1280 px in ${lang}: the active box's own word hidden`).toEqual(TEAM_USERS.map(() => 'none'))
    expect.soft(await nameGaps(table), `1280 px in ${lang}: every name keeps 8 px or more to the left of its role`).toEqual([])
    expect.soft(await columnGaps(table), `1280 px in ${lang}: every two neighbouring headings and controls keep 8 px or more`).toEqual([])
    await expectActiveBoxes(page, w)
  })
}

// Wider than a phone, a very long name wraps instead of squeezing the role column (Mac recheck at 1280 px, Dec 24: the
// one-word name pressed the role dropdowns until "Usuario avanzado" was cut). At 1920, 1280, 900 and 720 px, in English
// and in Spanish, with the 52-letter name and the long hyphenated one: every role dropdown in the users table is wide enough
// for every role's words, the one it shows and the ones it can be changed to (in its own font, between its paddings,
// with 20 px for its arrow), each name keeps 8 px or more to the left of its role, every two neighbouring headings and
// controls keep 8 px or more (columnGaps), and neither the page nor the table scrolls sideways.
for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  for (const width of [1920, 1280, 900, 720]) {
    test(`at ${width} px in ${lang}, a very long name wraps and every role shows whole`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 })
      await openTeamAccounts(page, lang, w.tabs.accounts)
      const table = page.getByTestId('users-table')
      await expect(table.locator('thead tr')).toBeVisible()
      await expect(table.locator(`[data-user="${LONG_NAME_UNBROKEN}"]`)).toBeVisible()
      expect(LONG_NAME_UNBROKEN).toHaveLength(52)
      const cut = await table.evaluate((root) => {
        const misses: string[] = []
        for (const el of root.querySelectorAll('select')) {
          const style = getComputedStyle(el)
          const pen = document.createElement('canvas').getContext('2d')!
          pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
          const room = el.clientWidth - Number.parseFloat(style.paddingLeft) - Number.parseFloat(style.paddingRight) - 20
          for (const option of el.options) {
            const need = pen.measureText(option.textContent!.trim()).width
            if (need > room + 0.5)
              misses.push(`${Math.round(need)} > ${Math.round(room)} ${el.getAttribute('aria-label')}: "${option.textContent!.trim()}"`)
          }
        }
        return misses
      })
      await expect(table.locator('select')).toHaveCount(TEAM_USERS.length)
      expect.soft(cut, `${width} px in ${lang}: every role's words fit every role dropdown`).toEqual([])
      expect.soft(await nameGaps(table), `${width} px in ${lang}: every name keeps 8 px or more to the left of its role`).toEqual([])
      expect.soft(await columnGaps(table), `${width} px in ${lang}: every two neighbouring headings and controls keep 8 px or more`).toEqual([])
      expect.soft(await table.evaluate(el => el.scrollWidth - el.clientWidth), `${width} px in ${lang}: no sideways scroll inside the table`).toBeLessThanOrEqual(0)
      expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), `${width} px in ${lang}: no sideways page scroll`).toBeLessThanOrEqual(0)
    })
  }
}

// The guide's worked examples (Mac check, Dec 24): at 360 px and at 1280 px, in English and in Spanish, every example box
// fits the screen, nothing in it is wider than the box (scrollWidth within clientWidth, every label and value inside its
// edges), and its last line, the expected answer, shows whole inside the box.
for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  for (const width of [360, 1280]) {
    test(`at ${width} px in ${lang}, every guide example box wraps and shows its last line`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 })
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
      await page.goto('/')
      await tab(page, w.tabs.guide)
      const boxes = page.getByTestId('guide').locator('dl')
      await expect(boxes.first()).toBeVisible()
      await page.evaluate(() => document.fonts.ready)
      const count = await boxes.count()
      expect(count, `${width} px in ${lang}: the guide's example boxes`).toBeGreaterThanOrEqual(5)
      for (let n = 0; n < count; n++) {
        const box = boxes.nth(n)
        await box.scrollIntoViewIfNeeded()
        const misses = await box.evaluate((dl) => {
          const out: string[] = []
          const edge = dl.getBoundingClientRect()
          if (dl.scrollWidth > dl.clientWidth)
            out.push(`box scrolls sideways: ${dl.scrollWidth} > ${dl.clientWidth}`)
          if (edge.left < -0.5 || edge.right > window.innerWidth + 0.5)
            out.push(`box off the screen: ${Math.round(edge.left)}..${Math.round(edge.right)}`)
          for (const item of dl.querySelectorAll('dt, dd')) {
            const at = item.getBoundingClientRect()
            if (item.scrollWidth > item.clientWidth || at.left < edge.left - 0.5 || at.right > edge.right + 0.5)
              out.push(`cut: "${(item.textContent ?? '').trim().slice(0, 40)}"`)
          }
          const last = dl.querySelector('dd:last-of-type')
          const at = last?.getBoundingClientRect()
          if (!last || !at || at.width <= 1 || at.height <= 1 || at.bottom > edge.bottom + 0.5 || at.top < edge.top - 0.5)
            out.push('the last line (the expected answer) does not show whole')
          return out
        })
        expect.soft(misses, `${width} px in ${lang}, example ${n + 1}`).toEqual([])
      }
    })
  }
}

// In the guide's example boxes a number stays on the line of the word after it, its unit or the thing it counts (Mac
// recheck, Dec 24: 17 values split in English and 26 in Spanish, such as "1,211.7 / pieces" and "1 / person"). At
// 360 px and 1280 px, in both languages, every label and value of every box is split into its words; for each word that
// is a number ("1,211.7", "48%", "(1", "-74.67"), its first letter and the last letter of the next word are drawn on
// one line.
for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  for (const width of [360, 1280]) {
    test(`at ${width} px in ${lang}, every number in a guide example box shares its line with the word after it`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 })
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
      await page.goto('/')
      await tab(page, w.tabs.guide)
      const guide = page.getByTestId('guide')
      await expect(guide.locator('dl').first()).toBeVisible()
      await page.evaluate(() => document.fonts.ready)
      const found = await guide.evaluate((root) => {
        const split: string[] = []
        let pairs = 0
        for (const item of root.querySelectorAll('dl dt, dl dd')) {
          // The item's letters, each with the text node and offset it is drawn from
          const letters: { node: Text, at: number }[] = []
          let text = ''
          const walker = document.createTreeWalker(item, NodeFilter.SHOW_TEXT)
          for (let node = walker.nextNode() as Text | null; node; node = walker.nextNode() as Text | null) {
            for (let at = 0; at < node.data.length; at++)
              letters.push({ node, at })
            text += node.data
          }
          const top = (i: number) => {
            const range = document.createRange()
            range.setStart(letters[i]!.node, letters[i]!.at)
            range.setEnd(letters[i]!.node, letters[i]!.at + 1)
            return range.getClientRects()[0]?.top ?? Number.NaN
          }
          const tokens = [...text.matchAll(/\S+/g)]
          for (let n = 0; n + 1 < tokens.length; n++) {
            const word = tokens[n]!
            if (!/^[(\-\u2212]?\d/.test(word[0]))
              continue
            const next = tokens[n + 1]!
            pairs++
            const first = top(word.index!)
            const last = top(next.index! + next[0].length - 1)
            if (!(Math.abs(first - last) < 4))
              split.push(`"${word[0]} / ${next[0]}" in "${text.trim().replace(/\s+/g, ' ').slice(0, 60)}"`)
          }
        }
        return { split, pairs }
      })
      expect(found.pairs, `${width} px in ${lang}: numbers measured in the guide's example boxes`).toBeGreaterThanOrEqual(40)
      expect.soft(found.split, `${width} px in ${lang}: a number split from the word after it`).toEqual([])
    })
  }
}

// Wider than a phone, the full planner's number fields sit in several columns, and every grey hint there still shows
// whole, last digit included (Mac check, Dec 24: "Predeterminado: 21", the heads to compare, 134 px in CI, had 130 px
// at 742, 906 and 1210 px). 1920 px is checked too, since the page's container widens from 1800 px. Measured on the
// sample (its 21-head machine, the calculated bobbin life) and on an empty order of one's own (no result yet, so the
// bobbin field says it is calculated from the bobbin), in English and in Spanish.
for (const lang of ['en', 'es'] as const) {
  const w = words(lang)
  for (const width of [742, 906, 1210, 1280, 1920]) {
    test(`at ${width} px in ${lang}, every grey hint on the full planner shows whole`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 })
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
      await page.goto('/')
      await tab(page, w.tabs.calculate)
      await expect(page.getByTestId('answer-value')).toBeVisible()
      await expect(page.locator('#job-compare_heads')).toHaveAttribute('placeholder', w.job.defaultIs.replace('{value}', '21'))
      await page.evaluate(() => document.fonts.ready)
      expect.soft((await measure(page)).hint, `${width} px in ${lang}, the sample`).toEqual([])

      await page.getByTestId('start-own').click()
      await expect(page.locator('#job-bobbin_stitches')).toHaveAttribute('placeholder', w.job.bobbinCalculatedPlain)
      expect.soft((await measure(page)).hint, `${width} px in ${lang}, an empty order of one's own`).toEqual([])
    })
  }
}

// Wider than a phone, rule 4 holds as before: 32 px rows and a 36 px header. A window narrowed to a phone and back
// lays the same grids out again at 48 px and then at 32 px, with no reload.
test.describe('at 1280 px', () => {
  test('grid rows stay 32 px and the header 36 px; narrowed to a phone they are 48 px, and 32 px again once widened', async ({ page }) => {
    const w = words('en')
    await page.addInitScript(() => localStorage.setItem('language', 'en'))
    await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
    await page.goto('/')
    await tab(page, w.tabs.settings)
    await expect(page.locator('[data-list="machines"] .ag-row').first()).toBeVisible()
    await page.evaluate(() => document.fonts.ready)
    for (const list of LISTS)
      await expectRows(page.locator(`[data-list="${list}"]`), 32, 36, `1280 px, ${list}`)

    await page.setViewportSize({ width: 360, height: 800 })
    for (const list of LISTS)
      await expect.poll(async () => Math.round((await gridBoxes(page.locator(`[data-list="${list}"]`))).rows[0]!.height), `narrowed, ${list}`).toBe(48)
    for (const list of LISTS)
      await expectRows(page.locator(`[data-list="${list}"]`), 48, 48, `narrowed to 360 px, ${list}`)

    await page.setViewportSize({ width: 1280, height: 800 })
    for (const list of LISTS)
      await expect.poll(async () => Math.round((await gridBoxes(page.locator(`[data-list="${list}"]`))).rows[0]!.height), `widened, ${list}`).toBe(32)
    for (const list of LISTS)
      await expectRows(page.locator(`[data-list="${list}"]`), 32, 36, `widened to 1280 px, ${list}`)
  })
})

// The broken-word rule fires: a word planted in a box one letter wide is drawn one letter per line and is reported,
// and a short word planted whole on one line is not, however narrow its letters are.
test.describe('the broken-word rule', () => {
  test.use({ viewport: { width: 360, height: 800 } })

  test('reports a word drawn one letter per line, and not a short word on one line', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('language', 'en'))
    await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
    await page.goto('/')
    await expect(page.getByTestId('simple-form')).toBeVisible()
    await page.evaluate(() => {
      const broken = document.createElement('p')
      broken.id = 'planted-broken'
      broken.textContent = 'Hooping'
      broken.style.cssText = 'width: 8px; font-size: 16px; word-break: break-all;'
      const short = document.createElement('b')
      short.id = 'planted-short'
      short.textContent = 'fill'
      short.style.cssText = 'font-size: 16px; white-space: nowrap;'
      document.body.append(broken, short)
    })
    const report = await measure(page)
    expect(report.broken.filter(line => line.includes('#planted-broken'))).toHaveLength(1)
    expect(report.broken.filter(line => line.includes('#planted-short'))).toEqual([])
  })
})
