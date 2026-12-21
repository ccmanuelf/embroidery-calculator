// @vitest-environment node
import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

describe('the sample note', () => {
  it('says the sample follows a published study, in general words, in both languages', () => {
    expect(en.job.sampleSource).toContain('Based on a published study from a textile journal')
    expect(es.job.sampleSource).toContain('Basada en un estudio publicado en una revista textil')
    for (const note of [en.job.sampleSource, es.job.sampleSource]) {
      expect(note).not.toMatch(/https?:|\b(19|20)\d\d\b|et al|Universit|Institut/)
    }
    // The sample's speed, bobbin life and cone length were checked against another published source (owner, Dec 21).
    expect(en.job.sampleSource).toContain('and checked against other published examples.')
    expect(es.job.sampleSource).toContain('y comparada con otros ejemplos publicados.')
  })
})
