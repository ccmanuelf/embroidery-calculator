import type { Lists } from '@/api'
import { describe, expect, it } from 'vitest'
import { createI18n } from 'vue-i18n'
import { localStamp, sampleSourceLine, versionBy, versionNote } from '@/lib/words'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The words the Settings, job and result screens read from stored codes and times, through the same functions and
// the same locale files the screens use.
function translate(locale: 'en' | 'es') {
  const i18n = createI18n({ legacy: false, locale, messages: { en, es } })
  return (key: string, params?: Record<string, unknown>) => i18n.global.t(key, params ?? {})
}

const lists: Lists = {
  thread_items: [{ id: 'thread-1', name: 'Thread item 1' }],
  hoops: [{ id: 'hoop-1', name: 'Hoop 1' }],
  machines: [{ id: 'machine-1', name: 'Machine 1', heads: 1 }, { id: 'machine-4', name: 'Machine 4', heads: 21 }],
  bobbins: [{ id: 'L', name: 'Type L' }],
}
const spanishNames: Record<string, string> = { 'Machine 1': 'Máquina 1', 'Machine 4': 'Máquina 4' }

describe('Settings: who saved a version and why', () => {
  it('reads the app\'s own versions in Spanish, solo mode as this computer, and a person as written', () => {
    const t = translate('es')
    expect(versionBy({ saved_by: '', saved_by_code: 'seed' }, t)).toBe('el archivo inicial')
    expect(versionBy({ saved_by: '', saved_by_code: 'upgrade' }, t)).toBe('una actualización de la aplicación')
    expect(versionBy({ saved_by: 'solo', saved_by_code: null }, t)).toBe('esta computadora')
    expect(versionBy({ saved_by: 'upgrade', saved_by_code: null }, t)).toBe('upgrade')
    expect(versionNote({ note: '', note_code: 'seed' }, t)).toBe('valores del archivo inicial')
    expect(versionNote({ note: '', note_code: 'upgrade_shift_hours' }, t))
      .toBe('se agrega la duración del turno: ritmo por turno y turnos para la orden')
    expect(versionNote({ note: 'code:seed', note_code: null }, t)).toBe('code:seed')
    expect(versionBy({ saved_by: '', saved_by_code: 'seed' }, translate('en'))).toBe('the seed file')
  })
})

describe('the sample\'s note', () => {
  it('says where the sample comes from, and names the machine it runs on when the list has no 21-head machine', () => {
    const word = (name: unknown) => spanishNames[String(name)] ?? String(name)
    expect(sampleSourceLine(lists, translate('en'), String)).toBe(en.job.sampleSource)
    const noBig = { ...lists, machines: [lists.machines[0]] }
    expect(sampleSourceLine(noBig, translate('en'), String)).toContain('so the sample runs on Machine 1, the first machine on it')
    expect(sampleSourceLine(noBig, translate('es'), word)).toContain('así que la muestra corre en Máquina 1, la primera de la lista')
    expect(noBig.machines).toHaveLength(1)
  })
})

describe('times on the page', () => {
  it('show a time the API returns with its offset in the reader\'s own zone', () => {
    // 16:05 UTC is 10:05 in Matamoros (UTC-06:00); a stamp without an offset would read as 16:05 local time.
    expect(localStamp('2026-12-22T16:05:00+00:00', 'en', 'America/Matamoros')).toBe('12/22/2026, 10:05:00 AM')
    expect(localStamp('2026-12-22T16:05:00+00:00', 'es', 'America/Matamoros')).toBe('22/12/2026, 10:05:00')
    expect(localStamp('2026-12-22T16:05:00+00:00', 'en', 'Asia/Tokyo')).toBe('12/23/2026, 1:05:00 AM')
  })
})
