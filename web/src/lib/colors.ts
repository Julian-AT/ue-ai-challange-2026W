const PALETTE: Record<string, string> = {
  statue: "hsl(0 0% 62%)",
  random: "hsl(0 0% 78%)",
  vsa: "hsl(38 100% 50%)",
  simple: "hsl(19.8 100% 60.2%)",
  mcts: "hsl(350 80% 55%)",
  dqn: "hsl(190 80% 45%)",
  frankfurt: "hsl(0 0% 12%)",
  "snap:s1": "hsl(213 100% 72%)",
  "snap:s3": "hsl(213 100% 60%)",
  "snap:s4": "hsl(230 85% 58%)",
  "snap:s5": "hsl(250 90% 62%)",
  "snap:s6": "hsl(262 80% 52%)",
  "snap:s7": "hsl(262.46 97.91% 62.55%)",
};

export function agentColor(spec: string): string {
  return PALETTE[spec] ?? "hsl(145 63% 42%)";
}
