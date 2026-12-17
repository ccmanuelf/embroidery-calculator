import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The whole path through the real wiring: the form, the backend, the database file and back to the screen.
// The worked job is the guide's first example (10,000 stitches, 5 colors, 6 trims, 1,500 pieces on Machine 2).

async function runWorkedJob(page: Page, name: string, compareHeads = '') {
  await page.goto('/')
  const form = page.getByTestId('job-form')
  await expect(form).toBeVisible()
  await form.getByLabel('Result name (optional)').fill(name)
  await form.getByLabel('Stitch count per logo').fill('10000')
  await form.getByLabel('Colors').fill('5')
  await form.getByLabel('Trims').fill('6')
  await form.getByLabel('Logos per piece').fill('1')
  await form.getByLabel('Pieces per hoop').fill('1')
  await form.getByLabel('Order quantity (pieces)').fill('1500')
  await form.getByLabel('Backing layers').fill('1')
  await form.getByLabel('Hoop', { exact: true }).selectOption('hoop-1')
  await form.getByLabel('Machine', { exact: true }).selectOption('machine-2')
  await form.getByLabel('Bobbin', { exact: true }).selectOption('L')
  await form.getByLabel('Heads compared, up to (1 to 24)').fill(compareHeads)
  await form.getByRole('button', { name: 'Calculate and save' }).click()
  await expect(page.getByTestId('result-name')).toHaveText(name)
}

function resultRow(page: Page, item: string) {
  const exact = new RegExp(`^${item.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`)
  return page.getByTestId('result').locator('.ag-row', { has: page.locator('[col-id="c1"]', { hasText: exact }) })
}

test('a job runs through the backend and its saved result shows the known answers', async ({ page }) => {
  await runWorkedJob(page, 'E2E order')
  await expect(resultRow(page, 'Cones to buy').locator('[col-id="c3"]')).toHaveText('22')
  await expect(resultRow(page, 'Backing, sheets to buy').locator('[col-id="c3"]')).toHaveText('1575')
  await expect(resultRow(page, 'Pieces per week').locator('[col-id="c2"]')).toHaveText('1,211.7')
  // Left empty, the heads table stops at Machine 2's own 6 heads, and its last row is the result above
  await expect(page.getByTestId('compare-heads-hint')).toHaveText("Leave empty for the machine's own 6 heads.")
  const heads = page.getByTestId('result-heads')
  await expect(heads.locator('.ag-row')).toHaveCount(6)
  await expect(heads.locator('.ag-row[row-index="5"] [col-id="c3"]')).toHaveText('1,211.7')
})

test('the heads table goes as far as the person picks', async ({ page }) => {
  await runWorkedJob(page, 'E2E four heads', '4')
  await expect(page.getByTestId('result-heads').locator('.ag-row')).toHaveCount(4)
  await runWorkedJob(page, 'E2E twelve heads', '12')
  await expect(page.getByTestId('result-heads').locator('.ag-row')).toHaveCount(12)
})

test('the saved result is listed, and its CSV export is a copy of it', async ({ page, request }) => {
  await runWorkedJob(page, 'E2E export')
  const href = await page.getByRole('link', { name: 'CSV' }).getAttribute('href')
  expect(href).toMatch(/^\/api\/results\/\d+\/export\/csv\?/)
  const csv = await (await request.get(href!)).text()
  expect(csv).toContain('Cones to buy')
  expect(csv).toMatch(/Cones to buy,[^\n]*,22,/)

  await page.getByRole('tab', { name: 'Saved results' }).click()
  await expect(page.getByRole('tabpanel').locator('.ag-row', { hasText: 'E2E export' })).toBeVisible()
})

test('a refused job names the field in words', async ({ page }) => {
  await page.goto('/')
  const form = page.getByTestId('job-form')
  await form.getByLabel('Stitch count per logo').fill('')
  await form.getByLabel('Order quantity (pieces)').fill('')
  await form.getByRole('button', { name: 'Calculate and save' }).click()
  await expect(page.getByTestId('job-problem')).toBeVisible()
  await expect(page.getByTestId('job-problem')).toContainText('Stitch count per logo')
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
