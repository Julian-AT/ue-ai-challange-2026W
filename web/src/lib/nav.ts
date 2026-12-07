export const NAV = [
  { href: "/leaderboard", label: "Leaderboard" },
  { href: "/head-to-head", label: "Head to head" },
  { href: "/experiments", label: "Experiments" },
  { href: "/arena", label: "Arena" },
  { href: "/agents/snap-s8", label: "Our agent" },
  { href: "/about", label: "About" },
] as const;

export const PAGES = [{ href: "/", label: "Home" }, ...NAV];
