import { useMemo } from 'react'
import { useI18n } from '../i18n'
import { typicalCar, verdict, type CarInput, type Factor, type PriceModel } from '../model'
import { PriceCurve } from './PriceCurve'

const CARSCOPE = 'https://b1h1pyx.github.io/carscope-ua/'
const FEW_ADS = 50

interface Props {
  model: PriceModel
  car: CarInput
  asking: string
  onCar: (car: CarInput) => void
  onAsking: (value: string) => void
}

export function EstimateView(props: Props) {
  return (
    <>
      <div className="split">
        <CarForm {...props} />
        <Result {...props} />
      </div>
      <Curves model={props.model} car={props.car} />
    </>
  )
}

function CarForm({ model, car, asking, onCar, onAsking }: Props) {
  const { t, label, region, place } = useI18n()
  const { meta } = model
  const make = model.items.get(car.key)!.make
  const makes = useMemo(() => [...new Set(meta.catalogue.map((item) => item.make))].sort((a, b) => a.localeCompare(b)), [meta])
  const models = meta.catalogue.filter((item) => item.make === make)
  const pick = (key: string) => onCar(typicalCar(model.items.get(key)!, meta))
  const pickMake = (name: string) =>
    pick(meta.catalogue.filter((item) => item.make === name).reduce((a, b) => (b.ads > a.ads ? b : a)).key)
  const set = (change: Partial<CarInput>) => onCar({ ...car, ...change })
  const options = (kind: 'fuel' | 'gearbox' | 'body', keys: string[]): [string, string][] => keys.map((key) => [key, label(kind, key)])
  return (
    <form className="card form" onSubmit={(event) => event.preventDefault()}>
      <h2>{t.yourCar}</h2>
      <div className="fields">
        <label><span>{t.make}</span>
          <select value={make} onChange={(e) => pickMake(e.target.value)}>
            {makes.map((name) => <option key={name} value={name}>{place(name)}</option>)}
          </select>
        </label>
        <label><span>{t.model}</span>
          <select value={car.key} onChange={(e) => pick(e.target.value)}>
            {models.map((item) => <option key={item.key} value={item.key}>{place(item.model)}</option>)}
          </select>
        </label>
        <NumberField label={t.year} value={car.year} min={1985} max={2027} onValue={(year) => set({ year: Math.round(year) })} />
        <NumberField label={t.km} value={car.km} min={0} max={700_000} step={1000} onValue={(km) => set({ km: Math.round(km) })} />
        <Choice label={t.fuel} value={car.fuel} options={options('fuel', meta.fuels)}
          onValue={(fuel) => set({ fuel, ...(fuel === 'electric' ? { engine: null, gearbox: 'automatic' } : {}) })} />
        <NumberField key={car.key} label={t.engine} value={car.engine} min={0.1} max={10} step={0.1} disabled={car.fuel === 'electric'}
          onValue={(engine) => set({ engine })} onClear={() => set({ engine: null })} />
        <Choice label={t.gearbox} value={car.gearbox} options={options('gearbox', meta.gearboxes)} onValue={(gearbox) => set({ gearbox })} />
        <Choice label={t.body} value={car.body} options={options('body', meta.bodies)} onValue={(body) => set({ body })} />
        <Choice label={t.region} value={car.region} options={meta.encoder.regions.map((name) => [name, region(name)])} onValue={(value) => set({ region: value })} />
        <label><span>{t.asking}</span>
          <input type="number" inputMode="numeric" min={0} step={100} placeholder={t.askingHint} value={asking} onChange={(e) => onAsking(e.target.value.slice(0, 8))} />
        </label>
      </div>
      <label className="check"><input type="checkbox" checked={car.damaged} onChange={(e) => set({ damaged: e.target.checked })} />{t.damaged}</label>
    </form>
  )
}

function NumberField({ label, value, min, max, step = 1, disabled, onValue, onClear }: {
  label: string
  value: number | null
  min: number
  max: number
  step?: number
  disabled?: boolean
  onValue: (value: number) => void
  onClear?: () => void
}) {
  const { t } = useI18n()
  // Uncontrolled while typing: "20" on the way to "2015" must not be corrected or priced.
  return (
    <label><span>{label}</span>
      <input key={`${value}`} type="number" inputMode="decimal" min={min} max={max} step={step === 1000 ? 'any' : step} disabled={disabled}
        defaultValue={value ?? ''} placeholder={disabled ? '-' : onClear ? t.unknown : undefined}
        onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur() }}
        onBlur={(e) => {
          const text = e.target.value
          if (text === '') {
            if (onClear) onClear()
            else e.target.value = String(value ?? '')
            return
          }
          const next = Math.min(max, Math.max(min, Number(text)))
          e.target.value = String(next)
          if (next !== value) onValue(next)
        }} />
    </label>
  )
}

