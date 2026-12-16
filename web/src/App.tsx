import { useEffect, useMemo, useState } from 'react'
import { AboutView, REPO_URL } from './components/AboutView'
import { DealsView } from './components/DealsView'
import { EstimateView } from './components/EstimateView'
import { I18nContext, LANG_KEY, detectLang, makeI18n, useI18n, type Lang } from './i18n'
import { carFromQuery, carToQuery, loadModel, typicalCar, type CarInput, type PriceModel } from './model'

const VIEWS = ['estimate', 'deals', 'about'] as const
type View = (typeof VIEWS)[number]

function storedLang(): string | null {
  try { return window.localStorage.getItem(LANG_KEY) } catch { return null }
}

export default function App() {
  const [lang, setLang] = useState<Lang>(() => detectLang(window.location.search, storedLang(), navigator.language))
  const i18n = useMemo(() => makeI18n(lang, setLang), [lang])
  useEffect(() => {
    try { window.localStorage.setItem(LANG_KEY, lang) } catch { /* private mode: keep it for this visit */ }
    document.documentElement.lang = lang
    document.title = i18n.t.title
  }, [lang, i18n])
  return <I18nContext.Provider value={i18n}><Page /></I18nContext.Provider>
}

function Page() {
  const { t, lang, setLang } = useI18n()
  const [model, setModel] = useState<PriceModel | null>(null)
  const [error, setError] = useState('')
  const [view, setView] = useState<View>(() => VIEWS.find((name) => window.location.hash === `#${name}`) ?? 'estimate')
  const [car, setCar] = useState<CarInput | null>(null)
  const [asking, setAsking] = useState('')

  useEffect(() => {
    let alive = true
    loadModel(import.meta.env.BASE_URL).then((loaded) => {
      if (!alive) return
      const popular = loaded.meta.catalogue.reduce((a, b) => (b.ads > a.ads ? b : a))
      setAsking((new URLSearchParams(window.location.search).get('ask') ?? '').replace(/\D/g, '').slice(0, 8))
      setCar(carFromQuery(window.location.search, loaded) ?? typicalCar(popular, loaded.meta))
      setModel(loaded)
    }).catch((e: unknown) => alive && setError(String(e)))
    return () => { alive = false }
  }, [])

  useEffect(() => {
    if (car) window.history.replaceState(null, '', `${window.location.pathname}${carToQuery(car, asking)}#${view}`)
  }, [car, asking, view])

  return (
    <>
      <header className="top">
        <div className="wrap top-inner">
          <a className="brand" href={import.meta.env.BASE_URL}>CarWorth <span className="muted">UA</span></a>
          <p className="muted small">{t.tagline}</p>
          <button type="button" className="lang" lang={lang === 'en' ? 'uk' : 'en'} onClick={() => setLang(lang === 'en' ? 'uk' : 'en')}>{t.langSwitch}</button>
          <a className="gh" href={REPO_URL} target="_blank" rel="noopener noreferrer">GitHub</a>
        </div>
        <nav className="wrap tabs">
          {VIEWS.map((name) => (
            <button key={name} type="button" aria-current={view === name ? 'page' : undefined} onClick={() => { setView(name); window.scrollTo(0, 0) }}>{t.tabs[name]}</button>
          ))}
        </nav>
      </header>
      <main className="wrap">
        {error && <p className="card empty">{t.loadError} {error}</p>}
        {!error && (!model || !car) && <p className="card empty">{t.loading}</p>}
        {model && car && view === 'estimate' && <EstimateView model={model} car={car} asking={asking} onCar={setCar} onAsking={setAsking} />}
        {model && view === 'deals' && (
          <DealsView onCheck={(next, price) => { setCar(next); setAsking(price); setView('estimate'); window.scrollTo(0, 0) }} />
        )}
        {model && view === 'about' && <AboutView meta={model.meta} />}
      </main>
      <footer className="wrap foot muted small">{t.footer}</footer>
    </>
  )
}
