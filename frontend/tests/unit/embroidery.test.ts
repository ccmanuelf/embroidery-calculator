import type { Lists } from '@/api'
import { describe, expect, it } from 'vitest'
import { blankInputs, hasRequired, numberFormat, payload, SAMPLE, sampleInputs, shownName } from '@/lib/embroidery'

const lists: Lists = {
  thread_items: [{ id: 'thread-1', name: 'Thread item 1' }],
  hoops: [{ id: 'hoop-1', name: 'Hoop 1' }],
  machines: [{ id: 'machine-1', name: 'Machine 1', heads: 1 }, { id: 'machine-4', name: 'Machine 4', heads: 21 }],
  bobbins: [{ id: 'L', name: 'Type L' }],
}

describe('the sample order', () => {
  it('takes the study\'s stitch count and its 21-head machine, and leaves the rest to the defaults', () => {
    const inputs = sampleInputs(lists)
    expect(inputs).toMatchObject({ stitches: '7340', colors: '1', quantity: '2100', machine_id: 'machine-4' })
    expect(inputs.trims).toBe('')
    expect(inputs.hoop_id).toBe('')
    expect(SAMPLE.heads).toBe(21)
  })

  it('carries its own made-up product, and none when no words are given', () => {
    expect(sampleInputs(lists, { product: 'Sample polo', description: 'Made up' })).toMatchObject({ product: 'Sample polo', description: 'Made up' })
    expect(sampleInputs(lists)).toMatchObject({ product: '', description: '' })
  })

  it('falls back to the default machine when no machine on the list has 21 heads', () => {
    expect(sampleInputs({ ...lists, machines: [lists.machines[0]] }).machine_id).toBe('')
  })
})

describe('what goes to the backend', () => {
  it('leaves out every empty field, so the backend fills and names its default', () => {
    const inputs = { ...blankInputs(), stitches: '10000', colors: '5', quantity: '1500', trims: '' }
    expect(payload(inputs)).toEqual({ stitches: '10000', colors: '5', quantity: '1500' })
    expect(payload({ ...inputs, topping: true })).toMatchObject({ topping: true })
  })

  it('sends the product and its description only when typed', () => {
    const inputs = { ...blankInputs(), stitches: '1', colors: '1', quantity: '1' }
    expect(payload(inputs)).not.toHaveProperty('product')
    expect(payload({ ...inputs, product: 'Example polo', description: 'Example knit' })).toMatchObject({ product: 'Example polo', description: 'Example knit' })
  })

  it('needs only stitches, colors and quantity', () => {
    expect(hasRequired(blankInputs())).toBe(false)
    expect(hasRequired({ ...blankInputs(), stitches: '1', colors: '1', quantity: '1' })).toBe(true)
  })
})

describe('numbers', () => {
  it('are written the US and Mexican way, half rounded up as the reports round', () => {
    expect(numberFormat('en')(6182.4, 1)).toBe('6,182.4')
    expect(numberFormat('es')(1234.5, 1)).toBe('1,234.5')
    expect(numberFormat('en')(15.625, 2)).toBe('15.63')
  })
})

describe('a result\'s name', () => {
  it('reads the unnamed default in the page\'s language and leaves a typed name as typed', () => {
    const word = (n: string) => `Orden ${n}`
    expect(shownName('Order 10', word)).toBe('Orden 10')
    expect(shownName('Orden 10', n => `Order ${n}`)).toBe('Order 10')
    expect(shownName('Order for the spring run', word)).toBe('Order for the spring run')
    expect(shownName('Order 10b', word)).toBe('Order 10b')
  })
})