function Choice({ label, value, options, onValue }: {
  label: string
  value: string | null
  options: [string, string][]
  onValue: (value: string | null) => void
}) {
  const { t } = useI18n()
  return (
    <label><span>{label}</span>
      <select value={value ?? ''} onChange={(e) => onValue(e.target.value || null)}>
        <option value="">{t.unknown}</option>
        {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select>
    </label>
  )
}

function Result({ model, car, asking }: Props) {
  const { t, usd, num, percent, place, label, region } = useI18n()
  const item = model.items.get(car.key)!
  const price = model.estimate(car)
  const factors = model.factors(car)
  const ask = Number(asking)
  const kind = ask > 0 ? verdict(ask, price) : null
  const diff = Math.abs(ask / price.mid - 1)
  const [from, , to] = item.years
  const typical = (factor: Factor): string => {
    if (factor.typical === null) return ''
    if (factor.kind === 'km') return t.thousandKm(num(Number(factor.typical) / 1000))
    if (factor.kind === 'engine') return `${factor.typical} ${t.litres}`
    if (factor.kind === 'region') return `${region(String(factor.typical))} ${t.oblast}`
    return factor.kind === 'damaged' ? '' : label(factor.kind, String(factor.typical))
  }
  const scale = Math.max(0.1, ...factors.map((factor) => Math.abs(factor.share)))
  const query = new URLSearchParams({ make: item.make, model: car.key.split('|')[1] })
  return (
    <section className="card result" aria-live="polite">
      <p className="muted">{t.fairPrice}</p>
      <p className="big">{usd(price.mid)}</p>
      <RangeBar {...price} ask={ask > 0 ? ask : null} />
      <p>{t.range(usd(price.low), usd(price.high))}. <span className="muted">{t.rangeNote}.</span></p>
      {kind && (
        <p className={`verdict is-${kind}`}><b>{t.verdicts[kind]}.</b> {diff < 0.01 ? t.verdictSame(usd(ask)) : t.verdictText(usd(ask), percent(diff), kind)}</p>
      )}
      {(car.year < from || car.year > to) && <p className="verdict is-above">{t.outOfRange(from, to)}</p>}
      <h3>{t.factorsTitle}</h3>
      <p className="muted small">{factors.length ? t.factorsNote : t.factorsNone}</p>
      <ul className="factors">
        {factors.map((factor) => (
          <li key={factor.kind}>
            <span>{t.factors[factor.kind]} <span className="muted small">{typical(factor) && t.vs(typical(factor))}</span></span>
            <span className="factor-track" aria-hidden="true">
              <span className={factor.share > 0 ? 'up' : 'down'} style={{ width: `${(Math.abs(factor.share) / scale) * 50}%` }} />
            </span>
            <b>{factor.share > 0 ? '+' : '-'}{percent(Math.abs(factor.share), 1)}</b>
          </li>
        ))}
      </ul>
      <p className="small muted">
        {t.basis(num(item.ads), place(`${item.make} ${item.model}`))}. {item.ads < FEW_ADS && t.fewAds}{' '}
        <a href={`${CARSCOPE}?${query}`} target="_blank" rel="noopener noreferrer">{t.seeAds}</a>
      </p>
    </section>
  )
}

function RangeBar({ low, mid, high, ask }: { low: number; mid: number; high: number; ask: number | null }) {
  const from = low * 0.75
  const to = high * 1.2
  const at = (value: number) => `${Math.min(100, Math.max(0, ((value - from) / (to - from)) * 100))}%`
  return (
    <div className="range-bar" aria-hidden="true">
      <span className="range-fill" style={{ left: at(low), right: `calc(100% - ${at(high)})` }} />
      <span className="range-mid" style={{ left: at(mid) }} />
      {ask !== null && <span className="range-ask" style={{ left: at(ask) }} />}
    </div>
  )
}

function Curves({ model, car }: { model: PriceModel; car: CarInput }) {
  const { t, num } = useI18n()
  const [byYear, byKm] = useMemo(() => {
    const [from, , to] = model.items.get(car.key)!.years
    const years = []
    for (let year = from; year <= to; year += 1) {
      years.push({ x: year, ...model.estimate({ ...car, year, km: model.meta.mileage_by_year[String(year)] ?? car.km }) })
    }
    const kms = []
    for (let km = 0; km <= 400_000; km += 10_000) kms.push({ x: km, ...model.estimate({ ...car, km }) })
    return [years, kms]
  }, [model, car])
  return (
    <div className="charts">
      <PriceCurve title={t.byYear} note={t.byYearNote} points={byYear} current={car.year} formatX={String} />
      <PriceCurve title={t.byKm} note={t.byKmNote} points={byKm} current={car.km} formatX={(km) => t.thousandKm(num(km / 1000))} />
    </div>
  )
}
