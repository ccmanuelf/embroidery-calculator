import type { Settings } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { choiceLabel, settingLabel, store } from '@/store'

// A setting picked for one run is labelled with its unit in brackets, and with no brackets when it has no unit (the
// Mac check found "... ()" after Add, Dec 22).
const labels = (settings: Record<string, string>, units: Record<string, string>, choices: Record<string, string> = {}) =>
  ({ settings, units, words: {}, warnings: {}, sources: {}, notes: {}, choices })

function useSettings() {
  store.settings = {
    settings: {
      bobbin_bom_unit: { unit: '' },
      heads_per_operator: { unit: 'heads' },
      shift_hours: { unit: 'h' },
    },
    labels: {
      en: labels({ bobbin_bom_unit: 'Bobbin thread unit in the bill of materials', heads_per_operator: 'Heads per operator', shift_hours: 'Shift length' }, {}, { lb: 'pounds', each: 'each' }),
      es: labels({ bobbin_bom_unit: 'Unidad del hilo de bobina en la lista de materiales', heads_per_operator: 'Cabezas por operador', shift_hours: 'Duración del turno' }, { heads: 'cabezas' }, { lb: 'libras', each: 'piezas' }),
    },
  } as unknown as Settings
}

afterEach(() => {
  store.settings = null
  i18n.global.locale.value = 'en'
})

describe('a setting\'s label', () => {
  it('has no brackets when the setting has no unit', () => {
    useSettings()
    expect(settingLabel('bobbin_bom_unit')).toBe('Bobbin thread unit in the bill of materials')
    i18n.global.locale.value = 'es'
    expect(settingLabel('bobbin_bom_unit')).toBe('Unidad del hilo de bobina en la lista de materiales')
  })

  it('names its unit in brackets, in the reader\'s language where the unit has a word', () => {
    useSettings()
    expect(settingLabel('heads_per_operator')).toBe('Heads per operator (heads)')
    expect(settingLabel('shift_hours')).toBe('Shift length (h)')
    i18n.global.locale.value = 'es'
    expect(settingLabel('heads_per_operator')).toBe('Cabezas por operador (cabezas)')
  })
})

describe('a choice setting\'s value', () => {
  it('reads as Settings and lists names it, in the reader\'s language', () => {
    useSettings()
    expect(['lb', 'each'].map(choiceLabel)).toEqual(['pounds', 'each'])
    i18n.global.locale.value = 'es'
    expect(['lb', 'each'].map(choiceLabel)).toEqual(['libras', 'piezas'])
  })
})
