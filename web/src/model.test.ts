import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { detectLang, makeI18n } from './i18n'
import { PriceModel, carFromQuery, carToQuery, roundPrice, typicalCar, verdict, type CarInput } from './model'
import { wordCodes } from './words'

// The publish workflow points MODEL_DIR at the freshly trained model.
const dir = process.env.MODEL_DIR ?? 'fixtures'
const read = (name: string) => JSON.parse(readFileSync(`${dir}/${name}`, 'utf8'))
const trees = new Uint8Array(readFileSync(`${dir}/trees.bin`)).buffer
const words = new Uint8Array(readFileSync(`${dir}/text.bin`)).buffer
const model = new PriceModel(read('model.json'), trees, words)

interface Golden {
  car: {
    make_slug: string, model_slug: string, year: number, mileage_km: number, fuel: string | null, engine_l: number | null,
    gearbox: string | null, body: string | null, region: string | null, damaged: boolean,
    not_running: boolean, power_hp: number | null
  }
  description: string | null
  price: number[]
}

const toInput = ({ car, description }: Golden): CarInput => ({
  key: `${car.make_slug}|${car.model_slug}`, year: car.year, km: car.mileage_km, fuel: car.fuel, engine: car.engine_l,
  gearbox: car.gearbox, body: car.body, region: car.region, damaged: car.damaged, notRunning: car.not_running,
  power: car.power_hp, text: model.read(description ?? '').text,
})

const car = typicalCar(model.meta.catalogue[0], model.meta)

describe('PriceModel', () => {
  it('gives the same prices as Python', () => {
    const cases: Golden[] = read('golden.json')
    expect(cases.length).toBeGreaterThan(0)
    for (const golden of cases) {
      const { low, mid, high } = model.estimate(toInput(golden))
      expect([low, mid, high], JSON.stringify(golden.car)).toEqual(golden.price)
    }
  })

  it('rejects trees from another model', () => {
    expect(() => new PriceModel(model.meta, trees.slice(9), words)).toThrow('does not match')
  })

  it('explains only what differs from a typical car', () => {
    expect(model.factors(car)).toEqual([])
    const kinds = model.factors({ ...car, km: car.km * 3 }).map((factor) => factor.kind)
    expect(kinds.every((kind) => kind === 'km')).toBe(true)
  })
})

describe('description', () => {
  it('gives the same word codes as Python', () => {
    expect([...wordCodes('не битий, стан').keys()]).toEqual([10610, 14793])
    expect([...wordCodes('Гарний стан,<br />нова гума 2024').keys()]).toEqual([10610, 12329, 12798, 51259])
    expect(wordCodes('067 123 45 67').size).toBe(0)
  })

  it('keeps words as the visitor wrote them', () => {
    expect([...wordCodes('Не битий').values()]).toEqual(['не битий'])
  })

  it('ignores an absurd score in a link', () => {
    expect(carFromQuery(`?car=${encodeURIComponent(car.key)}&text=99,5`, model)?.text).toBeNull()
  })
})

describe('verdict', () => {
  const price = { low: 8000, mid: 10_000, high: 12_000 }
  it.each([[5000, 'suspicious'], [7000, 'below'], [8000, 'fair'], [12_000, 'fair'], [12_500, 'above']] as const)('%d is %s', (asking, kind) => {
    expect(verdict(asking, price)).toBe(kind)
  })
})

describe('link to an estimate', () => {
  it('restores the same car', () => {
    const changed = { ...car, km: 123_456, damaged: true, notRunning: true, power: 150, region: null, text: { score: -0.123456789, words: 12 } }
    expect(carFromQuery(carToQuery(changed, '9000'), model)).toEqual(changed)
  })

  it('ignores values the form does not allow', () => {
    const restored = carFromQuery(`?car=${encodeURIComponent(car.key)}&year=1200&km=-5&fuel=coal`, model)
    expect(restored).toMatchObject({ year: car.year, km: car.km, fuel: null })
    expect(carFromQuery('?car=nope', model)).toBeNull()
  })
})

describe('formatting', () => {
  it('rounds like Python', () => {
    expect([1234, 1235, 12_325, 9970].map(roundPrice)).toEqual([1230, 1240, 12_350, 9950])
  })

  it('picks the language from the link, then the saved choice, then the browser', () => {
    expect(detectLang('?lang=en', 'uk', 'uk')).toBe('en')
    expect(detectLang('', 'en', 'uk-UA')).toBe('en')
    expect(detectLang('', null, 'uk-UA')).toBe('uk')
    expect(detectLang('', null, 'de')).toBe('en')
  })

  it('has every label in both languages', () => {
    for (const lang of ['uk', 'en'] as const) {
      const { label } = makeI18n(lang)
      for (const key of model.meta.fuels) expect(label('fuel', key)).not.toBe(key)
      for (const key of model.meta.bodies) expect(label('body', key)).not.toBe(key)
      for (const key of model.meta.gearboxes) expect(label('gearbox', key)).not.toBe(key)
    }
  })
})
