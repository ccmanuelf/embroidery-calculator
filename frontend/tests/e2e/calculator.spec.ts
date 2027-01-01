import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { expectResultGrids } from './helpers'

// The whole path through the real wiring: the form, the backend, the database file and back to the screen.
// Each test opens as a first visit (no last inputs), so it meets the sample order whatever ran before it. The app
// opens on the quick answer (simple.spec.ts); these tests open the Calculate tab, the full planner, first.

async function firstVisit(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await page.getByRole('tab', { name: /^(Calculate|Calcular)$/ }).click()
  await expect(page.getByTestId('job-form')).toBeVisible()
}

// The working detail under the answer starts folded; this opens one section with its own button.
async function openFold(scope: Page | Locator, section: string) {
  const toggle = scope.getByTestId(section).getByTestId('fold-toggle')
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
}

// The guide's first worked example: 10,000 stitches, 5 colors, 6 trims, 1,500 pieces on Machine 2.
async function workedJob(page: Page, compareHeads = '') {
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const form = page.getByTestId('job-form')
  await form.getByLabel('Stitch count per logo').fill('10000')
  await form.getByLabel('Colors').fill('5')
  await form.getByLabel('Trims').fill('6')
  await form.getByLabel('Order quantity (pieces)').fill('1500')
  await form.getByLabel('Machine', { exact: true }).selectOption('machine-2')
  await form.getByLabel('Heads compared, up to (1 to 24)').fill(compareHeads)
}

test('a first visit opens the sample order from a published study, with its answer and its note', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('sample-note')).toContainText('Based on a published study from a textile journal')
  // 21 heads at 4 heads per operator, at the 75% average running speed (Jan 1): the machine's 12.43 min cycle is
  // slower than the operator's 10 min, so the machine sets the pace
  // The rate leads (one head's pieces an hour), then the time, then the people (owner, Dec 20)
  await expect(page.getByTestId('answer-value')).toHaveText('4.8')
  await expect(page.getByTestId('rate-head')).toContainText('38.6')
  await expect(page.getByTestId('rate-job')).toContainText('810.7')
  await expect(page.getByTestId('answer-people-needed')).toHaveText('6 people needed')
  await expect(page.getByTestId('answer-people')).toContainText('5.25 operators for 21 heads, 4 heads each')
  await expect(page.getByTestId('answer-people')).toContainText('Limited by the machine')
  await expect(page.getByTestId('answer-people')).toContainText('Heads don\'t wait: the machine sets the pace')
  await expect(page.getByTestId('answer-people')).toContainText('Hooped on spare frames while the heads sew')
  await expect(page.getByTestId('guide-hint')).toContainText('sample order')
  // The sample names its own made-up product, so the answer says what the numbers are for
  await expect(page.locator('#job-product')).toHaveValue('Knit polo, sample style')
  await expect(page.getByTestId('answer-product')).toHaveText('For: Knit polo, sample style · Made-up, one-color logo')
  // The untouched sample's product follows a language switch, both ways
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByTestId('answer-product')).toHaveText('Para: Playera polo de muestra · Inventado, logo de un color')
  await expect(page.getByTestId('sample-note')).toContainText('Basada en un estudio publicado')
  await page.getByRole('button', { name: 'Inglés' }).click()
  await expect(page.getByTestId('answer-product')).toContainText('For: Knit polo, sample style')
  // Any change makes the order the person's own, and the note says the system adapts to them
  await page.getByLabel('Order quantity (pieces)').fill('2000')
  await expect(page.getByTestId('sample-note')).toContainText('configurable to be adapted')
})

