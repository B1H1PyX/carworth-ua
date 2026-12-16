import { useEffect, useMemo, useState } from 'react'
import { useI18n } from '../i18n'
import { loadDeals, type CarInput, type Deal } from '../model'

const PAGE = 24

export function DealsView({ onCheck }: { onCheck: (car: CarInput, asking: string) => void }) {
  const { t, num, place, region } = useI18n()
  const [deals, setDeals] = useState<Deal[] | null>(null)
  const [error, setError] = useState('')
  const [make, setMake] = useState('')
  const [oblast, setOblast] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [shown, setShown] = useState(PAGE)

  useEffect(() => {
    let alive = true
    loadDeals(import.meta.env.BASE_URL).then((value) => alive && setDeals(value)).catch((e: unknown) => alive && setError(String(e)))
    return () => { alive = false }
  }, [])

  const makes = useMemo(() => [...new Set(deals?.map((deal) => deal.make))].sort((a, b) => a.localeCompare(b)), [deals])
  const regions = useMemo(
    () => [...new Set(deals?.flatMap((deal) => deal.region ?? []))].sort((a, b) => a.localeCompare(b, 'uk')), [deals])
  if (error) return <p className="card empty">{t.loadError} {error}</p>
  if (!deals) return <p className="card empty">{t.loading}</p>
  const found = deals.filter((deal) =>
    (!make || deal.make === make) && (!oblast || deal.region === oblast) && (!maxPrice || deal.price <= Number(maxPrice)))
  return (
    <section className="deals">
      <h2>{t.dealsTitle}</h2>
      <p className="muted lead">{t.dealsNote}</p>
      <div className="card form">
        <div className="fields three">
          <label><span>{t.make}</span>
            <select value={make} onChange={(e) => { setMake(e.target.value); setShown(PAGE) }}>
              <option value="">{t.all}</option>
              {makes.map((name) => <option key={name} value={name}>{place(name)}</option>)}
            </select>
          </label>
          <label><span>{t.region}</span>
            <select value={oblast} onChange={(e) => { setOblast(e.target.value); setShown(PAGE) }}>
              <option value="">{t.all}</option>
              {regions.map((name) => <option key={name} value={name}>{region(name)}</option>)}
            </select>
          </label>
          <label><span>{t.maxPrice}</span>
            <input type="number" inputMode="numeric" min={0} step={500} value={maxPrice} onChange={(e) => { setMaxPrice(e.target.value); setShown(PAGE) }} />
          </label>
        </div>
      </div>
      <p className="small muted">{t.found(num(found.length))}</p>
      {found.length === 0 && <p className="card empty">{t.noDeals}</p>}
      <ul className="grid">
        {found.slice(0, shown).map((deal) => <DealCard key={deal.url} deal={deal} onCheck={onCheck} />)}
      </ul>
      {shown < found.length && <button type="button" className="more" onClick={() => setShown(shown + PAGE)}>{t.more}</button>}
    </section>
  )
}

function DealCard({ deal, onCheck }: { deal: Deal; onCheck: (car: CarInput, asking: string) => void }) {
  const { t, usd, num, percent, label, region, place } = useI18n()
  const facts = [
    t.thousandKm(num(deal.km / 1000)),
    deal.fuel && label('fuel', deal.fuel) + (deal.engine ? `, ${deal.engine} ${t.litres}` : ''),
    deal.gearbox && label('gearbox', deal.gearbox),
  ].filter(Boolean)
  const { key, year, km, fuel, engine, power, gearbox, body, region: oblast } = deal
  const text = deal.text && { score: deal.text[0], words: deal.text[1] }
  return (
    <li className="card car">
      <a href={deal.url} target="_blank" rel="noopener noreferrer nofollow" className="car-link">
        <div className="car-photo">
          {deal.photo ? <img src={deal.photo} alt="" loading="lazy" referrerPolicy="no-referrer" /> : <span className="muted">{t.noPhoto}</span>}
          <span className="badge">{deal.source === 'olx' ? 'OLX' : 'AUTO.RIA'}</span>
        </div>
        <div className="car-body">
          <h3>{place(deal.make)} {place(deal.model)} <span className="muted">{deal.year}</span></h3>
          <p className="price">{usd(deal.price)} <span className="good">{t.cheaper(percent(1 - deal.price / deal.mid))}</span></p>
          <p className="small muted">{t.market}: {usd(deal.mid)}</p>
          <p className="small">{facts.join(' · ')}</p>
          <p className="small muted">{[deal.city && place(deal.city), deal.region && `${region(deal.region)} ${t.oblast}`].filter(Boolean).join(', ')}</p>
        </div>
      </a>
      <button type="button" className="link" onClick={() => onCheck({ key, year, km, fuel, engine, power, gearbox, body, region: oblast, damaged: false, notRunning: false, text }, String(deal.price))}>{t.check}</button>
    </li>
  )
}
