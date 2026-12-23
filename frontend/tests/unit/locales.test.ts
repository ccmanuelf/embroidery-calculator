import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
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

  // The owner's footer (Dec 23): one short author line, with no font or icon list (those credits are in the README)
  it('say who made the app in one short footer line', () => {
    expect(en.app.footer).toBe('Made by Manuel Campos for the manufacturing industry')
    expect(es.app.footer).toBe('Hecho por Manuel Campos para la industria manufacturera')
  })

  it('leave no text empty', () => {
    for (const messages of [en, es])
      expect(Object.values(flatten(messages)).filter(text => !text.trim())).toEqual([])
  })

  // The Spanish text speaks to the reader as usted throughout, and calls the sample order one name (Mac check, Dec 21).
  it('speak to the reader as usted in Spanish, and name the sample order one way', () => {
    const guide = readFileSync(resolve(process.cwd(), 'src/guide/es.md'), 'utf8')
    for (const text of [Object.values(flatten(es)).join('\n'), guide]) {
      expect(text.match(/\b(eres|tienes|puedes|quieres|necesitas|tu|tus|haz)\b/giu) ?? []).toEqual([])
      expect(text.match(/orden de ejemplo|carga del ejemplo/giu) ?? []).toEqual([])
    }
    // The lines the check found in the tú form, each now in usted
    expect(es.who.solo).toBe('Uso individual: usted es Administrador')
    expect(es.result.empty).toBe('Haga un cálculo para ver su resultado aquí.')
    expect(es.results.addOnly).toContain('Vuelva a calcular')
    expect(es.errors.sign_in_needed).toBe('Inicie sesión de nuevo.')
    expect(es.errors.too_many_tries).toBe('Demasiados intentos. Espere 15 minutos y vuelva a intentarlo.')
  })

  // The roles read in Spanish on the Spanish page, in the guide and in the exports, with the words the other
  // calculators use (sweep, Dec 23; the exports' words: backend/tests/test_words.py): no PowerUser, Admin, Creator or Reader left in Spanish text.
  it('name every role in Spanish', () => {
    const guide = readFileSync(resolve(process.cwd(), 'src/guide/es.md'), 'utf8')
    for (const text of [Object.values(flatten(es)).join('\n'), guide])
      expect(text.match(/\b(PowerUser|Power|Admin|Creator|Reader)\b/gu) ?? []).toEqual([])
    expect([es.roles.reader, es.roles.creator, es.roles.poweruser, es.roles.admin])
      .toEqual(['Lector', 'Creador', 'Usuario avanzado', 'Administrador'])
  })
})
