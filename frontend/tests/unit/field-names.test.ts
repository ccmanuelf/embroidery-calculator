import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { fieldName } from '@/store'

// Every input that can take a default is named in words on the "Filled with defaults" chips, never by its raw key
// (the Mac check found "topping" there, Dec 21). The list is read from the backend, so a new default needs its name.
const calc = readFileSync(fileURLToPath(new URL('../../../backend/app/calc.py', import.meta.url)), 'utf8')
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
    expect(defaulted.filter(name => fieldName(name) === name)).toEqual([])
  })

  it('name the topping as the form does', () => {
    expect(fieldName('topping')).toBe('Topping')
    i18n.global.locale.value = 'es'
    expect(fieldName('topping')).toBe('Cubridor')
  })
})