test('a job answers while it is typed, names its defaults, and its saved result keeps the known answers', async ({ page }) => {
  await workedJob(page)
  // One head: 60 ÷ the machine's 17.833 min cycle, which sets the pace; 6 heads at 4 heads per operator: 1.5 operators
  await expect(page.getByTestId('answer-value')).toHaveText('3.4')
  await expect(page.getByTestId('answer-people-needed')).toHaveText('2 people needed')
  await expect(page.getByTestId('answer-people')).toContainText('1.50 operators for 6 heads, 4 heads each')
  await expect(page.getByTestId('answer-people')).toContainText('Limited by the machine')
  await expect(page.getByTestId('tile-cones')).toContainText('22')
  await expect(page.getByTestId('tile-backing')).toContainText('1,575')
  await expect(page.getByTestId('defaults-used')).toContainText('Hoop 1')
  // A default is named as the form names it, not by its key (here, the topping)
  await expect(page.getByTestId('defaults-used')).toContainText('Topping')
  await expect(page.getByTestId('defaults-used')).not.toContainText('topping')
  await openFold(page, 'heads')
  const heads = page.getByTestId('result-heads')
  // Left empty, the heads table stops at Machine 2's own 6 heads, and its last row is this machine's pieces per week
  await expect(heads.locator('.ag-row')).toHaveCount(6)
  await expect(heads.locator('.ag-row[row-index="5"] [col-id="c3"]')).toHaveText('928.6')

  // An order of one's own names no product until one is typed, and the answer says so
  await expect(page.getByTestId('answer-product')).toHaveText('For: product not named in the order')
  await page.getByLabel('Product or style').fill('Example polo, style 1001')
  await page.getByLabel('Description', { exact: true }).fill('Example knit')
  await expect(page.getByTestId('answer-product')).toHaveText('For: Example polo, style 1001 · Example knit')
  await expect(page.getByTestId('answer-value')).toHaveText('3.4')

  await page.getByLabel('Result name (optional)').fill('E2E order')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  const href = await page.getByTestId('exports').getByRole('link', { name: 'CSV' }).getAttribute('href')
  const csv = await (await page.request.get(href!)).text()
  // 5 colors and no per-color rows: at least one cone per color, and 22 by length, so 22 to buy (Jan 1)
  expect(csv).toMatch(/"Cones to buy, at least one per color",[^\n]*,22,/)
  expect(csv).toContain('Product,"Example polo, style 1001"')
  expect(csv).toContain('Description,Example knit')
  // Once saved, the button says so and waits for a change, and the hint no longer asks to save
  await expect(page.getByTestId('save')).toBeDisabled()
  await expect(page.getByTestId('save')).toHaveText('Saved')
  await expect(page.getByTestId('guide-hint')).toContainText('Saved as E2E order')
  await page.getByLabel('Result name (optional)').fill('E2E order 2')
  await expect(page.getByTestId('save')).toBeEnabled()
  await expect(page.getByTestId('save')).toHaveText('Save result')

  await page.getByRole('tab', { name: 'Saved results' }).click()
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'E2E order' }).click()
  await expect(page.getByTestId('result-name')).toHaveText('E2E order')
  await expect(page.getByTestId('result').getByTestId('answer-value')).toHaveText('3.4')
  await expect(page.getByTestId('result').getByTestId('answer-product')).toHaveText('For: Example polo, style 1001 · Example knit')
})

test('a saved job keeps its export links when the person opens another tab and comes back', async ({ page }) => {
  await workedJob(page)
  await page.getByLabel('Result name (optional)').fill('E2E tabs')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  await page.getByRole('tab', { name: 'Guide' }).click()
  await expect(page.getByTestId('guide')).toBeVisible()
  await page.getByRole('tab', { name: 'Calculate' }).click()
  await expect(page.getByTestId('exports')).toBeVisible()
  await expect(page.getByTestId('save')).toHaveText('Saved')
  await expect(page.getByLabel('Stitch count per logo')).toHaveValue('10000')
  // A screen reader still hears the answer after the trip
  await expect(page.getByTestId('answer-card').locator('[aria-live="polite"]')).toContainText('pieces')
  // A language switch redraws the same saved result: it stays saved, and its export links follow the language
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByTestId('save')).toHaveText('Guardado')
  await expect(page.getByTestId('exports')).toBeVisible()
  await expect(page.getByTestId('exports').getByRole('link', { name: 'CSV' })).toHaveAttribute('href', /lang=es/)
  await expect(page.getByTestId('answer-card').locator('[aria-live="polite"]')).toContainText('piezas')
})

test('the settings show no default line under a setting, in either language', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Settings and lists' }).click()
  await expect(page.getByText('Estimated until verified').first()).toBeVisible()
  await expect(page.getByText(/^Default /)).toHaveCount(0)
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByText('Estimado hasta verificar').first()).toBeVisible()
  await expect(page.getByText(/^Inicial /)).toHaveCount(0)
})

test('the lists name each row and show no row code, in both languages', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Settings and lists' }).click()
  const hoops = page.locator('[data-list="hoops"]')
  await expect(hoops.getByText('Hoop 1', { exact: true })).toBeVisible()
  await expect(page.getByText(/^(hoop|thread|machine|bobbin)-\d+$/)).toHaveCount(0)
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(hoops.getByText('Bastidor 1', { exact: true })).toBeVisible()
  await expect(page.getByText(/^(hoop|thread|machine|bobbin)-\d+$/)).toHaveCount(0)
})

