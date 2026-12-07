/** The end of a bar that is rounded: the top of a column, or the outer end of a row. */
export type BarEnd = "top" | "right" | "left";

/** artificialanalysis.ai rounds the two outer corners of every bar with 4 px arcs. */
export const BAR_RADIUS = 4;

/**
 * SVG path of a bar with its outer corners rounded, as Recharts draws `radius={[4, 4, 0, 0]}`.
 * The radius shrinks for bars too thin or too short to hold it.
 */
export function barPath(
  x: number,
  y: number,
  width: number,
  height: number,
  end: BarEnd,
  radius = BAR_RADIUS,
): string {
  if (width <= 0 || height <= 0) return "";
  if (end === "top") {
    const r = Math.min(radius, width / 2, height);
    return [
      `M${x},${y + height}`,
      `L${x},${y + r}`,
      `A${r},${r},0,0,1,${x + r},${y}`,
      `L${x + width - r},${y}`,
      `A${r},${r},0,0,1,${x + width},${y + r}`,
      `L${x + width},${y + height}`,
      "Z",
    ].join("");
  }
  const r = Math.min(radius, height / 2, width);
  if (end === "right") {
    return [
      `M${x},${y}`,
      `L${x + width - r},${y}`,
      `A${r},${r},0,0,1,${x + width},${y + r}`,
      `L${x + width},${y + height - r}`,
      `A${r},${r},0,0,1,${x + width - r},${y + height}`,
      `L${x},${y + height}`,
      "Z",
    ].join("");
  }
  return [
    `M${x + width},${y}`,
    `L${x + width},${y + height}`,
    `L${x + r},${y + height}`,
    `A${r},${r},0,0,1,${x},${y + height - r}`,
    `L${x},${y + r}`,
    `A${r},${r},0,0,1,${x + r},${y}`,
    "Z",
  ].join("");
}
