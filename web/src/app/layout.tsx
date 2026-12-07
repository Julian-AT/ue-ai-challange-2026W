import type { Metadata } from "next";
import localFont from "next/font/local";
import { SiteFooter } from "@/components/site/footer";
import { SiteHeader } from "@/components/site/header";
import { TooltipProvider } from "@/components/ui/tooltip";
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
  title: "G187 Arena: Pommerman agents, measured",
  description: "Ratings, head-to-head results, experiments and a live board for Pommerman agents.",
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
        <TooltipProvider delayDuration={100}>
          <SiteHeader />
          <main className="min-h-screen pt-24">{children}</main>
          <SiteFooter />
        </TooltipProvider>
      </body>
    </html>
  );
}
