import { useState } from 'react'
import { useI18n } from '../i18n'
import type { Estimate } from '../model'

export interface CurvePoint extends Estimate { x: number }

const W = 520
const H = 230
const PAD = { left: 58, right: 14, top: 12, bottom: 26 }

/** Market price line inside its usual range; the dashed marker is the visitor's car. */
export function PriceCurve({ title, note, points, current, formatX }: {
  title: string
  note: string
  points: CurvePoint[]
  current: number
  formatX: (x: number) => string
}) {
  const { t, usd } = useI18n()
  const [hover, setHover] = useState<number | null>(null)
  if (points.length < 2) return null
  const first = points[0].x
  const last = points[points.length - 1].x
  const step = niceStep(Math.max(...points.map((p) => p.high)) / 4)
  const top = Math.ceil(Math.max(...points.map((p) => p.high)) / step) * step
  const sx = (x: number) => PAD.left + ((x - first) / (last - first)) * (W - PAD.left - PAD.right)
  const sy = (y: number) => H - PAD.bottom - (y / top) * (H - PAD.top - PAD.bottom)
  const path = (key: 'low' | 'mid' | 'high', list = points) => list.map((p) => `${sx(p.x).toFixed(1)},${sy(p[key]).toFixed(1)}`).join(' ')
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step)
  const xTicks = [0, 1, 2, 3, 4].map((i) => points[Math.round((i / 4) * (points.length - 1))])
  const active = hover === null ? null : points[hover]
  const move = (clientX: number, box: DOMRect) => {
    const x = first + (((clientX - box.left) / box.width) * W - PAD.left) / (W - PAD.left - PAD.right) * (last - first)
    setHover(points.reduce((best, p, i) => (Math.abs(p.x - x) < Math.abs(points[best].x - x) ? i : best), 0))
  }
  return (
    <section className="card chart">
      <h3>{title}</h3>
      <p className="muted small">{note}</p>
      <p className="small readout" aria-live="polite">
        {active ? <><b>{formatX(active.x)}: {usd(active.mid)}</b> ({usd(active.low)} - {usd(active.high)})</> : <span className="muted">{t.chartHint}</span>}
      </p>
      <svg viewBox={`0 0 ${W} ${H}`} className="plot" role="img" aria-label={`${title}. ${formatX(first)}: ${usd(points[0].mid)}, ${formatX(last)}: ${usd(points[points.length - 1].mid)}`}
        onPointerMove={(e) => move(e.clientX, e.currentTarget.getBoundingClientRect())} onPointerLeave={() => setHover(null)}>
        {ticks.map((tick) => (
          <g key={tick}>
            <line className="grid-line" x1={PAD.left} x2={W - PAD.right} y1={sy(tick)} y2={sy(tick)} />
            <text className="axis" x={PAD.left - 8} y={sy(tick) + 4} textAnchor="end">{usd(tick)}</text>
          </g>
        ))}
        {xTicks.map((p, i) => (
          <text key={p.x} className="axis" x={sx(p.x)} y={H - 8} textAnchor={i === 0 ? 'start' : i === 4 ? 'end' : 'middle'}>{formatX(p.x)}</text>
        ))}
        <polygon className="band" points={`${path('high')} ${path('low', [...points].reverse())}`} />
        <polyline className="line" points={path('mid')} />
        {current >= first && current <= last && <line className="marker" x1={sx(current)} x2={sx(current)} y1={PAD.top} y2={H - PAD.bottom} />}
        {active && <circle className="dot" cx={sx(active.x)} cy={sy(active.mid)} r={5} />}
      </svg>
    </section>
  )
}

function niceStep(raw: number): number {
  const size = 10 ** Math.floor(Math.log10(Math.max(raw, 1)))
  return ([1, 2, 2.5, 5, 10].find((factor) => factor * size >= raw) ?? 10) * size
}
