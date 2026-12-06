export interface Bar {
  key: string;
  label: string;
  value: number;
  color: string;
  low?: number;
  high?: number;
  hatched?: boolean;
}

const BAR = 34;
const GAP = 10;
const PLOT = 190;
const TOP = 26;
const LABELS = 92;

function niceMax(value: number): number {
  if (value <= 0) return 1;
  const step = 10 ** Math.floor(Math.log10(value));
  return Math.ceil((value * 1.08) / step) * step;
}

export function BarChart({
  bars,
  format = (v) => v.toFixed(0),
  max,
  ariaLabel,
  minWidth = 420,
}: {
  bars: Bar[];
  format?: (v: number) => string;
  max?: number;
  ariaLabel: string;
  minWidth?: number;
}) {
  const top = max ?? niceMax(Math.max(...bars.map((b) => b.high ?? b.value), 0));
  const width = Math.max(bars.length * (BAR + GAP) + GAP, minWidth);
  const slot = (width - GAP) / Math.max(bars.length, 1);
  const barW = Math.min(slot - GAP, 52);
  const height = TOP + PLOT + LABELS;
  const y = (v: number) => TOP + PLOT - (Math.max(v, 0) / top) * PLOT;
  const grid = [0.25, 0.5, 0.75, 1].map((f) => TOP + PLOT - f * PLOT);
  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="h-auto w-full"
      role="img"
      aria-label={ariaLabel}
    >
      <defs>
        <pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse">
          <rect width="6" height="6" fill="white" opacity="0.25" />
          <rect width="3" height="3" fill="white" opacity="0.35" />
        </pattern>
      </defs>
      {grid.map((g) => (
        <line
          key={g}
          x1={0}
          x2={width}
          y1={g}
          y2={g}
          stroke="var(--grid)"
          strokeDasharray="2 4"
          strokeWidth={1}
        />
      ))}
      {bars.map((b, i) => {
        const x = GAP + i * slot + (slot - GAP - barW) / 2;
        const mid = x + barW / 2;
        const top0 = y(b.value);
        const h = TOP + PLOT - top0;
        const inside = h > 26;
        return (
          <g key={b.key}>
            <title>{`${b.label}: ${format(b.value)}`}</title>
            <rect x={x} y={top0} width={barW} height={h} fill={b.color} rx={1.5} />
            {b.hatched ? (
              <rect x={x} y={top0} width={barW} height={h} fill="url(#hatch)" rx={1.5} />
            ) : null}
            {b.low !== undefined && b.high !== undefined ? (
              <g stroke="var(--foreground)" strokeWidth={1} opacity={0.55}>
                <line x1={mid} x2={mid} y1={y(b.high)} y2={y(b.low)} />
                <line x1={mid - 4} x2={mid + 4} y1={y(b.high)} y2={y(b.high)} />
                <line x1={mid - 4} x2={mid + 4} y1={y(b.low)} y2={y(b.low)} />
              </g>
            ) : null}
            <text
              x={mid}
              y={inside ? top0 + h / 2 + 4 : top0 - 5}
              textAnchor="middle"
              fontSize={10.5}
              fontWeight={600}
              fill={inside ? "white" : "var(--foreground)"}
            >
              {format(b.value)}
            </text>
            <text
              x={mid + 4}
              y={TOP + PLOT + 12}
              textAnchor="end"
              fontSize={10.5}
              fill="var(--foreground)"
              transform={`rotate(-45 ${mid + 4} ${TOP + PLOT + 12})`}
            >
              {b.label}
            </text>
          </g>
        );
      })}
      <line
        x1={0}
        x2={width}
        y1={TOP + PLOT}
        y2={TOP + PLOT}
        stroke="var(--foreground)"
        strokeWidth={0.6}
        opacity={0.4}
      />
    </svg>
  );
}