test('the math behind every number shows each formula with this run\'s numbers', async ({ page }) => {
  await workedJob(page)
  const math = page.getByTestId('math')
  // Folded until asked for; See the math opens it and takes the reader there
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(math.getByTestId('math-body')).toBeHidden()
  await page.getByRole('button', { name: 'See the math' }).click()
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(math.getByTestId('math-body')).toBeVisible()
  // nine steps: the operator model adds People after Capacity, and the rate follows them
  await expect(math.getByTestId('math-step')).toHaveCount(9)
  await expect(math).toContainText('Head minutes per piece = larger of ((Head minutes per piece, machine side), (Head minutes per piece, operator side))')
  await expect(math).toContainText('= ((((10000) × (1) × (6)) ÷ (1000)) × ((1) + ((20) ÷ (100)))) = 72')
  await expect(math).toContainText('Pieces per week = ((Pieces per machine hour) × (Machine hours per week))')
})

test('the answer leads and the working detail starts folded, each section one press away', async ({ page }) => {
  await workedJob(page)
  await expect(page.getByTestId('answer-value')).toHaveText('3.4')
  // The answer, what to buy and the inputs that took a default stay in view
  await expect(page.getByTestId('tile-cones')).toBeVisible()
  await expect(page.getByTestId('defaults-used')).toBeVisible()
  // The settings that are estimated until verified are counted in view while their table is folded
  await expect(page.getByTestId('estimate-count')).toBeVisible()
  // The seed tags 24 settings as estimated; 9 are the picture's, which this job did not use, so 15 count here
  await expect(page.getByTestId('estimate-count')).toHaveText('15 settings are estimated until verified')
  // Each detail section shows its heading and a button; its content waits behind it
  const folded = { math: 'math-step', heads: 'result-heads', rows: 'result-rows', 'settings-used': 'result-settings' }
  for (const [section, content] of Object.entries(folded)) {
    const toggle = page.getByTestId(section).getByTestId('fold-toggle')
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await expect(page.getByTestId(section).getByTestId(content).first()).toBeHidden()
    const body = await toggle.getAttribute('aria-controls')
    await expect(page.locator(`[id="${body}"]`)).toBeHidden()
  }
  // The button names its section for a screen reader, and opens and closes from the keyboard
  await expect(page.getByRole('button', { name: 'Show Results' })).toHaveCount(1)
  const rows = page.getByTestId('rows').getByTestId('fold-toggle')
  await rows.focus()
  await page.keyboard.press('Enter')
  await expect(rows).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('result-rows').locator('.ag-row').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Hide Results' })).toBeFocused()
  await page.keyboard.press('Space')
  await expect(rows).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('result-rows')).toBeHidden()
  // Opening one leaves the others as they were
  await expect(page.getByTestId('settings-used').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
})

test('a saved result opens folded too, with every number behind its button', async ({ page }) => {
  await workedJob(page)
  await page.getByLabel('Result name (optional)').fill('E2E folded')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  await page.getByRole('tab', { name: 'Saved results' }).click()
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'E2E folded' }).click()
  await expect(page.getByTestId('result-name')).toHaveText('E2E folded')
  const saved = page.getByTestId('result')
  await expect(saved.getByTestId('math').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(saved.getByTestId('math-body')).toBeHidden()
  await openFold(saved, 'settings-used')
  await expect(saved.getByTestId('result-settings').locator('.ag-row').first()).toBeVisible()
})

