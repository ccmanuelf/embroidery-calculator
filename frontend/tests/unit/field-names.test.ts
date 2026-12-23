import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import type { Settings } from '@/api'
import { ApiError } from '@/api'
import { errorText, fieldName, store } from '@/store'

// Every input that can take a default is named in words on the "Filled with defaults" chips, never by its raw key
// (the Mac check found "topping" there, Dec 21). The list is read from the backend, so a new default needs its name.
// The tests run from the frontend folder (npm test), beside the backend's.
const calc = readFileSync(resolve(process.cwd(), '../backend/app/calc.py'), 'utf8')
const defaulted = [...(/DEFAULTED_INPUTS = \(([^)]*)\)/.exec(calc)?.[1] ?? '').matchAll(/"(\w+)"/g)].map(m => m[1]!)

afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('the inputs that take a default', () => {
  it('are read from the backend', () => {
    expect(defaulted).toContain('topping')
    expect(defaulted.length).toBeGreaterThan(5)
  })

  it.each(['en', 'es'] as const)('each have a name in words in %s', (lang) => {
    i18n.global.locale.value = lang
    // Neither the backend's key nor an unresolved message key such as job.topping
    expect(defaulted.filter(name => fieldName(name) === name || /^[a-z]+\.\w+/.test(fieldName(name)))).toEqual([])
  })

  it('name the product and its description as the form does, for an error that names them', () => {
    expect([fieldName('product'), fieldName('description')]).toEqual(['Product or style', 'Description'])
    i18n.global.locale.value = 'es'
    expect([fieldName('product'), fieldName('description')]).toEqual(['Producto o estilo', 'Descripción'])
  })

  it('name the topping as the form does', () => {
    expect(fieldName('topping')).toBe('Topping')
    i18n.global.locale.value = 'es'
    expect(fieldName('topping')).toBe('Cubridor')
  })
})

// The lists show no id column (sweep, Dec 23), so a fault in a row's code names the row by its name, a shipped name
// in the page's language, never by a column the page does not show.
describe('a fault in a row\'s code', () => {
  afterEach(() => {
    store.settings = null
  })

  function useLists() {
    const lists = (names: Record<string, string>) => ({ settings: {}, units: {}, words: {}, warnings: {}, sources: {}, notes: {}, choices: {}, lists: names })
    store.settings = { settings: {}, labels: { en: lists({}), es: lists({ 'Hoop 1': 'Bastidor 1' }) } } as unknown as Settings
  }

  it.each([
    ['en', 'duplicate_id', 'Hoop 1', {}, 'Hoops 3 (Hoop 1) has the same code as another row.'],
    ['es', 'duplicate_id', 'Hoop 1', {}, 'Bastidores 3 (Bastidor 1) tiene el mismo código que otra fila.'],
    ['es', 'missing_id', 'Mi bastidor', {}, 'Bastidores 3 (Mi bastidor) no tiene código. Quite la fila y agréguela de nuevo.'],
    ['en', 'id_too_long', 'Hoop 1', { maximum: 80 }, 'Hoops 3 (Hoop 1) has a code longer than 80 characters.'],
  ] as const)('names the row by its name in %s (%s)', (lang, code, row, extra, text) => {
    useLists()
    i18n.global.locale.value = lang
    expect(errorText(new ApiError(422, { error: code, field: 'hoops.3', params: { row, ...extra } }))).toBe(text)
    expect(errorText(new ApiError(422, { error: code, field: 'hoops.3', params: { row, ...extra } }))).not.toMatch(/\bid\b|Id/)
  })
})
