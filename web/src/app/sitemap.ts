import type { MetadataRoute } from "next";
import { agents, slug } from "@/lib/data";
import { PAGES } from "@/lib/nav";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const pages = PAGES.map((p) => ({
    url: `${SITE_URL}${p.href === "/" ? "" : p.href}`,
    priority: p.href === "/" ? 1 : 0.8,
  }));
  const agentPages = agents
    .map((a) => `${SITE_URL}/agents/${slug(a.spec)}`)
    .filter((url) => !pages.some((p) => p.url === url))
    .map((url) => ({ url, priority: 0.5 }));
  return [...pages, ...agentPages];
}
