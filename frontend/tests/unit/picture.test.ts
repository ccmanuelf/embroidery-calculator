import type { Picture, PictureEstimate, ResultView } from '@/api'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import ResultDetails from '@/components/embroidery/ResultDetails.vue'
import { i18n } from '@/i18n'
import { estimateMoves, otherSideMm, sharePercent, shownArea, shownLength, typedSizeMm } from '@/lib/embroidery'
import { store } from '@/store'

// Estimating a logo's stitches from a picture: the page sends the picture as it is to its own backend, turns the side
// the person types into millimetres, and a result says which logo inputs still hold the estimate's numbers.

// The three made-up shapes of backend/tests/test_picture.py: a picture of 200 x 100 pixels whose artwork, trimmed of its
// margin, is 140 x 90, estimated at 70 mm wide.
const PICTURE: Picture = {
  name: 'Logo 7.png',
  format: 'PNG',
  width_px: 140,
  height_px: 90,
  source_width_px: 200,
  source_height_px: 100,
  artwork_width_px: 140,
  artwork_height_px: 90,
  background: 'transparent',
  regions: [
    { color: '#c80000', pixels: 6000, edges: 320, type: 'auto' },
    { color: '#009600', pixels: 800, edges: 180, type: 'auto' },
    { color: '#0000c8', pixels: 180, edges: 184, type: 'auto' },
  ],
  size_side: 'width',
  size_mm: 70,
}
const ESTIMATE: PictureEstimate = {
  scale_mm_per_px: 0.5,
  width_mm: 70,
  height_mm: 45,
  bands: { line_satin: [0.5, 1.5], satin_fill: [5, 15] },
  regions: [],
  low: 1969,
  high: 5292,
  middle: 3631,
  colors: 3,
}

afterEach(() => {
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
  store.units = 'us'
  i18n.global.locale.value = 'en'
})

describe('reading a picture', () => {
  it('sends the picture itself, not JSON, to the backend\'s own address with its name', async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify(PICTURE), { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    const file = new File([new Uint8Array([137, 80, 78, 71])], 'Logo 7.png')
    expect(await api.readPicture(file)).toEqual(PICTURE)
    const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(path).toBe('/api/picture?name=Logo+7.png')
    expect(init.body).toBe(file)
    expect(init.headers).toEqual({ 'Content-Type': 'application/octet-stream' })
  })

  it('asks for the estimate with the picture and the one-run changes, as JSON', async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify(ESTIMATE), { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    expect(await api.estimatePicture({ picture: PICTURE, one_run: { picture_fill_high: 200 } })).toEqual(ESTIMATE)
    const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(path).toBe('/api/picture/estimate')
    expect(JSON.parse(init.body as string)).toEqual({ picture: PICTURE, one_run: { picture_fill_high: 200 } })
  })
})

describe('the size the person types', () => {
  it('is inches, or millimetres with the metric switch, and nothing above 0 waits for a size', () => {
    expect(typedSizeMm('4', 'us')).toBe(101.6)
    expect(typedSizeMm('100', 'metric')).toBe(100)
    for (const bad of ['', '  ', '0', '-2', 'wide'])
      expect(typedSizeMm(bad, 'us')).toBeNull()
  })

  it('gives the other side from the logo\'s proportions, its margin trimmed', () => {
    expect(otherSideMm(PICTURE)).toBe(45)
    expect(otherSideMm({ ...PICTURE, size_side: 'height', size_mm: 45 })).toBe(70)
    expect(otherSideMm({ ...PICTURE, size_mm: null })).toBeNull()
  })

  it('shows a region\'s area and stroke width in the page\'s units', () => {
    expect(shownArea(1500, 'metric', 'en')).toBe('15.00 cm²')
    expect(shownArea(645.16, 'us', 'en')).toBe('1.00 in²')
    expect(shownLength(4.44, 'metric', 'en')).toBe('4.4 mm')
    expect(shownLength(25.4, 'us', 'en', 3)).toBe('1.000 in')
  })

  it('writes a blend\'s share as the exports write it', () => {
    expect(sharePercent(0.48, 'en')).toBe('48')
    expect(sharePercent(0.145, 'en')).toBe('14.5')
    expect(sharePercent(0.0525, 'es')).toBe('5.25')
    // One rounding rule: 0.145% is 0.14499... in binary; read to 15 digits it rounds half up, as the exports write it
    expect(sharePercent(0.00145, 'en')).toBe('0.15')
    expect(sharePercent(0.0017499999999999998, 'es')).toBe('0.18')
  })
})

function view(fromPicture: string[], typedOver: string[]): ResultView {
  return {
    output: {
      inputs_used: { stitches: typedOver.includes('stitches') ? 4000 : 3631, colors: 3, trims: 0, picture: PICTURE },
      picture: ESTIMATE,
      from_picture: fromPicture,
      typed_over_picture: typedOver,
      defaults_used: [],
    },
    math: [],
  } as unknown as ResultView
}

async function render(v: ResultView) {
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(ResultDetails, { view: v, mathId: 'm' }) }).use(i18n).mount(host)
  await nextTick()
  return host.querySelector('[data-testid="from-picture"]')
}

describe('which logo fields a new estimate moves', () => {
  it('fills both fields with the first estimate after a picture is read, and none after reopening saved inputs', () => {
    expect(estimateMoves('5000', null, true)).toBe(true)
    expect(estimateMoves('5000', null, false)).toBe(false)
  })

  it('moves a field that is empty or still holds the last estimate, and keeps a number the person typed', () => {
    expect(estimateMoves('3444', 3444, false)).toBe(true)
    expect(estimateMoves(' ', 3444, false)).toBe(true)
    expect(estimateMoves('4000', 3444, false)).toBe(false)
    expect(estimateMoves('3444.0', 3444, false)).toBe(true)
  })
})

describe('a result estimated from a picture', () => {
  it('names the picture, its size and range, and the inputs still holding the estimate', async () => {
    const panel = await render(view(['stitches', 'colors'], []))
    expect(panel?.textContent).toContain('Logo 7.png · 2.76 x 1.77 in')
    expect(panel?.querySelector('[data-testid="from-picture-range"]')?.textContent)
      .toBe('Estimated 1,969 to 5,292 stitches, middle 3,631. 3 colors.')
    expect(panel?.querySelector('[data-testid="from-picture-chips"]')?.textContent).toContain('3,631')
    expect(panel?.querySelector('[data-testid="typed-over-picture"]')).toBeNull()
  })

  it('shows a number typed over the estimate beside the estimate\'s own, in Spanish too', async () => {
    i18n.global.locale.value = 'es'
    store.units = 'metric'
    const panel = await render(view(['colors'], ['stitches']))
    expect(panel?.textContent).toContain('70.0 x 45.0 mm')
    expect(panel?.querySelector('[data-testid="typed-over-picture"]')?.textContent).toContain('4,000 (estimado 3,631)')
  })

  it('shows nothing for a result whose logo did not come from a picture', async () => {
    const v = view([], [])
    ;(v.output as any).inputs_used.picture = null
    ;(v.output as any).picture = null
    expect(await render(v)).toBeNull()
  })
})
