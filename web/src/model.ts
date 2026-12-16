// Runs the LightGBM model in the browser. The arithmetic mirrors carworth/model/artifact.py,
// encoder.py and trees.py; model.test.ts checks both give the same prices.

import { wordCodes } from './words'

export interface CatalogueItem {
  key: string
  make: string
  model: string
  ads: number
  median: number
  /** 1st percentile, median and 99th percentile of model years on sale. */
  years: [number, number, number]
  fuel: string | null
  engine: number | null
  power: number | null
  gearbox: string | null
  body: string | null
  region: string | null
}

export interface Errors {
  median_error: number
  mean_error: number
  mean_error_usd: number
  within_10: number
  within_20: number
}

export interface ModelMeta {
  version: string
  trained_at: string
  cars: number
  fuels: string[]
  gearboxes: string[]
  bodies: string[]
  margin: number
  text_scale: number
  metrics: {
    train_cars: number
    test_cars: number
    model: Errors
    baseline: Errors
    range_coverage: number
    /** The same held-out ads that have a description, priced with and without it. */
    text: { cars: number; form: Errors; full: Errors; cheap_form: Errors; cheap_full: Errors } | null
    by_price: ({ from: number; to?: number; cars: number } & Errors)[]
  }
  encoder: {
    regions: string[]
    makes: Record<string, number>
    models: Record<string, number>
    generations: Record<string, number>
  }
  mileage_by_year: Record<string, number>
  catalogue: CatalogueItem[]
  trees: { nodes: number; roots: Record<Quantile, number[]> }
}

type Quantile = 'low' | 'mid' | 'high'

/** A description after the text model: effect on log price and number of known words. */
export interface TextScore { score: number; words: number }

/** One word of a description and how much it moves the price on its own. */
export interface WordEffect { word: string; share: number }

export interface CarInput {
  key: string
  year: number
  km: number
  fuel: string | null
  engine: number | null
  gearbox: string | null
  body: string | null
  region: string | null
  damaged: boolean
  notRunning: boolean
  power: number | null
  text: TextScore | null
}

export interface Estimate {
  low: number
  mid: number
  high: number
}

/** One reason the price differs from a typical car of this model. */
export interface Factor {
  kind: 'km' | 'fuel' | 'engine' | 'gearbox' | 'body' | 'region' | 'damaged' | 'notRunning' | 'power' | 'text'
  /** Value of the typical car this one is compared with. */
  typical: string | number | null
  share: number
}

const LEAF = -1

export class PriceModel {
  readonly meta: ModelMeta
  readonly items: Map<string, CatalogueItem>
  private readonly right: Uint32Array
  private readonly value: Float32Array
  private readonly feature: Int8Array
  private readonly wordWeights: Int8Array

  constructor(meta: ModelMeta, trees: ArrayBuffer, words: ArrayBuffer) {
    const { nodes } = meta.trees
    if (trees.byteLength !== nodes * 9) throw new Error('trees.bin does not match model.json')
    this.meta = meta
    this.items = new Map(meta.catalogue.map((item) => [item.key, item]))
    this.right = new Uint32Array(trees, 0, nodes)
    this.value = new Float32Array(trees, nodes * 4, nodes)
    this.feature = new Int8Array(trees, nodes * 8, nodes)
    this.wordWeights = new Int8Array(words)
  }

  /** Reads a description on this device: its score for the trees and the words behind it. */
  read(description: string): { text: TextScore | null; effects: WordEffect[] } {
    const codes = wordCodes(description)
    if (codes.size === 0) return { text: null, effects: [] }
    let sum = 0
    const effects: WordEffect[] = []
    for (const [code, word] of codes) {
      sum += this.wordWeights[code]
      effects.push({ word, share: Math.exp(this.wordWeights[code] * this.meta.text_scale) - 1 })
    }
    effects.sort((a, b) => Math.abs(b.share) - Math.abs(a.share))
    return { text: { score: sum * this.meta.text_scale, words: codes.size }, effects }
  }

