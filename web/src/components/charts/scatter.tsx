export interface Point {
  key: string;
  label: string;
  x: number;
  y: number;
  color: string;
}

const W = 760;
const H = 420;
const PAD = { left: 64, right: 24, top: 20, bottom: 52 };
const CHAR = 6.3;
const LINE = 14;

interface Placed {
  x: number;
  y: number;
  w: number;
}

function overlaps(a: Placed, b: Placed): boolean {
  return a.x < b.x + b.w && b.x < a.x + a.w && Math.abs(a.y - b.y) < LINE;
}

function placeLabels(items: { cx: number; cy: number; text: string }[]): Placed[] {
  const placed: Placed[] = [];
  return items.map(({ cx, cy, text }) => {
    const w = text.length * CHAR;
    const right = cx + 9 + w < W - 4;
    const x = right ? cx + 9 : cx - 9 - w;
    for (const dy of [0, -LINE, LINE, -2 * LINE, 2 * LINE, -3 * LINE, 3 * LINE]) {
      const candidate = { x, y: cy + 4 + dy, w };
      if (!placed.some((p) => overlaps(p, candidate))) {
        placed.push(candidate);
        return candidate;
      }
    }
    const fallback = { x, y: cy + 4, w };
    placed.push(fallback);
    return fallback;
  });
}

function ticks(lo: number, hi: number, log: boolean): number[] {
  if (log) {
    const out: number[] = [];
    for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) {
      for (const m of [1, 2, 5]) {
        const v = m * 10 ** e;
        if (v >= lo && v <= hi) out.push(v);
      }
    }
    return out;
  }
  const span = hi - lo;
  const step = 10 ** Math.floor(Math.log10(span / 4));
  const nice = [1, 2, 5, 10].map((m) => m * step).find((s) => span / s <= 6) ?? step * 10;
  const out: number[] = [];
  for (let v = Math.ceil(lo / nice) * nice; v <= hi + 1e-9; v += nice) out.push(v);
  return out;
}

function pareto(points: Point[]): Point[] {
  const sorted = [...points].sort((a, b) => a.x - b.x || b.y - a.y);
  const front: Point[] = [];
  for (const p of sorted) {
    if (front.length === 0 || p.y > front[front.length - 1].y) front.push(p);
  }
  return front;
}

export function Scatter({
  points,
  xLabel,
  yLabel,
  xLog = false,
  quadrant,
  showPareto = true,
  format = (v) => String(v),
}: {
  points: Point[];
  xLabel: string;
  yLabel: string;
  xLog?: boolean;
  quadrant?: { xMax: number; yMin: number };
  showPareto?: boolean;
  format?: (v: number) => string;
}) {
  const xs = points.map((p) => p.x);
  const ys = points.map((p) => p.y);
  const xLo = xLog ? Math.min(...xs) / 1.6 : Math.min(...xs) - 1;
  const xHi = xLog ? Math.max(...xs) * 1.6 : Math.max(...xs) + 1;
  const yPad = (Math.max(...ys) - Math.min(...ys)) * 0.1 || 50;
  const yLo = Math.min(...ys) - yPad;
  const yHi = Math.max(...ys) + yPad;
  const fx = (v: number) =>
    PAD.left +
    ((xLog ? Math.log(v) - Math.log(xLo) : v - xLo) /
      (xLog ? Math.log(xHi) - Math.log(xLo) : xHi - xLo)) *
      (W - PAD.left - PAD.right);
  const fy = (v: number) => PAD.top + (1 - (v - yLo) / (yHi - yLo)) * (H - PAD.top - PAD.bottom);
  const front = showPareto ? pareto(points) : [];
  const labels = placeLabels(points.map((p) => ({ cx: fx(p.x), cy: fy(p.y), text: p.label })));
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={yLabel}>
      {quadrant ? (
        <rect
          x={PAD.left}
          y={PAD.top}
          width={fx(Math.min(quadrant.xMax, xHi)) - PAD.left}
          height={fy(Math.max(quadrant.yMin, yLo)) - PAD.top}
          fill="var(--quadrant)"
        />
      ) : null}
      {ticks(yLo, yHi, false).map((t) => (
        <g key={`y${t}`}>
          <line
            x1={PAD.left}
            x2={W - PAD.right}
            y1={fy(t)}
            y2={fy(t)}
            stroke="var(--grid)"
            strokeDasharray="2 4"
          />
          <text
            x={PAD.left - 8}
            y={fy(t) + 4}
            textAnchor="end"
            fontSize={11}
            fill="var(--muted-foreground)"
          >
            {t}
          </text>
        </g>
      ))}
      {ticks(xLo, xHi, xLog).map((t) => (
        <text
          key={`x${t}`}
          x={fx(t)}
          y={H - PAD.bottom + 18}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted-foreground)"
        >
          {format(t)}
        </text>
      ))}
      <text
        x={(PAD.left + W - PAD.right) / 2}
        y={H - 10}
        textAnchor="middle"
        fontSize={12}
        fontWeight={500}
        fill="var(--foreground)"
      >
        {xLabel}
      </text>
      <text
        x={16}
        y={(PAD.top + H - PAD.bottom) / 2}
        textAnchor="middle"
        fontSize={12}
        fontWeight={500}
        fill="var(--foreground)"
        transform={`rotate(-90 16 ${(PAD.top + H - PAD.bottom) / 2})`}
      >
        {yLabel}
      </text>
      {front.length > 1 ? (
        <polyline
          points={front.map((p) => `${fx(p.x)},${fy(p.y)}`).join(" ")}
          fill="none"
          stroke="var(--foreground)"
          strokeWidth={1.5}
          strokeDasharray="1.5 4"
          strokeLinecap="round"
        />
      ) : null}
      {points.map((p) => (
        <circle
          key={p.key}
          cx={fx(p.x)}
          cy={fy(p.y)}
          r={6}
          fill={p.color}
          stroke="var(--background)"
          strokeWidth={1.5}
        >
          <title>{`${p.label}: ${format(p.x)}, ${p.y.toFixed(0)}`}</title>
        </circle>
      ))}
      {points.map((p, i) => (
        <text
          key={`l${p.key}`}
          x={labels[i].x}
          y={labels[i].y}
          fontSize={11}
          fill="var(--foreground)"
        >
          {p.label}
        </text>
      ))}
    </svg>
  );
}
