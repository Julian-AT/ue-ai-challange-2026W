export interface Point {
  x: number;
  y: number;
}

/** Points no other point beats on both axes, for "lower x and higher y are better". */
export function paretoFront<T extends Point>(points: T[]): T[] {
  const sorted = [...points].sort((a, b) => a.x - b.x || b.y - a.y);
  const front: T[] = [];
  for (const p of sorted) {
    const best = front.at(-1);
    if (!best || p.y > best.y) front.push(p);
  }
  return front;
}