  estimate(car: CarInput): Estimate {
    const [low, mid, high] = this.raw(car)
    return { low: roundPrice(low), mid: roundPrice(mid), high: roundPrice(high) }
  }

  /** Unrounded range in USD. */
  private raw(car: CarInput): [number, number, number] {
    const row = this.encode(car)
    const [low, mid, high] = (['low', 'mid', 'high'] as const).map((name) => this.run(name, row)).sort((a, b) => a - b)
    const { margin } = this.meta
    return [Math.exp(Math.min(low - margin, mid)), Math.exp(mid), Math.exp(Math.max(high + margin, mid))]
  }

  /** What each way this car differs from a typical one does to the price, biggest first. */
  factors(car: CarInput): Factor[] {
    const item = this.items.get(car.key)
    if (!item) return []
    const price = this.raw(car)[1]
    const typicalKm = this.meta.mileage_by_year[String(car.year)]
    const variants: [Factor['kind'], Factor['typical'], Partial<CarInput>, boolean][] = [
      ['km', typicalKm, { km: typicalKm }, typicalKm !== undefined && Math.abs(car.km - typicalKm) >= 5000],
      ['fuel', item.fuel, { fuel: item.fuel }, car.fuel !== null && car.fuel !== item.fuel],
      ['engine', item.engine, { engine: item.engine }, car.engine !== null && car.engine !== item.engine],
      ['gearbox', item.gearbox, { gearbox: item.gearbox }, car.gearbox !== null && car.gearbox !== item.gearbox],
      ['body', item.body, { body: item.body }, car.body !== null && car.body !== item.body],
      ['region', item.region, { region: item.region }, car.region !== null && car.region !== item.region],
      ['damaged', null, { damaged: false }, car.damaged],
      ['notRunning', null, { notRunning: false }, car.notRunning],
      ['power', item.power, { power: item.power }, car.power !== null && item.power !== null && car.power !== item.power],
      ['text', null, { text: null }, car.text !== null],
    ]
    return variants
      .filter(([, , , differs]) => differs)
      .map(([kind, typical, change]) => ({ kind, typical, share: price / this.raw({ ...car, ...change })[1] - 1 }))
      .filter((factor) => Math.abs(factor.share) >= 0.005)
      .sort((a, b) => Math.abs(b.share) - Math.abs(a.share))
  }

  private encode(car: CarInput): number[] {
    const { encoder, fuels, gearboxes, bodies } = this.meta
    const make = encoder.makes[car.key.split('|', 1)[0]] ?? 0
    const model = encoder.models[car.key] ?? make
    return [
      car.year, car.km, car.engine ?? -1, car.damaged ? 1 : 0, 0,
      code(car.fuel, fuels), code(car.gearbox, gearboxes), code(car.body, bodies), code(car.region, encoder.regions),
      make, model, encoder.generations[`${car.key}|${Math.floor(car.year / 4)}`] ?? model,
      car.notRunning ? 1 : 0, car.power ?? -1, car.text?.score ?? 0, car.text?.words ?? -1,
    ]
  }

  private run(name: Quantile, row: number[]): number {
    let total = 0
    for (const root of this.meta.trees.roots[name]) {
      let node = root
      while (this.feature[node] !== LEAF) {
        node = row[this.feature[node]] <= this.value[node] ? node + 1 : this.right[node]
      }
      total += this.value[node]
    }
    return total
  }
}

const code = (value: string | null, options: string[]): number => (value === null ? -1 : options.indexOf(value))

export function roundPrice(price: number): number {
  const step = price < 2000 ? 10 : 50
  return Math.floor(price / step + 0.5) * step
}

/** Same limit as MAX_DISCOUNT in carworth/services/deals.py. */
export const SUSPICIOUS_DISCOUNT = 0.4

export type Verdict = 'suspicious' | 'below' | 'fair' | 'above'

