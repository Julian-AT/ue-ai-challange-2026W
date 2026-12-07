import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { SiteFooter } from "@/components/site/footer";
import { SiteHeader } from "@/components/site/header";
import { TooltipProvider } from "@/components/ui/tooltip";
import {
  pageMetadata,
  REPO_URL,
  SITE_DESCRIPTION,
  SITE_NAME,
  SITE_TITLE,
  SITE_URL,
  THEME_COLOR,
} from "@/lib/site";
import "./globals.css";

const suisse = localFont({
  variable: "--font-suisse",
  src: [
    { path: "../fonts/SuisseIntl-Light.woff2", weight: "300" },
    { path: "../fonts/SuisseIntl-Regular.woff2", weight: "400" },
    { path: "../fonts/SuisseIntl-Medium.woff2", weight: "500" },
  ],
});

const victor = localFont({
  variable: "--font-victor",
  src: [
    { path: "../fonts/VictorSerifBasic-Medium.woff2", weight: "500" },
    { path: "../fonts/VictorSerifBasic-Semibold.woff2", weight: "600" },
  ],
});

export const metadata: Metadata = {
  ...pageMetadata(SITE_TITLE, SITE_DESCRIPTION, "/"),
  metadataBase: new URL(SITE_URL),
  applicationName: SITE_NAME,
  keywords: [
    "Pommerman",
    "game AI",
    "search agent",
    "alpha-beta search",
    "benchmark",
    "leaderboard",
    "Bradley-Terry rating",
    "NeurIPS Pommerman",
    "JKU AI Challenge",
    "Johannes Kepler University Linz",
  ],
  authors: [{ name: "Group 187", url: REPO_URL }],
  creator: "Group 187",
  publisher: "Group 187",
  category: "technology",
  robots: {
    index: true,
    follow: true,
    googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1 },
  },
  formatDetection: { telephone: false, email: false, address: false },
  appleWebApp: { title: SITE_NAME, statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  themeColor: THEME_COLOR,
  colorScheme: "light dark",
  width: "device-width",
  initialScale: 1,
};

const STRUCTURED_DATA = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: SITE_NAME,
      description: SITE_DESCRIPTION,
      inLanguage: "en",
    },
    {
      "@type": "SoftwareSourceCode",
      name: "Group 187 Pommerman agent and arena",
      codeRepository: REPO_URL,
      programmingLanguage: ["Python", "TypeScript"],
      description:
        "A search agent for two-player Pommerman and the arena that measures it, built for the JKU AI Challenge.",
    },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      data-scroll-behavior="smooth"
      className={`${suisse.variable} ${victor.variable}`}
      suppressHydrationWarning
    >
      <body className="relative min-h-screen overscroll-y-none antialiased">
        <script
          type="application/ld+json"
          // biome-ignore lint/security/noDangerouslySetInnerHtml: JSON-LD must be inline; the content is a static object.
          dangerouslySetInnerHTML={{ __html: JSON.stringify(STRUCTURED_DATA) }}
        />
        <TooltipProvider delayDuration={100}>
          <SiteHeader />
          <main className="min-h-screen pt-24">{children}</main>
          <SiteFooter />
        </TooltipProvider>
      </body>
    </html>
  );
}
