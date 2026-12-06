const SCALE = 2;

/** Render a chart's SVG on a white canvas and save it as a PNG file. */
export async function downloadSvgAsPng(svg: SVGSVGElement, filename: string): Promise<void> {
  const { width, height } = svg.getBoundingClientRect();
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  clone.setAttribute("width", String(width));
  clone.setAttribute("height", String(height));
  inlineColors(svg, clone);
  const blob = new Blob([new XMLSerializer().serializeToString(clone)], {
    type: "image/svg+xml;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = width * SCALE;
    canvas.height = height * SCALE;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = getComputedStyle(document.body).backgroundColor;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.scale(SCALE, SCALE);
    ctx.drawImage(image, 0, 0, width, height);
    const link = document.createElement("a");
    link.download = filename;
    link.href = canvas.toDataURL("image/png");
    link.click();
  } finally {
    URL.revokeObjectURL(url);
  }
}

/** CSS variables do not survive serialization, so copy the computed paint onto the clone. */
function inlineColors(source: SVGSVGElement, target: SVGSVGElement): void {
  const from = source.querySelectorAll<SVGElement>("*");
  const to = target.querySelectorAll<SVGElement>("*");
  from.forEach((el, i) => {
    const style = getComputedStyle(el);
    const copy = to[i];
    if (!copy) return;
    copy.setAttribute("fill", style.fill);
    copy.setAttribute("stroke", style.stroke);
    copy.setAttribute("font-family", style.fontFamily);
  });
}
