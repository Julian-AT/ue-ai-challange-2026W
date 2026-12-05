"""Headless matches for the group 187 agent. Not part of the Moodle zip."""

import argparse
import random
import time

import pommerman
from pommerman import agents

from group187.group187_agent import Group187Agent


class TimedAgent(Group187Agent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_dt = 0.0
        self.over_budget = 0

    def act(self, obs, action_space):
        started = time.perf_counter()
        action = super().act(obs, action_space)
        elapsed = time.perf_counter() - started
        if elapsed > self.max_dt:
            self.max_dt = elapsed
        if elapsed > 0.45:
            self.over_budget += 1
        return action


def play(seed):
    random.seed(seed)
    ours = TimedAgent()
    env = pommerman.make(
        "PommeFFACompetition-v0",
        [ours, agents.SimpleAgent()],
        render_mode=None,
    )
    obs, _info = env.reset(seed=seed)
    done = False
    steps = 0
    while not done and steps < 900:
        actions = env.unwrapped.act(obs)
        obs, _rewards, terminated, truncated, _info = env.step(actions)
        done = bool(terminated or truncated)
        steps += 1
    actors = env.unwrapped._agents
    alive = [actor.is_alive for actor in actors]
    if alive[0] and not alive[1]:
        result = "win"
    elif alive[1] and not alive[0]:
        result = "loss"
    else:
        result = "draw"
    summary = {
        "result": result,
        "items": int(actors[0].picked_up_items),
        "opp_items": int(actors[1].picked_up_items),
        "steps": steps,
        "max_dt": ours.max_dt,
        "over_budget": ours.over_budget,
        "alive": alive[0],
    }
    env.close()
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=10)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    rows = []
    started = time.perf_counter()
    for i in range(args.games):
        row = play(args.seed + i)
        rows.append(row)
        print(
            f"game {i + 1}: {row['result']:4} items={row['items']:2} "
            f"opp={row['opp_items']:2} steps={row['steps']:3} "
            f"max_act={row['max_dt'] * 1000:.0f}ms slow={row['over_budget']}"
        )
    elapsed = time.perf_counter() - started
    items = [row["items"] for row in rows]
    wins = sum(row["result"] == "win" for row in rows)
    losses = sum(row["result"] == "loss" for row in rows)
    draws = sum(row["result"] == "draw" for row in rows)
    deaths = sum(not row["alive"] for row in rows)
    print(
        f"mean items={sum(items) / len(items):.1f} min={min(items)} max={max(items)} "
        f"over10={sum(n > 10 for n in items)}/{len(items)} "
        f"W-L-D={wins}-{losses}-{draws} deaths={deaths} "
        f"wall={elapsed:.0f}s"
    )


if __name__ == "__main__":
    main()
