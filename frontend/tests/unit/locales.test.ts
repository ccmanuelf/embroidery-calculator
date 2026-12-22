import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

function flatten(messages: object, prefix = ''): Record<string, string> {
  return Object.entries(messages).reduce<Record<string, string>>((all, [key, value]) => {
    const path = prefix ? `${prefix}.${key}` : key
    return typeof value === 'string' ? { ...all, [path]: value } : { ...all, ...flatten(value, path) }
  }, {})
}

describe('the language files', () => {
  it('hold the same keys, so no text falls back to English', () => {
    expect(Object.keys(flatten(es)).sort()).toEqual(Object.keys(flatten(en)).sort())
  })

  it('leave no text empty', () => {
    for (const messages of [en, es])
      expect(Object.values(flatten(messages)).filter(text => !text.trim())).toEqual([])
  })

  // The Spanish text speaks to the reader as usted throughout, and calls the sample order one name (Mac check, Dec 21).
  it('speak to the reader as usted in Spanish, and name the sample order one way', () => {
    const guide = readFileSync(fileURLToPath(new URL('../../src/guide/es.md', import.meta.url)), 'utf8')
    for (const text of [Object.values(flatten(es)).join('\n'), guide]) {
      expect(text.match(/\b(eres|tienes|puedes|quieres|necesitas|tu|tus|haz|vuelve a|inicia sesión de|espera \d+ minutos)\b/giu) ?? []).toEqual([])
      expect(text.match(/orden de ejemplo|carga del ejemplo/giu) ?? []).toEqual([])
    }
  })
})
