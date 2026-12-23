import type { Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

// The quick answer (SPEC S12, AC22), through the real wiring: the screen, the backend and back. It opens first, for
// every role; its figures are the Calculate tab's own for the same order; it reads whole on a phone; a Reader meets
// the Calculate tab's note.

const words = (lang: 'en' | 'es') => JSON.parse(readFileSync(fileURLToPath(new URL(`../../src/locales/${lang}.json`, import.meta.url)), 'utf8'))
const en = words('en')

function inDays(days: number) {
  const d = new Date()
  d.setDate(d.getDate() + days)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

async function open(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await expect(page.getByTestId('simple-form')).toBeVisible()
}

const plural = (message: string, n: number) => message.split(' | ')[n === 1 ? 0 : 1]!

test('the app opens on the quick answer, with the sample answered and its note', async ({ page }) => {
  await open(page)
  await expect(page.getByRole('tab', { name: 'Quick answer' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('simple-question')).toHaveText('Will we make the date?')
  await expect(page.getByTestId('simple-stitches')).toHaveValue('7340')
  await expect(page.getByTestId('due-7')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('answer-value')).toHaveText('8')
  await expect(page.getByTestId('answer-second')).toHaveText('and 2 people')
  await expect(page.getByTestId('simple-verdict')).toContainText('Yes: Machine 4, with 21 heads, makes it with 29.33 h to spare, if it starts this order today')
  await expect(page.getByTestId('sample-note')).toContainText('The order quantity, the due date and the product are made up.')
  // How it's figured starts closed, and opens on the settings used and each step with its numbers
  const toggle = page.getByTestId('simple-how-toggle')
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('simple-how')).toBeHidden()
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('simple-uses')).toContainText('Machine 4: 21 heads, 800 stitches a minute')
  await expect(page.getByTestId('simple-uses')).toContainText('Heads per operator')
  await expect(page.getByTestId('simple-how').getByTestId('math-step')).toHaveCount(3)
  await expect(page.getByTestId('simple-how').getByTestId('formula').first()).toContainText('(')
  // A new order of one's own, then the sample back
  await page.getByTestId('simple-start-own').click()
  await expect(page.getByTestId('simple-stitches')).toHaveValue('')
  await expect(page.getByTestId('answer-empty')).toHaveText(en.simple.empty)
  await page.getByTestId('simple-sample-back').click()
  await expect(page.getByTestId('answer-value')).toHaveText('8')
})

// The headline figures read the same on both tabs: the quick answer sends the Calculate tab's own run.
const ORDERS = [
  { name: 'the sample, in 1 week', days: 7, own: null },
  { name: 'the sample, tomorrow', days: 1, own: null },
  { name: 'a small logo on the first machine, in 2 weeks', days: 14, own: { stitches: '2000', colors: '3', quantity: '1000' } },
  { name: 'a larger order, in 3 days', days: 3, own: { stitches: '10000', colors: '5', quantity: '1500' } },
] as const

for (const order of ORDERS) {
  test(`the quick answer and the Calculate tab show the same figures: ${order.name}`, async ({ page }) => {
    await open(page)
    if (order.own) {
      await page.getByTestId('simple-start-own').click()
      await page.getByTestId('simple-stitches').fill(order.own.stitches)
      await page.getByTestId('simple-colors').fill(order.own.colors)
      await page.getByTestId('simple-quantity').fill(order.own.quantity)
    }
    await page.getByTestId(`due-${order.days}`).click()
    const iso = inDays(order.days)
    await expect(page.getByTestId('simple-due-date')).toContainText(iso)
    const heads = Number(await page.getByTestId('answer-value').textContent())
    const second = (await page.getByTestId('answer-second').textContent())!
    const people = Number(/\d+/.exec(second)![0])
    const headShift = (await page.getByTestId('simple-head-shift').locator('b').textContent())!
    const jobShift = (await page.getByTestId('simple-job-shift').locator('b').textContent())!
    const available = (await page.getByTestId('simple-available').locator('b').textContent())!
    await page.getByTestId('simple-how-toggle').click()
    await page.getByTestId('open-planner').click()

    await expect(page.getByRole('tab', { name: 'Calculate' })).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByTestId('job-form')).toBeVisible()
    await expect(page.locator('#job-due_date')).toHaveValue(iso)
    await expect(page.getByTestId('answer-due-finish')).toHaveText(
      `To finish by ${iso}: ${heads} ${plural(en.answer.headWord, heads)} of this kind and ${people} ${plural(en.answer.personWord, people)}`,
    )
    await expect(page.getByTestId('rate-head').locator('td').nth(1)).toHaveText(headShift)
    await expect(page.getByTestId('rate-job').locator('td').nth(1)).toHaveText(jobShift)
    await expect(page.getByTestId('answer-due')).toContainText(`${available.replace(' h', '')} machine hours`)
  })
}

test('the guide\'s quick answer example reads the same on the screen', async ({ page }) => {
  const guide = readFileSync(fileURLToPath(new URL('../../src/guide/en.md', import.meta.url)), 'utf8')
  const lines = /```simple-example\n([\s\S]*?)```/.exec(guide)![1]!.trim().split('\n')
  const value = (line: string) => line.slice(line.lastIndexOf(': ') + 2)
  const inputs = Object.fromEntries(lines.filter(l => !l.startsWith('=> ')).map(l => [l.slice(0, l.lastIndexOf(': ')), value(l)]))
  const expects = Object.fromEntries(lines.filter(l => l.startsWith('=> ')).map(l => [l.slice(3, l.lastIndexOf(': ')), value(l)]))
  await open(page)
  // The example is the sample, on the sample's machine, with a due-date button pressed
  await expect(page.getByTestId('simple-stitches')).toHaveValue(inputs[en.job.stitches])
  await expect(page.getByTestId('simple-colors')).toHaveValue(inputs[en.job.colors])
  await expect(page.getByTestId('simple-quantity')).toHaveValue(inputs[en.job.quantity])
  await page.getByRole('button', { name: inputs[en.simple.dueStep] }).click()
  await expect(page.getByTestId('simple-verdict')).toContainText(inputs[en.simple.sampleMachine])
  const card = page.getByTestId('answer-card')
  const big = `${await card.getByTestId('answer-value').textContent()} ${await card.locator('.unit').textContent()} ${await card.getByTestId('answer-second').textContent()}`
  expect(big).toBe(expects[en.simple.label])
  await expect(page.getByTestId('simple-head-shift').locator('b')).toHaveText(expects[en.simple.tileHead])
  await expect(page.getByTestId('simple-job-shift').locator('b')).toHaveText(expects[en.simple.tileJob])
  await expect(page.getByTestId('simple-takes').locator('b')).toHaveText(expects[en.simple.takes])
  await expect(page.getByTestId('simple-available').locator('b')).toHaveText(expects[en.simple.available])
})

test('in Spanish, the question, the buttons and the answer read in Spanish', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await open(page)
  await expect(page.getByRole('tab', { name: 'Respuesta rápida' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('simple-question')).toHaveText('¿Llegamos a la fecha?')
  await expect(page.getByLabel('Puntadas por logo')).toHaveValue('7340')
  await expect(page.getByTestId('due-7')).toContainText('En 1 semana')
  await expect(page.getByTestId('answer-second')).toHaveText('y 2 personas')
  await expect(page.getByTestId('simple-verdict')).toContainText('Sí: Máquina 4, con 21 cabezas, la tiene lista con 29.33 h de sobra')
  await page.getByTestId('due-1').click()
  await expect(page.getByTestId('simple-verdict')).toContainText('Para llegar a la fecha, programe 54 cabezas de este tipo y 14 personas')
  await expect(page.getByTestId('sample-note')).toContainText('Basada en un estudio publicado')
  await expect(page.getByTestId('simple-how-toggle')).toHaveText('Ver cómo se calcula')
})

test('a Reader meets the same note the Calculate tab shows, not a form', async ({ page }) => {
  await page.route('**/api/me', route => route.fulfill({ json: { mode: 'team', signed_in: true, username: 'reader', role: 'reader' } }))
  await page.goto('/')
  await expect(page.getByTestId('simple-question')).toBeVisible()
  await expect(page.getByTestId('reader-note')).toHaveText(en.job.readerNote)
  await expect(page.getByTestId('simple-form')).toHaveCount(0)
  await page.getByRole('tab', { name: 'Calculate' }).click()
  await expect(page.getByTestId('reader-note')).toHaveText(en.job.readerNote)
})

for (const lang of ['en', 'es'] as const) {
  test.describe(`at 360 px in ${lang}`, () => {
    test.use({ viewport: { width: 360, height: 800 } })

    test('nothing is cut off or wider than the screen, every tap target is 44 px, no text under 14 px', async ({ page }) => {
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await open(page)
      await expect(page.getByTestId('answer-value')).toHaveText('8')
      await page.getByTestId('simple-how-toggle').click()
      await expect(page.getByTestId('simple-how')).toBeVisible()
      // The short answer too, with its longer line
      await page.getByTestId('due-1').click()
      await expect(page.getByTestId('answer-value')).toHaveText('54')

      // The whole page, the app bar and the tabs included, stays inside the screen; on the quick answer itself every
      // tap target is 44 px and no text is under 14 px.
      const report = await page.getByTestId('simple').evaluate((root) => {
        const small: string[] = []
        const tight: string[] = []
        const wide: string[] = []
        const visible = (el: Element) => {
          const box = el.getBoundingClientRect()
          const style = getComputedStyle(el)
          return box.width > 1 && box.height > 1 && style.visibility !== 'hidden' && style.display !== 'none'
        }
        const name = (el: Element) => `${el.tagName}.${[...el.classList].join('.')}: ${(el.textContent || el.id).trim().slice(0, 40)}`
        for (const el of document.body.querySelectorAll('*')) {
          if (visible(el) && el.getBoundingClientRect().right > window.innerWidth + 0.5 && getComputedStyle(el).position !== 'fixed')
            wide.push(name(el))
        }
        for (const el of root.querySelectorAll('*')) {
          if (!visible(el))
            continue
          const own = [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent!.trim())
          if (own && Number.parseFloat(getComputedStyle(el).fontSize) < 14)
            small.push(name(el))
          const box = el.getBoundingClientRect()
          if (el.matches('button, input, select, summary, a') && (box.height < 44 || box.width < 44))
            tight.push(`${Math.round(box.width)}x${Math.round(box.height)} ${name(el)}`)
        }
        return { overflow: Math.max(0, document.documentElement.scrollWidth - window.innerWidth), small, tight, wide }
      })
      expect(report).toEqual({ overflow: 0, small: [], tight: [], wide: [] })
    })
  })
}

test('opening the full planner over an order of one\'s own offers Undo', async ({ page }) => {
  await open(page)
  await page.getByRole('tab', { name: 'Calculate' }).click()
  await page.getByTestId('start-own').click()
  const form = page.getByTestId('job-form')
  await form.getByLabel('Stitch count per logo').fill('5000')
  await form.getByLabel('Colors').fill('2')
  await form.getByLabel('Order quantity (pieces)').fill('300')
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await page.getByTestId('simple-how-toggle').click()
  await page.getByTestId('open-planner').click()
  await expect(page.getByLabel('Stitch count per logo')).toHaveValue('7340')
  await page.getByRole('button', { name: en.simple.undoFill }).click()
  await expect(page.getByLabel('Stitch count per logo')).toHaveValue('5000')
  await expect(page.getByLabel('Order quantity (pieces)')).toHaveValue('300')
})
