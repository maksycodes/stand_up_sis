import { useState } from 'react'
import type { ReliabilityBin } from '../api'

interface Tip {
  x: number
  y: number
  text: string
}

/* ---------------------------------------------------------------- AP bars */
export function APBarChart({
  rows,
  baseline,
}: {
  rows: { label: string; value: number }[]
  baseline: number
}) {
  const [tip, setTip] = useState<Tip | null>(null)
  const W = 620
  const labelW = 215
  const rowH = 46
  const top = 24
  const H = top + rows.length * rowH + 30
  const plotW = W - labelW - 56
  const x = (v: number) => labelW + v * plotW
  return (
    <div className="chart-wrap">
      <svg className="chart" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Average precision by feature set">
        <g className="grid">
          {[0, 0.25, 0.5, 0.75, 1].map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={top} y2={top + rows.length * rowH} />
              <text x={x(t)} y={H - 8} textAnchor="middle">
                {t.toFixed(2)}
              </text>
            </g>
          ))}
        </g>
        {rows.map((r, i) => {
          const y = top + i * rowH + 12
          return (
            <g
              key={r.label}
              onMouseEnter={() => setTip({ x: x(r.value), y, text: `${r.label}: AP ${r.value.toFixed(3)}` })}
              onMouseLeave={() => setTip(null)}
            >
              <rect x={labelW} y={y - 8} width={plotW} height={38} fill="transparent" />
              <text x={labelW - 12} y={y + 15} textAnchor="end" style={{ fill: 'var(--text)', fontWeight: 550 }}>
                {r.label}
              </text>
              <path
                d={`M${x(0)},${y} H${x(r.value) - 4} a4,4 0 0 1 4,4 V${y + 18} a4,4 0 0 1 -4,4 H${x(0)} Z`}
                fill="var(--chart-a)"
              />
              <text x={x(r.value) + 8} y={y + 15} style={{ fill: 'var(--text)', fontWeight: 600 }}>
                {r.value.toFixed(3)}
              </text>
            </g>
          )
        })}
        <line
          x1={x(baseline)}
          x2={x(baseline)}
          y1={top - 4}
          y2={top + rows.length * rowH}
          stroke="var(--text-2)"
          strokeDasharray="4 3"
          strokeWidth={1.5}
        />
        <text x={x(baseline)} y={top - 10} textAnchor="middle" style={{ fontSize: 11 }}>
          Random baseline {baseline.toFixed(3)}
        </text>
      </svg>
      {tip && (
        <div className="chart-tip" style={{ left: `${(tip.x / W) * 100}%`, top: `${(tip.y / H) * 100}%` }}>
          {tip.text}
        </div>
      )}
    </div>
  )
}

/* ---------------------------------------------------------- reliability */
export function ReliabilityChart({ original, recalibrated }: { original: ReliabilityBin[]; recalibrated: ReliabilityBin[] }) {
  const [tip, setTip] = useState<Tip | null>(null)
  const S = 380
  const m = { l: 52, r: 16, t: 14, b: 44 }
  const W = S + m.l + m.r
  const H = S + m.t + m.b
  const sx = (v: number) => m.l + v * S
  const sy = (v: number) => m.t + (1 - v) * S
  const ticks = [0, 0.2, 0.4, 0.6, 0.8, 1]

  const series = [
    { name: 'Original', bins: original, color: 'var(--chart-a)', dash: undefined, shape: 'circle' as const },
    { name: 'Recalibrated', bins: recalibrated, color: 'var(--chart-b)', dash: '6 4', shape: 'square' as const },
  ]

  return (
    <div className="chart-wrap" style={{ maxWidth: 430, margin: '0 auto' }}>
      <svg className="chart" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Reliability diagram">
        <g className="grid">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={sx(t)} x2={sx(t)} y1={m.t} y2={m.t + S} />
              <line x1={m.l} x2={m.l + S} y1={sy(t)} y2={sy(t)} />
              <text x={sx(t)} y={m.t + S + 18} textAnchor="middle">
                {t.toFixed(1)}
              </text>
              <text x={m.l - 8} y={sy(t) + 4} textAnchor="end">
                {t.toFixed(1)}
              </text>
            </g>
          ))}
        </g>
        <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} stroke="var(--border-strong)" strokeWidth={1.5} strokeDasharray="2 3" />
        <text x={sx(0.62)} y={sy(0.69)} transform={`rotate(-45 ${sx(0.62)} ${sy(0.69)})`} style={{ fontSize: 11, fill: 'var(--text-3)' }}>
          Perfect calibration
        </text>
        <text x={m.l + S / 2} y={H - 4} textAnchor="middle" style={{ fill: 'var(--text)' }}>
          Mean predicted probability
        </text>
        <text transform={`translate(13 ${m.t + S / 2}) rotate(-90)`} textAnchor="middle" style={{ fill: 'var(--text)' }}>
          Observed defect rate
        </text>
        {series.map((s) => {
          const pts = s.bins.filter((b) => b.count > 0 && b.mean_predicted !== null && b.observed_rate !== null)
          return (
            <g key={s.name}>
              <polyline
                fill="none"
                stroke={s.color}
                strokeWidth={2}
                strokeDasharray={s.dash}
                points={pts.map((b) => `${sx(b.mean_predicted!)},${sy(b.observed_rate!)}`).join(' ')}
              />
              {pts.map((b) => {
                const cx = sx(b.mean_predicted!)
                const cy = sy(b.observed_rate!)
                const text = `${s.name} · bin ${b.bin_lower.toFixed(1)}–${b.bin_upper.toFixed(1)} · n=${b.count}, positives ${b.positives} · predicted ${b.mean_predicted!.toFixed(3)} · observed ${b.observed_rate!.toFixed(3)}`
                return (
                  <g key={b.bin_lower} onMouseEnter={() => setTip({ x: cx, y: cy, text })} onMouseLeave={() => setTip(null)}>
                    <circle cx={cx} cy={cy} r={12} fill="transparent" />
                    {s.shape === 'circle' ? (
                      <circle cx={cx} cy={cy} r={4.5} fill={s.color} stroke="var(--surface)" strokeWidth={2} />
                    ) : (
                      <rect x={cx - 4.5} y={cy - 4.5} width={9} height={9} fill={s.color} stroke="var(--surface)" strokeWidth={2} />
                    )}
                  </g>
                )
              })}
            </g>
          )
        })}
      </svg>
      {tip && (
        <div className="chart-tip" style={{ left: `${(tip.x / W) * 100}%`, top: `${(tip.y / H) * 100}%` }}>
          {tip.text}
        </div>
      )}
      <div className="legend" style={{ marginTop: 6, paddingLeft: m.l }}>
        <span>
          <svg width="22" height="10" aria-hidden>
            <line x1="0" y1="5" x2="22" y2="5" stroke="var(--chart-a)" strokeWidth="2" />
            <circle cx="11" cy="5" r="4" fill="var(--chart-a)" />
          </svg>
          Original probabilities
        </span>
        <span>
          <svg width="22" height="10" aria-hidden>
            <line x1="0" y1="5" x2="22" y2="5" stroke="var(--chart-b)" strokeWidth="2" strokeDasharray="5 3" />
            <rect x="7" y="1" width="8" height="8" fill="var(--chart-b)" />
          </svg>
          Recalibrated (logistic)
        </span>
      </div>
    </div>
  )
}
