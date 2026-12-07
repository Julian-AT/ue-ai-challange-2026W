const PALETTE: Record<string, string> = {
  "snap:s8": "hsl(262.46 97.91% 62.55%)",
  "snap:s7": "hsl(262 70% 76%)",
  "snap:s6": "hsl(309.33 63.38% 27.84%)",
  "snap:s5": "hsl(261.54 98.2% 54.9%)",
  "snap:s4": "hsl(222 89% 55%)",
  "snap:s3": "hsl(207 90% 54%)",
  "snap:s1": "hsl(199 89% 70%)",
  frankfurt: "hsl(0 0% 9%)",
  eisenach: "hsl(0 0% 38%)",
  hakozaki: "hsl(172.89 100% 14.9%)",
  jasek: "hsl(307.16 100% 13.14%)",
  mcts: "hsl(349 79% 56%)",
  simple: "hsl(19.8 100% 60.2%)",
  dqn: "hsl(187 85% 43%)",
  vsa: "hsl(39 100% 50%)",
  statue: "hsl(0 0% 64%)",
  random: "hsl(0 0% 80%)",
};

export function agentColor(spec: string): string {
  return PALETTE[spec.split("@")[0]] ?? "hsl(142 60% 45%)";
}
