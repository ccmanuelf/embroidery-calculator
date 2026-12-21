import type { ResultView } from '@/api'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import ResultDetails from '@/components/embroidery/ResultDetails.vue'
import { i18n } from '@/i18n'
import { designSize } from '@/lib/embroidery'
import { store } from '@/store'

// Reading the logo's DST file: the page sends the file as it is to its own backend, and a result says which logo
// inputs still hold the file's numbers, with the file's name and size in the units the page shows.

const FILE = { name: 'Logo 7.dst', format: 'DST' as const, stitches: 10000, colors: 3, trims: 3, width_mm: 200, height_mm: 198, stitches_per_color: [4000, 3000, 3000] }

afterEach(() => {
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
  store.units = 'us'
  i18n.global.locale.value = 'en'
})

describe('reading a design file', () => {
  it('sends the file itself, not JSON, to the backend\'s own address with its name', async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify(FILE), { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    const file = new File([new Uint8Array([76, 65, 58])], 'Logo 7.dst')
    expect(await api.readDesignFile(file)).toEqual(FILE)
    const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(path).toBe('/api/design-file?name=Logo+7.dst')
    expect(init.method).toBe('POST')
    expect(init.body).toBe(file)
    expect(init.headers).toEqual({ 'Content-Type': 'application/octet-stream' })
  })

  it('passes on the backend\'s reason when the file is refused', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: { error: 'not_dst', field: 'design_file' } }), { status: 422 })))
    await expect(api.readDesignFile(new File(['x'], 'a.png'))).rejects.toMatchObject({ status: 422, detail: { error: 'not_dst' } })
  })
})

function view(fromFile: string[], file: typeof FILE | null = FILE): ResultView {
  return {
    output: { inputs_used: { stitches: 10000, colors: 4, trims: 3, design_file: file }, from_file: fromFile, typed_over_file: fromFile.includes('colors') ? [] : ['colors'], defaults_used: [] },
    math: [],
  } as unknown as ResultView
}

async function render(v: ResultView) {
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(ResultDetails, { view: v, mathId: 'm' }) }).use(i18n).mount(host)
  await nextTick()
  return host.querySelector('[data-testid="from-file"]')
}

describe('the design size', () => {
  // The exports write it with backend/app/exports.py's design_file_line, rounding half away from zero; these are the
  // values backend/tests/test_designfile.py reads back from the CSV, plus a half-way inch (3.175 mm = 0.125 in).
  it('is written once, in inches or millimetres, rounded as the exports round it', () => {
    expect(designSize({ width_mm: 200, height_mm: 198 }, 'us', 'en')).toBe('7.87 x 7.80 in')
    expect(designSize({ width_mm: 200, height_mm: 198 }, 'metric', 'es')).toBe('200.0 x 198.0 mm')
    expect(designSize({ width_mm: 3.175, height_mm: 2 }, 'us', 'en')).toBe('0.13 x 0.08 in')
  })
})

describe('a result read from a design file', () => {
  it('names the file, its size and the inputs still from it', async () => {
    const panel = await render(view(['stitches', 'trims']))
    expect(panel?.querySelector('h3')?.textContent?.trim()).toBe('Read from the design file')
    expect(panel?.textContent).toContain('Logo 7.dst · 7.87 x 7.80 in')
    const chips = [...panel!.querySelectorAll('[data-testid="from-file-chips"] li')].map(li => li.textContent!.replace(/\s+/g, ' ').trim())
    expect([...panel!.querySelectorAll('[data-testid="typed-over-file"] li')].map(li => li.textContent!.replace(/\s+/g, ' ').trim())).toEqual(['Colors4 (file 3)'])
    expect(chips).toEqual(['Stitch count per logo10,000', 'Trims3'])
    expect(panel?.querySelector('[data-testid="from-file-blocks"]')?.textContent?.trim()).toBe('Stitches in each color block: 4,000 · 3,000 · 3,000')
  })

  it('says so when every logo input was typed over the file, and follows the metric switch and the language', async () => {
    store.units = 'metric'
    i18n.global.locale.value = 'es'
    const panel = await render(view([]))
    expect(panel?.textContent).toContain('Logo 7.dst · 200.0 x 198.0 mm')
    expect(panel?.textContent).toContain('Ningún dato del logo tiene ahora los números del archivo.')
    // no chip reads from the file; the one typed over it says so, with the file's own number
    expect([...panel!.querySelectorAll('li')].map(li => li.textContent!.replace(/\s+/g, ' ').trim())).toEqual(['Colores4 (archivo 3)'])
  })

  it('shows nothing about a file when none was read', async () => {
    expect(await render(view([], null))).toBeNull()
  })
})
