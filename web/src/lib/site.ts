import type { Metadata } from "next";

export const SITE_URL = "https://bench.julianschmidt.cv";
export const SITE_NAME = "G187 Arena";
export const SITE_TITLE = "G187 Arena: Pommerman agents, measured";
export const SITE_DESCRIPTION =
  "An open benchmark of Pommerman agents: ratings from a 14,400-game round robin, head-to-head " +
  "results, every experiment behind our JKU AI Challenge agent, replays and a live arena that " +
  "runs the agents in your browser.";
export const REPO_URL = "https://github.com/Julian-AT/ue-ai-challange-2026W";
/** Brand purple; Discord and mobile browsers use it as the accent of shared links. */
export const THEME_COLOR = "#8842fd";
export const OG_IMAGE = {
  url: "/og.png",
  width: 1200,
  height: 630,
  alt: "G187 Arena: Pommerman agents, measured. Arena rating, loss rate and move time per agent.",
};

/** Title, description, canonical URL and social cards for one page. */
export function pageMetadata(title: string, description: string, path: string): Metadata {
  const full = path === "/" ? SITE_TITLE : `${title} · ${SITE_NAME}`;
  return {
    title: full,
    description,
    alternates: { canonical: path },
    openGraph: {
      type: "website",
      siteName: SITE_NAME,
      locale: "en_US",
      url: path,
      title: full,
      description,
      images: [OG_IMAGE],
    },
    twitter: { card: "summary_large_image", title: full, description, images: [OG_IMAGE.url] },
  };
}