// The result's tables are built while their sections are folded; once a section opens, its rows and header are rule
// 4's 32 px and 36 px, and every column that sizes to its content shows it whole (Mac check, Dec 23: the plan year
// read "202" at 1280 and 1500 px).
for (const width of [1280, 1500]) {
  test(`the result's tables keep 32 px rows and show each sized column whole once opened, at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    await firstVisit(page)
    for (const section of ['rows', 'heads', 'settings-used'])
      await openFold(page, section)
    // Rule 4: once opened, each table's rows are 32 px and its header 36 px, as in every other grid
    await expectResultGrids(page, 32, 36, `${width} px`)
    const yearRow = page.getByTestId('result-settings').locator('.ag-row').filter({ has: page.locator('[col-id="c0"]', { hasText: /^Plan year$/ }) })
    const year = yearRow.locator('[col-id="c1"]')
    await expect(year).toHaveText('2027')
    // Clipped text is wider (scrollWidth) than the box that shows it (clientWidth); the grid measures again as it
    // comes into view, so each check waits for that
    await expect.poll(() => year.evaluate(el => el.scrollWidth > el.clientWidth)).toBe(false)
    // Every column but the one flexible text column, which takes the room left (rows: the item; settings: the name),
    // its cells and its heading's words
    const sized = { 'result-rows': 'c1', 'result-heads': '', 'result-settings': 'c0' }
    for (const [grid, flexible] of Object.entries(sized)) {
      const cells = page.getByTestId(grid).locator(`.ag-cell:not([col-id="${flexible}"]), .ag-header-cell:not([col-id="${flexible}"]) .ag-header-cell-text`)
      expect(await cells.count(), grid).toBeGreaterThan(0)
      await expect.poll(() => cells.evaluateAll(all => all
        .filter(el => el.scrollWidth > el.clientWidth)
        .map(el => `${el.closest('[col-id]')?.getAttribute('col-id')}: ${el.textContent}`)), { message: grid }).toEqual([])
    }
  })
}

test('the form asks in the order a job arrives, and the answer reads rate, time, people', async ({ page }) => {
  await firstVisit(page)
  const sections = await page.getByTestId('job-form').locator('section.step').evaluateAll(all => all.map(el => el.getAttribute('data-testid')))
  expect(sections).toEqual(['job-logo', 'job-order', 'job-floor'])
  // The answer arrives from the backend a moment after the page opens; wait for all three parts before reading their order
  for (const id of ['answer-rate', 'answer-time', 'answer-people'])
    await expect(page.getByTestId('answer-card').getByTestId(id)).toBeVisible()
  const parts = await page.getByTestId('answer-card').locator('[data-testid^="answer-"]').evaluateAll(all => all.map(el => el.getAttribute('data-testid')))
  const order = ['answer-rate', 'answer-time', 'answer-people'].map(id => parts.indexOf(id))
  expect(order.every(i => i >= 0)).toBe(true)
  expect([...order].sort((x, y) => x - y)).toEqual(order)
})

test('a due date says whether the order fits and what would finish it', async ({ page }) => {
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const form = page.getByTestId('job-form')
  await form.getByLabel('Stitch count per logo').fill('2000')
  await form.getByLabel('Colors').fill('3')
  await form.getByLabel('Order quantity (pieces)').fill('1000')
  await form.getByLabel('Machine', { exact: true }).selectOption('machine-1')
  const due = new Date()
  due.setDate(due.getDate() + 14)
  const iso = `${due.getFullYear()}-${String(due.getMonth() + 1).padStart(2, '0')}-${String(due.getDate()).padStart(2, '0')}`
  await form.getByLabel('Due date (optional)').fill(iso)
  // The guide's due-date example: 92 machine hours left against the 166.92 the order takes, its 15 min setup included
  await expect(page.getByTestId('answer-due')).toContainText('The order is 74.92 h short')
  await expect(page.getByTestId('answer-people')).toContainText(`To finish by ${iso}: 2 heads of this kind and 1 person`)
})

test('the heads table goes as far as the person picks', async ({ page }) => {
  await workedJob(page, '4')
  await openFold(page, 'heads')
  await expect(page.getByTestId('result-heads').locator('.ag-row')).toHaveCount(4)
  await page.getByLabel('Heads compared, up to (1 to 24)').fill('12')
  await expect(page.getByTestId('result-heads').locator('.ag-row')).toHaveCount(12)
})

test('a value out of range is refused with the field named in words', async ({ page }) => {
  await workedJob(page, '25')
  await expect(page.getByTestId('job-problem')).toContainText('Heads compared, up to')
  await expect(page.getByTestId('answer-empty')).toBeVisible()
})

test('clearing the order asks first, and Undo brings it back', async ({ page }) => {
  await workedJob(page)
  await page.getByTestId('clear-order').click()
  await expect(page.getByTestId('clear-question')).toBeVisible()
  await expect(page.getByTestId('clear-keep')).toBeFocused()
  await page.getByTestId('clear-yes').click()
  await expect(page.getByLabel('Stitch count per logo')).toHaveValue('')
  await page.getByTestId('undo-note').getByRole('button').click()
  await expect(page.getByLabel('Stitch count per logo')).toHaveValue('10000')
})

test('color rows paste from a spreadsheet', async ({ page }) => {
  await workedJob(page)
  await page.getByTestId('add-color').click()
  const first = page.getByTestId('per-color').getByLabel('Color 1: Stitches')
  await first.focus()
  await page.evaluate(() => {
    const data = new DataTransfer()
    data.setData('text/plain', '4000\tThread item 1\n6000\tThread item 2\n')
    document.activeElement!.dispatchEvent(new ClipboardEvent('paste', { clipboardData: data, bubbles: true, cancelable: true }))
  })
  await expect(page.getByTestId('per-color').getByLabel('Color 2: Stitches')).toHaveValue('6000')
  await expect(page.getByTestId('undo-note')).toContainText('Pasted 2 color rows')
})

test('a settings change saves a new version with its note', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Settings and lists' }).click()
  const versions = page.getByTestId('versions')
  await expect(versions).toBeVisible()
  const before = await versions.locator('li').count()
  await expect(page.getByRole('columnheader', { name: 'Waste (%)' })).toBeVisible()
  await page.getByLabel('Bobbin thread waste').fill('21')
  await page.getByLabel('Note for this version (optional)').fill('E2E waste change')
  await page.getByRole('button', { name: 'Save as a new version' }).click()
  await expect(versions.locator('li')).toHaveCount(before + 1)
  await expect(versions).toContainText('E2E waste change')
})

test('the guide shows its worked examples in both languages', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Guide' }).click()
  await expect(page.getByTestId('guide')).toContainText('Cones to buy')
  await page.getByRole('button', { name: 'Spanish' }).click()
  await page.getByRole('tab', { name: 'Guía' }).click()
  await expect(page.getByTestId('guide')).toContainText('Conos a comprar')
})

test('a typed bobbin life is used and marked as typed', async ({ page }) => {
  await workedJob(page)
  // The calculated life depends on the bobbin waste setting, which another test changes, so only its form is checked.
  await expect(page.getByLabel('Stitches one bobbin lasts')).toHaveAttribute('placeholder', /^Calculated: [0-9,]+$/)
  await page.getByLabel('Stitches one bobbin lasts').fill('25000')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  const href = await page.getByTestId('exports').getByRole('link', { name: 'CSV' }).getAttribute('href')
  const csv = await (await page.request.get(href!)).text()
  expect(csv).toContain('Bobbin changes counted every (typed),,"25,000",,stitches')
})

// A made-up DST logo, built byte by byte: the 512-byte header, a block of 30 stitches moving right, three jumps (one
// trim), a color stop, a block of 20 stitches moving down, and the end record. No real design file is used.
function dstLogo() {
  const header = Buffer.alloc(512, 0x20)
  header.write('LA:e2e logo', 0, 'latin1')
  const right = [0x01, 0x00, 0x03] // a stitch 0.1 mm to the right
  const down = [0x80, 0x00, 0x03] // a stitch 0.1 mm down
  const jump = [0x01, 0x00, 0x83] // a jump 0.1 mm to the right
  const records = [
    ...Array.from({ length: 30 }, () => right),
    jump,
    jump,
    jump,
    [0x00, 0x00, 0xC3], // a color stop
    ...Array.from({ length: 20 }, () => down),
    [0x00, 0x00, 0xF3], // the end
  ]
  return Buffer.concat([header, Buffer.from(records.flat())])
}

test('a DST file fills the logo, each field says where its number came from, and the exports say so too', async ({ page }) => {
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const form = page.getByTestId('job-form')
  const chooser = page.waitForEvent('filechooser')
  await page.getByTestId('design-file-pick').click()
  await (await chooser).setFiles({ name: 'e2e-logo.dst', mimeType: 'application/octet-stream', buffer: dstLogo() })
  // 50 stitches in two blocks; three jumps after a stitch make one trim; 3.2 x 2.0 mm of stitches
  await expect(form.getByLabel('Stitch count per logo')).toHaveValue('50')
  await expect(form.getByLabel('Colors')).toHaveValue('2')
  await expect(form.getByLabel('Trims')).toHaveValue('1')
  await expect(page.getByTestId('design-file-summary')).toContainText('e2e-logo.dst: 50 stitches in 2 colors, 1 trim, 0.13 x 0.08 in')
  await expect(page.getByTestId('design-file-summary')).toContainText('Stitches in each color block: 30 · 20')
  for (const key of ['stitches', 'colors', 'trims'])
    await expect(page.getByTestId(`mark-${key}`)).toHaveText('from file')
  await form.getByLabel('Order quantity (pieces)').fill('100')
  await form.getByLabel('Colors').fill('3')
  await expect(page.getByTestId('mark-colors')).toHaveText('typed over the file\'s 2')
  await expect(page.getByTestId('from-file')).toContainText('e2e-logo.dst · 0.13 x 0.08 in')
  await expect(page.getByTestId('from-file-chips').locator('li')).toHaveText([/Stitch count per logo\s*50/, /Trims\s*1/])
  await expect(page.getByTestId('typed-over-file').locator('li')).toHaveText([/Colors\s*3 \(file 2\)/])

  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  const href = await page.getByTestId('exports').getByRole('link', { name: 'CSV' }).getAttribute('href')
  const csv = await (await page.request.get(href!)).text()
  expect(csv).toContain('Design file,e2e-logo.dst · 0.13 x 0.08 in')
  expect(csv).toContain('Read from the design file,"Stitch count per logo 50, Trims 1"')

  // A file that is not a DST design says why and changes nothing
  const again = page.waitForEvent('filechooser')
  await page.getByTestId('design-file-pick').click()
  await (await again).setFiles({ name: 'photo.png', mimeType: 'image/png', buffer: Buffer.from('\x89PNG not a design') })
  await expect(page.getByTestId('design-file-problem')).toContainText('That is not a DST design file')
  await expect(form.getByLabel('Stitch count per logo')).toHaveValue('50')
  await expect(form.getByLabel('Colors')).toHaveValue('3')
  // The message follows a language switch, both ways
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByTestId('design-file-problem')).toContainText('Ese no es un archivo de diseño DST')
  await expect(page.getByTestId('mark-colors')).toHaveText('escrito sobre el 2 del archivo')
  await page.getByRole('button', { name: 'Inglés' }).click()
  await expect(page.getByTestId('design-file-problem')).toContainText('That is not a DST design file')
})

// A made-up logo picture: the three shapes of backend/tests/test_picture.py (a 100 x 60 block, a 10 x 80 bar and a
// 2 x 90 line on 200 x 100 transparent pixels), drawn with Pillow. No real logo is used.
const THREE_SHAPES = readFileSync(fileURLToPath(new URL('../fixtures/three-shapes.png', import.meta.url)))

test('a picture and its width estimate the stitches, each field says so, and a region type can change', async ({ page }) => {
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const form = page.getByTestId('job-form')
  const chooser = page.waitForEvent('filechooser')
  await page.getByTestId('picture-pick').click()
  await (await chooser).setFiles({ name: 'three-shapes.png', mimeType: 'image/png', buffer: THREE_SHAPES })
  await expect(page.getByTestId('picture-summary')).toContainText('three-shapes.png: 3 color regions; the logo is 140 x 90 of the picture\'s 200 x 100 pixels')
  await expect(page.getByTestId('picture-needs-size')).toBeVisible()
  // 4 in = 101.6 mm across the logo's 140 pixels (its margin trimmed): 0.725714 mm a pixel; the height follows the
  // logo's proportions, 90 pixels: 2.57 in
  await page.getByTestId('picture-width').fill('4')
  await expect(page.getByTestId('picture-height')).toHaveValue('2.57')
  await expect(page.getByTestId('picture-range')).toHaveText('Estimated 4,065 to 11,049 stitches; the middle, 7,557, fills the stitch count. 3 colors.')
  await expect(form.getByLabel('Stitch count per logo')).toHaveValue('7557')
  await expect(form.getByLabel('Colors')).toHaveValue('3')
  for (const key of ['stitches', 'colors'])
    await expect(page.getByTestId(`mark-${key}`)).toHaveText('from the picture')
  await expect(page.getByTestId('picture-region-1')).toContainText('3,476 to 9,796')
  // the line, 1.42 mm wide, is counted partly as a satin
  await expect(page.getByTestId('picture-type-3').locator('option[value="auto"]')).toHaveText('running line to satin, 92% satin (by width)')

  // Leaving the bar out moves both fields, since they still held the estimate's numbers
  await page.getByTestId('picture-type-2').selectOption('ignore')
  await expect(page.getByTestId('picture-range')).toContainText('3,752 to 10,357 stitches; the middle, 7,055')
  await expect(form.getByLabel('Stitch count per logo')).toHaveValue('7055')
  await expect(form.getByLabel('Colors')).toHaveValue('2')

  // A number typed over the estimate stays the person's own
  await form.getByLabel('Stitch count per logo').fill('4000')
  await expect(page.getByTestId('mark-stitches')).toHaveText('typed over the estimate\'s 7,055')
  await form.getByLabel('Order quantity (pieces)').fill('100')
  await expect(page.getByTestId('from-picture')).toContainText('three-shapes.png · 4.00 x 2.57 in')
  await expect(page.getByTestId('typed-over-picture').locator('li')).toHaveText([/Stitch count per logo\s*4,000 \(estimate 7,055\)/])
  await expect(page.getByTestId('math')).toContainText('Stitches estimated from the picture')

  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  const href = await page.getByTestId('exports').getByRole('link', { name: 'CSV' }).getAttribute('href')
  const csv = await (await page.request.get(href!)).text()
  expect(csv).toContain('Logo picture,three-shapes.png · 4.00 x 2.57 in')
  expect(csv).toContain('Typed over the picture\'s estimate,"Stitch count per logo 4,000 (estimate 7,055)"')

  // A file that is not a picture says why and changes nothing
  const again = page.waitForEvent('filechooser')
  await page.getByTestId('picture-pick').click()
  await (await again).setFiles({ name: 'notes.png', mimeType: 'image/png', buffer: Buffer.from('not a picture') })
  await expect(page.getByTestId('picture-problem')).toContainText('That is not a JPEG or PNG picture')
  await expect(form.getByLabel('Stitch count per logo')).toHaveValue('4000')
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByTestId('picture-problem')).toContainText('No es una imagen JPEG o PNG')
  await expect(page.getByTestId('mark-stitches')).toHaveText('escrito sobre el 7,055 del estimado')
})

// How much of a field's width its text needs and has: the text as the field's own font draws it, against the room
// inside its padding (and beside a dropdown's arrow).
async function textRoom(field: Locator, text: string) {
  return field.evaluate((el: HTMLElement, s: string) => {
    const css = getComputedStyle(el)
    const ctx = document.createElement('canvas').getContext('2d')!
    ctx.font = `${css.fontStyle} ${css.fontWeight} ${css.fontSize} ${css.fontFamily}`
    const arrow = el.tagName === 'SELECT' ? 24 : 0
    return { need: ctx.measureText(s).width, room: el.clientWidth - Number.parseFloat(css.paddingLeft) - Number.parseFloat(css.paddingRight) - arrow }
  }, text)
}

test.describe('at phone width in Spanish', () => {
  test.use({ viewport: { width: 390, height: 900 } })

  test('the sample order reads whole: the machine, the defaults, the hint and the shift column', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('language', 'es'))
    await firstVisit(page)
    await expect(page.getByTestId('defaults-used')).toContainText('Cubridor')
    await expect(page.getByTestId('defaults-used')).not.toContainText('topping')

    // The picked machine's name shows whole in its dropdown
    const machine = page.locator('#job-machine')
    const picked = await machine.evaluate((el: HTMLSelectElement) => el.options[el.selectedIndex]!.text)
    // A shipped machine name reads in Spanish on the Spanish page
    expect(picked).toContain('Máquina 4')
    const fit = await textRoom(machine, picked)
    expect(fit.need).toBeLessThanOrEqual(fit.room)

    // The heads-per-operator hint shows whole in its field, and so does every hint in its row
    expect(await page.locator('#job-heads_per_operator').getAttribute('placeholder')).toBe('Predeterminado: 4')
    const row = page.getByTestId('job-floor').locator('input[placeholder]')
    expect(await row.count()).toBeGreaterThanOrEqual(3)
    for (const field of await row.all()) {
      const hintFit = await textRoom(field, (await field.getAttribute('placeholder'))!)
      expect(hintFit.need, await field.getAttribute('id') ?? '').toBeLessThanOrEqual(hintFit.room)
    }

    // The shift's hours stay on one line in the rate table's header
    const shift = page.getByTestId('answer-rate').locator('thead th').nth(2)
    await expect(shift).toContainText('Por turno')
    const lines = await shift.evaluate((th) => {
      const node = [...th.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent!.includes('('))!
      const text = node.textContent!
      const range = document.createRange()
      range.setStart(node, text.indexOf('('))
      range.setEnd(node, text.indexOf(')') + 1)
      return new Set([...range.getClientRects()].filter(r => r.width > 0).map(r => Math.round(r.top))).size
    })
    expect(lines).toBe(1)
  })

  test('the one-run setting picker takes the row and says the picked setting whole', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('language', 'es'))
    await firstVisit(page)
    const group = page.getByTestId('one-run')
    const picker = page.locator('#one-pick')
    // Nothing picked yet: the line names nothing, as the dropdown shows nothing
    await expect(page.getByTestId('one-pick-name')).toHaveText('')
    await picker.selectOption('bobbin_bom_unit')
    // The dropdown spans the row, with Agregar under it
    const box = (await picker.boundingBox())!
    const row = (await picker.locator('xpath=ancestor::div[contains(@class, "orow")]').boundingBox())!
    expect(box.width).toBeGreaterThanOrEqual(row.width - 1)
    const add = (await group.getByRole('button', { name: 'Agregar' }).boundingBox())!
    expect(add.y).toBeGreaterThanOrEqual(box.y + box.height)
    // The longest name, too long for any phone's dropdown, reads whole on the line under it
    const name = page.getByTestId('one-pick-name')
    await expect(name).toBeVisible()
    await expect(name).toHaveText('Unidad del hilo de bobina en la lista de materiales')
    expect(await name.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
    // Added, a setting with no unit is labelled with no empty brackets; one with a unit names it
    await group.getByRole('button', { name: 'Agregar' }).click()
    await expect(page.locator('label[for="one-bobbin_bom_unit"]')).toHaveText('Unidad del hilo de bobina en la lista de materiales')
    // Its choices read as Settings and lists names them, not as their codes
    await expect(page.locator('#one-bobbin_bom_unit option')).toHaveText(['libras', 'piezas'])
    await picker.selectOption('heads_per_operator')
    await group.getByRole('button', { name: 'Agregar' }).click()
    await expect(page.locator('label[for="one-heads_per_operator"]')).toHaveText('Cabezas por operador (cabezas)')
  })
})

// The product fields and the answer's product line read whole, in both languages, on a phone and on a laptop.
for (const width of [390, 1280]) {
  for (const lang of ['en', 'es'] as const) {
    test(`the product reads whole at ${width} px in ${lang}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 })
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await firstVisit(page)
      // The sample's product and description fill their fields; a long typed one wraps in the answer, never past it
      const line = page.getByTestId('answer-product')
      await expect(line).toContainText(lang === 'en' ? 'For: Knit polo, sample style' : 'Para: Playera polo de muestra')
      // The sample's product and description show whole in their fields
      for (const id of ['#job-product', '#job-description']) {
        const field = page.locator(id)
        const fit = await textRoom(field, await field.inputValue())
        expect(fit.need, id).toBeLessThanOrEqual(fit.room)
      }
      await page.locator('#job-product').fill('W'.repeat(120))
      await expect(line).toContainText('W'.repeat(40))
      const spill = await line.evaluate(el => el.scrollWidth - el.clientWidth)
      expect(spill).toBeLessThanOrEqual(0)
      const card = await line.evaluate(el => ({ line: el.getBoundingClientRect().right, card: el.parentElement!.getBoundingClientRect().right }))
      expect(card.line).toBeLessThanOrEqual(card.card)
      // Each hint shows whole in its field (measured as the field draws it, whatever the field holds now)
      for (const id of ['#job-product', '#job-description']) {
        const field = page.locator(id)
        const fit = await textRoom(field, (await field.getAttribute('placeholder'))!)
        expect(fit.need, id).toBeLessThanOrEqual(fit.room)
      }
    })
  }
}

test('a result saved unnamed reads Order or Orden in the page\'s language, on the hint, the list and the result', async ({ page }) => {
  await workedJob(page)
  await expect(page.getByTestId('answer-value')).toHaveText('3.4')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
  const hint = page.getByTestId('guide-hint')
  await expect(hint).toContainText(/Saved as Order \d+\./)
  const n = /Saved as Order (\d+)\./.exec((await hint.textContent())!)![1]!
  // The answer is asked again in Spanish, and the hint still names the saved result, in Spanish
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(hint).toContainText(`Guardado como Orden ${n}.`)
  await page.getByRole('tab', { name: 'Resultados guardados' }).click()
  const row = page.getByRole('tabpanel').locator('.ag-row', { hasText: `Orden ${n}` })
  await expect(row).toHaveCount(1)
  await row.click()
  await expect(page.getByTestId('result-name')).toHaveText(`Orden ${n}`)
  await page.getByRole('button', { name: 'Inglés' }).click()
  await expect(page.getByTestId('result-name')).toHaveText(`Order ${n}`)
})
