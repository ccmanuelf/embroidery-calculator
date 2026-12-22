import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { fieldName } from '@/store'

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
