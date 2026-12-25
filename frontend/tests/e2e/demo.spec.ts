import type { Browser, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

// The page's own English words, read as the other browser tests read their files (Playwright loads specs as ES
// modules, where a JSON import needs an import attribute).
const en = JSON.parse(readFileSync(new URL('../../src/locales/en.json', import.meta.url), 'utf8'))

// The public demo (EMBROIDERY_DEMO=1, SPEC AC23) through the real page and the real backend, started as the demo by
// playwright.config.ts: two browsers are two visitors, each with its own cookie, and neither sees the other's run.
const demo = `http://127.0.0.1:${process.env.EMBROIDERY_DEMO_PORT}`

async function visitor(browser: Browser): Promise<Page> {
  const context = await browser.newContext({ baseURL: demo })
  return context.newPage()
}

test('two visitors: A runs and saves, B never sees it; the line, the bar, no Accounts tab, no settings save', async ({ browser }) => {
  const a = await visitor(browser)
  await a.goto('/')
  await expect(a.getByTestId('demo-line')).toHaveText(en.demo.line)
  await expect(a.getByTestId('demo-sent')).toHaveText(en.demo.sent)
  await expect(a.getByTestId('who')).toHaveText(en.who.demo)
  await expect(a.getByRole('tablist').first().getByRole('tab')).toHaveText([en.tabs.simple, en.tabs.calculate, en.tabs.results, en.tabs.settings, en.tabs.guide])
  await expect(a.getByRole('tab', { name: en.tabs.accounts })).toHaveCount(0)

  // A new visitor opens on the sample; A saves it under a name of its own.
  await a.getByRole('tab', { name: en.tabs.calculate }).click()
  await expect(a.getByTestId('job-form')).toBeVisible()
  await expect(a.getByTestId('sample-note')).toBeVisible()
  await a.getByLabel(en.job.name).fill('Visitor A order')
  await a.getByTestId('save').click()
  await expect(a.getByTestId('exports')).toBeVisible()

  await a.getByRole('tab', { name: en.tabs.results }).click()
  await expect(a.getByTestId('results-add-only')).toHaveText(en.results.demoAddOnly)
  const row = a.getByRole('tabpanel').locator('.ag-row', { hasText: 'Visitor A order' })
  await expect(row.locator('[col-id="run_by"]')).toHaveText(en.settings.by.demo)
  await row.click()
  await expect(a.getByTestId('result-name')).toHaveText('Visitor A order')
  await expect(a.getByTestId('result-meta')).toContainText('Run on the public demo on ')

  // Settings read only on the demo, with its own line and no save.
  await a.getByRole('tab', { name: en.tabs.settings }).click()
  await expect(a.getByTestId('settings-read-only')).toHaveText(en.settings.demoReadOnly)
  await expect(a.getByRole('button', { name: en.settings.save })).toHaveCount(0)

  // B, another browser, has its own cookie: its saved results lack A's run, and it opens on the sample too.
  const b = await visitor(browser)
  await b.goto('/')
  await expect(b.getByTestId('demo-line')).toHaveText(en.demo.line)
  await expect(b.getByTestId('demo-sent')).toHaveText(en.demo.sent)
  await b.getByRole('tab', { name: en.tabs.results }).click()
  await expect(b.getByTestId('results-add-only')).toHaveText(en.results.demoAddOnly)
  await expect(b.getByRole('tabpanel').locator('.ag-row', { hasText: 'Visitor A order' })).toHaveCount(0)
  await expect(b.getByRole('tabpanel').locator('.ag-row')).toHaveCount(0)
  const listed = await (await b.request.get('/api/results')).json()
  expect(listed).toEqual([])

  // A still sees its own.
  await a.reload()
  await a.getByRole('tab', { name: en.tabs.results }).click()
  await expect(a.getByRole('tabpanel').locator('.ag-row', { hasText: 'Visitor A order' })).toHaveCount(1)
})
