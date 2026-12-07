import { cellKind, type Frame } from "@/lib/board";

const C = 40;

const ITEM: Record<string, { glyph: string; color: string; name: string }> = {
  extraBomb: { glyph: "+1", color: "var(--brand-purple)", name: "Extra bomb" },
  range: { glyph: "R", color: "var(--brand-orange)", name: "Blast range" },
  kick: { glyph: "K", color: "var(--brand-green)", name: "Kick" },
};

export function BoardView({ frame, colors }: { frame: Frame; colors: [string, string] }) {
  const size = frame.board.length * C;
  const seats = frame.agents.map((a, seat) => ({ ...a, seat }));
  const flames = [
    ...new Map(
      [...frame.flames].sort((a, b) => a.life - b.life).map((f) => [`${f.pos[0]}-${f.pos[1]}`, f]),
    ).values(),
  ];
  return (
    <svg
      viewBox={`0 0 ${size} ${size}`}
      className="h-auto w-full rounded-md border border"
      role="img"
      aria-label={`Board at step ${frame.step}`}
    >
      <rect width={size} height={size} fill="var(--brand-blue-light)" />
      {frame.board.flatMap((row, r) =>
        row.map((value, c) => {
          const kind = cellKind(value);
          const x = c * C;
          const y = r * C;
          const key = `${r}-${c}`;
          if (kind === "rigid") {
            return (
              <rect
                key={key}
                x={x}
                y={y}
                width={C}
                height={C}
                fill="var(--foreground)"
                opacity={0.78}
              />
            );
          }
          if (kind === "wood") {
            return (
              <rect
                key={key}
                x={x + 2}
                y={y + 2}
                width={C - 4}
                height={C - 4}
                rx={3}
                fill="hsl(32 45% 68%)"
                stroke="hsl(32 35% 52%)"
              />
            );
          }
          const item = ITEM[kind];
          if (item) {
            return (
              <g key={key}>
                <title>{item.name}</title>
                <circle cx={x + C / 2} cy={y + C / 2} r={11} fill={item.color} opacity={0.9} />
                <text
                  x={x + C / 2}
                  y={y + C / 2 + 4}
                  textAnchor="middle"
                  fontSize={11}
                  fontWeight={600}
                  fill="white"
                >
                  {item.glyph}
                </text>
              </g>
            );
          }
          return null;
        }),
      )}
      {flames.map((f) => (
        <rect
          key={`f${f.pos[0]}-${f.pos[1]}`}
          x={f.pos[1] * C}
          y={f.pos[0] * C}
          width={C}
          height={C}
          fill="var(--brand-orange)"
          opacity={0.35 + 0.2 * f.life}
        />
      ))}
      {frame.bombs.map((b) => (
        <g key={`b${b.pos[0]}-${b.pos[1]}`}>
          <title>{`Bomb of player ${b.owner + 1}: explodes in ${b.life}, range ${b.strength}`}</title>
          <circle
            cx={b.pos[1] * C + C / 2}
            cy={b.pos[0] * C + C / 2}
            r={13}
            fill="hsl(0 0% 12%)"
            stroke={colors[b.owner] ?? "white"}
            strokeWidth={2.5}
          />
          <text
            x={b.pos[1] * C + C / 2}
            y={b.pos[0] * C + C / 2 + 4.5}
            textAnchor="middle"
            fontSize={13}
            fontWeight={600}
            fill="white"
          >
            {b.life}
          </text>
        </g>
      ))}
      {seats.map((a) =>
        a.alive ? (
          <g key={a.seat}>
            <circle
              cx={a.pos[1] * C + C / 2}
              cy={a.pos[0] * C + C / 2}
              r={15}
              fill={colors[a.seat]}
              stroke="var(--background)"
              strokeWidth={2.5}
            />
            <text
              x={a.pos[1] * C + C / 2}
              y={a.pos[0] * C + C / 2 + 5}
              textAnchor="middle"
              fontSize={14}
              fontWeight={700}
              fill="white"
            >
              {a.seat + 1}
            </text>
          </g>
        ) : null,
      )}
    </svg>
  );
}
