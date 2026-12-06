export interface NetBar {
  key: string;
  label: string;
  value: number;
  low?: number;
  high?: number;
  color: string;
  note?: string;
}

const ROW = 26;
const LABEL = 250;
const NOTE = 170;
const W = 860;

export function NetBars({
  bars,
  format,
  ariaLabel,
}: {
  bars: NetBar[];
  format: (v: number) => string;
  ariaLabel: string;
}) {
  const extent = Math.max(
    0.05,
    ...bars.flatMap((b) => [Math.abs(b.low ?? b.value), Math.abs(b.high ?? b.value)]),
  );
  const plot = W - LABEL - NOTE;
  const zero = LABEL + plot / 2;
  const fx = (v: number) => zero + (v / extent) * (plot / 2 - 6);
  const H = bars.length * ROW + 24;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={ariaLabel}>
      <line
        x1={zero}
        x2={zero}
        y1={0}
        y2={H - 18}
        stroke="var(--foreground)"
        strokeWidth={0.8}
        opacity={0.5}
      />
      {[-1, -0.5, 0.5, 1].map((f) => (
        <g key={f}>
          <line
            x1={fx(f * extent)}
            x2={fx(f * extent)}
            y1={0}
            y2={H - 18}
            stroke="var(--grid)"
            strokeDasharray="2 4"
          />
          <text
            x={fx(f * extent)}
            y={H - 4}
            textAnchor="middle"
            fontSize={10.5}
            fill="var(--muted-foreground)"
          >
            {format(f * extent)}
          </text>
        </g>
      ))}
      {bars.map((b, i) => {
        const y = i * ROW + 4;
        const x0 = Math.min(fx(0), fx(b.value));
        return (
          <g key={b.key}>
            <title>{`${b.label}: ${format(b.value)}`}</title>
            <text x={LABEL - 10} y={y + 14} textAnchor="end" fontSize={12} fill="var(--foreground)">
              {b.label}
            </text>
            <rect
              x={x0}
              y={y + 3}
              width={Math.abs(fx(b.value) - fx(0))}
              height={ROW - 10}
              fill={b.color}
              rx={1.5}
            />
            {b.low !== undefined && b.high !== undefined ? (
              <line
                x1={fx(b.low)}
                x2={fx(b.high)}
                y1={y + ROW / 2 - 1}
                y2={y + ROW / 2 - 1}
                stroke="var(--foreground)"
                strokeWidth={1}
                opacity={0.6}
              />
            ) : null}
            <text x={LABEL + plot + 8} y={y + 14} fontSize={11} fill="var(--muted-foreground)">
              {b.note ?? format(b.value)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
