import type { Lists } from '@/api'
import { describe, expect, it } from 'vitest'
import { blankInputs, hasRequired, numberFormat, payload, SAMPLE, sampleInputs, sampleStandIn, shownName } from '@/lib/embroidery'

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
    // Float noise under the 15th digit is not a number anyone wrote: 55 ÷ 8 shows 6.88, as the reports show it
    expect(numberFormat('en')(6.874999999999999, 2)).toBe('6.88')
    expect(numberFormat('en')(22.985, 2)).toBe('22.99')
  })
})

describe('a result\'s name', () => {
  it('reads the unnamed default in the page\'s language and leaves a typed name as typed', () => {
    const word = (n: string) => `Orden ${n}`
    expect(shownName('', 10, word)).toBe('Orden 10')
    expect(shownName('Order 10', 10, word)).toBe('Orden 10')
    expect(shownName('Orden 10', 10, n => `Order ${n}`)).toBe('Order 10')
    expect(shownName('Order for the spring run', 10, word)).toBe('Order for the spring run')
    expect(shownName('Order 10b', 10, word)).toBe('Order 10b')
    // A typed name that reads like another result's default stays as typed
    expect(shownName('Order 5', 10, word)).toBe('Order 5')
  })
})

describe('the sample on an edited machine list', () => {
  const machine = (id: string, heads: number) => ({ id, name: `Machine ${id}`, heads, speed_spm: 800 })
  const lists = (machines: ReturnType<typeof machine>[]) => ({ thread_items: [], hoops: [], bobbins: [], machines })
  it('runs on the 21-head machine when the list has one, and names its stand-in when it does not, adding none', () => {
    expect(sampleStandIn(lists([machine('a', 1), machine('b', 21)]))).toBeNull()
    const older = lists([machine('a', 1), machine('b', 6)])
    expect(sampleStandIn(older)?.id).toBe('a')
    expect(sampleInputs(older).machine_id).toBe('')
    expect(older.machines).toHaveLength(2)
  })
})
