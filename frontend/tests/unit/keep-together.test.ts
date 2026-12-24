import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { keepTogether, parseGuide } from '@/guide/parse'

// keepTogether only groups an example box's words into runs for the screen; joined back, the runs are the label or
// value exactly as the guide writes it, character for character, in both languages and for every example box.
const guide = (lang: 'en' | 'es') => readFileSync(resolve(process.cwd(), `src/guide/${lang}.md`), 'utf8')
const joined = (s: string) => keepTogether(s).map(run => run.text).join('')

describe('keepTogether', () => {
  for (const lang of ['en', 'es'] as const) {
    it(`gives back every example label and value of the ${lang} guide unchanged`, () => {
      const texts = parseGuide(guide(lang)).flatMap(block => (block.kind === 'example' ? [...block.inputs, ...block.expects].flat() : []))
      // The parser found the guide's example boxes, not an empty list.
      expect(texts.length).toBeGreaterThan(50)
      for (const s of texts)
        expect(joined(s)).toBe(s)
    })
  }

  for (const s of ['1,650 a 4,650', '(1', '-74.67'])
    it(`gives back "${s}" unchanged`, () => expect(joined(s)).toBe(s))

  it('keeps a number with the word after it', () => {
    expect(keepTogether('1,650 a 4,650')).toEqual([{ text: '1,650 a', keep: true }, { text: ' 4,650', keep: false }])
  })
})