export function verdict(asking: number, { low, mid, high }: Estimate): Verdict {
  if (asking < mid * (1 - SUSPICIOUS_DISCOUNT)) return 'suspicious'
  if (asking < low) return 'below'
  return asking > high ? 'above' : 'fair'
}

/** The car a visitor most likely means after picking only make and model. */
export function typicalCar(item: CatalogueItem, meta: ModelMeta): CarInput {
  const year = item.years[1]
  return {
    key: item.key, year, km: Math.round((meta.mileage_by_year[String(year)] ?? 150_000) / 1000) * 1000, fuel: item.fuel,
    engine: item.fuel === 'electric' ? null : item.engine, gearbox: item.gearbox, body: item.body, region: item.region,
    damaged: false, notRunning: false, power: null, text: null,
  }
}

export interface Deal {
  url: string
  photo: string | null
  source: 'autoria' | 'olx'
  key: string
  make: string
  model: string
  year: number
  km: number
  fuel: string | null
  engine: number | null
  gearbox: string | null
  body: string | null
  city: string | null
  region: string | null
  power: number | null
  text: [score: number, words: number] | null
  price: number
  low: number
  mid: number
}

async function get(url: string): Promise<Response> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`)
  return response
}

export async function loadModel(base: string): Promise<PriceModel> {
  const [meta, trees, words] = await Promise.all([
    get(`${base}model/model.json`).then((r) => r.json() as Promise<ModelMeta>),
    get(`${base}model/trees.bin`).then((r) => r.arrayBuffer()),
    get(`${base}model/text.bin`).then((r) => r.arrayBuffer()),
  ])
  return new PriceModel(meta, trees, words)
}

export const loadDeals = (base: string): Promise<Deal[]> => get(`${base}model/deals.json`).then((r) => r.json())

// The car lives in the URL, so an estimate can be shared as a link.
export function carToQuery(car: CarInput, asking: string): string {
  const params = new URLSearchParams({ car: car.key, year: String(car.year), km: String(car.km) })
  for (const key of ['fuel', 'engine', 'power', 'gearbox', 'body', 'region'] as const) {
    if (car[key] !== null) params.set(key, String(car[key]))
  }
  if (car.damaged) params.set('damaged', '1')
  if (car.notRunning) params.set('stopped', '1')
  // Only the score travels in the link, never the text itself.
  if (car.text) params.set('text', `${car.text.score},${car.text.words}`)
  if (asking) params.set('ask', asking)
  return `?${params}`
}

export function carFromQuery(search: string, model: PriceModel): CarInput | null {
  const params = new URLSearchParams(search)
  const item = model.items.get(params.get('car') ?? '')
  if (!item) return null
  const typical = typicalCar(item, model.meta)
  const number = (key: string, low: number, high: number): number | null => {
    const value = Number(params.get(key) ?? NaN)
    return Number.isFinite(value) && value >= low && value <= high ? value : null
  }
  const option = (key: string, options: string[]): string | null => {
    const value = params.get(key)
    return value !== null && options.includes(value) ? value : null
  }
  const { meta } = model
  return {
    key: item.key,
    year: Math.round(number('year', 1985, 2027) ?? typical.year),
    km: Math.round(number('km', 0, 700_000) ?? typical.km),
    fuel: option('fuel', meta.fuels),
    engine: number('engine', 0.1, 10),
    gearbox: option('gearbox', meta.gearboxes),
    body: option('body', meta.bodies),
    region: option('region', meta.encoder.regions),
    damaged: params.get('damaged') === '1',
    notRunning: params.get('stopped') === '1',
    power: number('power', 20, 1200),
    text: textFromQuery(params.get('text')),
  }
}

function textFromQuery(value: string | null): TextScore | null {
  const [score, words] = (value ?? '').split(',').map(Number)
  // The bounds keep a hand-edited link from showing an absurd price.
  if (!Number.isFinite(score) || Math.abs(score) > 3 || !Number.isInteger(words) || words < 1 || words > 300) return null
  return { score, words }
}
