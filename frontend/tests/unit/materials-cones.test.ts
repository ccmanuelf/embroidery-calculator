import type { ResultView } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { createI18n } from 'vue-i18n'
import MaterialsPanel from '@/components/embroidery/MaterialsPanel.vue'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// Audit Jan 1 (owner, "One cone per color"): with no per-color rows, the cones to buy are at least one per color, and
// the tile says so; with per-color rows it shows the rows' own whole cones; a result saved before Jan 1 recorded no
// cones to buy and shows its cones by length, as it did.
function view(needle: Record<string, unknown>): ResultView {
  return {
    output: {
      needle: { cones_exact: 0.07, per_order_lb: 0.01, per_order_m: 360, ...needle },
      bobbin: { per_order_each_up: 1, per_order_each_exact: 0.1, per_order_lb: 0.01 },
      backing: null,
      topping: null,
    },
    shows_costs: false,
  } as unknown as ResultView
}

async function tile(locale: 'en' | 'es', v: ResultView) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(MaterialsPanel, { view: v }) })
  app.use(createI18n({ legacy: false, locale, messages: { en, es } }))
  app.mount(host)
  await nextTick()
  const cones = host.querySelector('[data-testid="tile-cones"]')!
  return { label: cones.querySelector('.k')!.textContent!.trim(), value: cones.querySelector('.v')!.textContent!.trim() }
}

afterEach(() => {
  document.body.innerHTML = ''
})

describe('the cones to buy tile', () => {
  it('shows at least one cone per color when the colors have no rows of their own', async () => {
    const v = view({ cones_up: 1, cones_to_buy: 5, counted_per_color: false })
    expect(await tile('en', v)).toEqual({ label: 'Cones to buy, at least one per color', value: '5' })
    expect(await tile('es', v)).toEqual({ label: 'Conos a comprar, al menos uno por color', value: '5' })
  })

  it('shows the rows\' own whole cones when colors have rows', async () => {
    expect(await tile('en', view({ cones_up: 7, cones_to_buy: 7, counted_per_color: true })))
      .toEqual({ label: 'Cones to buy', value: '7' })
  })

  it('shows a result saved before Jan 1 as it was', async () => {
    expect(await tile('en', view({ cones_up: 1, counted_per_color: false }))).toEqual({ label: 'Cones to buy', value: '1' })
  })
})
