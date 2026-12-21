import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick, ref } from 'vue'
import { createI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import en from '@/locales/en.json'

// jsdom has no IntersectionObserver, so a stand-in records what the card asks it to watch. The component, its
// watchers and Vue's reactivity are real; the slim bar itself is checked in the browser tests.
const watched = vi.hoisted(() => [] as Element[])

class FakeObserver {
  constructor(public callback: IntersectionObserverCallback) {}
  observe(el: Element) { watched.push(el) }
  unobserve() {}
  disconnect() {}
}

afterEach(() => {
  watched.length = 0
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
})

describe('the answer card', () => {
  it('watches the big number once it appears, when the answer arrives after the card mounts', async () => {
    vi.stubGlobal('IntersectionObserver', FakeObserver)
    const value = ref<string | null>(null)
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({
      render: () => h(AnswerCard, { label: 'Pieces per week', value: value.value, unit: 'pieces', empty: 'Enter the stitch count' }),
    })
    app.use(createI18n({ legacy: false, locale: 'en', messages: { en } }))
    app.mount(host)
    await nextTick()
    expect(watched).toHaveLength(0)

    value.value = '1,240'
    await nextTick()
    await nextTick()
    expect(watched).toHaveLength(1)
    expect(watched[0]!.textContent).toContain('1,240')
    app.unmount()
  })

  it('tells a screen reader the answer it opens on, and follows a language switch without a new number', async () => {
    vi.stubGlobal('IntersectionObserver', FakeObserver)
    const unit = ref('pieces an hour')
    const host = document.createElement('div')
    document.body.append(host)
    // Opening on an answer already worked out, as the Calculate tab does on return from another tab
    const app = createApp({
      render: () => h(AnswerCard, { label: 'Pieces per hour', value: '6.0', unit: unit.value, empty: 'Enter the stitch count' }),
    })
    app.use(createI18n({ legacy: false, locale: 'en', messages: { en } }))
    app.mount(host)
    await nextTick()
    const said = () => host.querySelector('[aria-live="polite"]')!.textContent
    expect(said()).toBe('6.0 pieces an hour')
    unit.value = 'piezas por hora'
    await nextTick()
    await nextTick()
    expect(said()).toBe('6.0 piezas por hora')
    app.unmount()
  })
})
