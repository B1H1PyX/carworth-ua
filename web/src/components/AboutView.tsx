import { useI18n } from '../i18n'
import type { Errors, ModelMeta } from '../model'

export const REPO_URL = 'https://github.com/B1H1PyX/carworth-ua'

export function AboutView({ meta }: { meta: ModelMeta }) {
  const { t, num, usd, percent, locale } = useI18n()
  const { metrics } = meta
  const tiles = [
    [t.medianError, percent(metrics.model.median_error, 1), t.vsBaseline(percent(metrics.baseline.median_error, 1))],
    [t.within20, percent(metrics.model.within_20), t.vsBaseline(percent(metrics.baseline.within_20))],
    [t.coverage, percent(metrics.range_coverage, 1), t.coverageTarget],
  ]
  return (
    <section className="about">
      <h2>{t.aboutTitle}</h2>
      <p className="muted lead">{t.aboutLead(num(metrics.test_cars))}</p>
      <div className="tiles">
        {tiles.map(([name, value, note]) => (
          <div className="card tile" key={name}><p className="muted small">{name}</p><p className="tile-value">{value}</p><p className="muted small">{note}</p></div>
        ))}
      </div>
      <div className="card text">
        <h3>{t.byPrice}</h3>
        <div className="table-scroll">
          <table>
            <thead><tr><th>{t.priceBand}</th><th>{t.cars}</th><th>{t.medianError}</th><th>{t.meanUsd}</th></tr></thead>
            <tbody>
              {metrics.by_price.map((row) => (
                <tr key={row.from}>
                  <td>{row.to ? `${usd(row.from)} - ${usd(row.to)}` : `${usd(row.from)}+`}</td><td>{num(row.cars)}</td>
                  <td>{percent(row.median_error, 1)}</td><td>{usd(row.mean_error_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      {metrics.text && <TextEffect text={metrics.text} />}
      <div className="card text"><h3>{t.limitsTitle}</h3><ul>{t.limits.map((text) => <li key={text}>{text}</li>)}</ul></div>
      <div className="card text">
        <h3>{t.howTitle}</h3>
        <p>{t.how(num(meta.cars))}</p>
        <p className="muted small">{t.trained}: {new Date(meta.trained_at).toLocaleDateString(locale, { dateStyle: 'long' })} · <a href={REPO_URL} target="_blank" rel="noopener noreferrer">{t.source}</a></p>
      </div>
    </section>
  )
}

function TextEffect({ text }: { text: NonNullable<ModelMeta['metrics']['text']> }) {
  const { t, num, percent } = useI18n()
  const rows: [string, Errors, Errors][] = [
    [t.allCars, text.form, text.full],
    [t.cheapCars, text.cheap_form, text.cheap_full],
  ]
  return (
    <div className="card text">
      <h3>{t.textTitle}</h3>
      <p>{t.textLead(num(text.cars))}</p>
      <div className="table-scroll">
        <table>
          <thead><tr><th>{t.medianError}</th><th>{t.withoutText}</th><th>{t.withText}</th></tr></thead>
          <tbody>
            {rows.map(([name, form, full]) => (
              <tr key={name}><td>{name}</td><td>{percent(form.median_error, 1)}</td><td>{percent(full.median_error, 1)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
