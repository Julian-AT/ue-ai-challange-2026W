"""The paper's numbers and tables, from the same data as the web UI.

`arena.export` calls `write_all`; the paper only reads `paper/generated/`.
A number without data renders as \\NotAvailable, never as 0.
"""

import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "generated"
DIGITS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
MISSING = r"\NotAvailable{}"
HEAD_TO_HEAD = ("snap:s7", "snap:s8", "hakozaki", "jasek")


def key(text: str) -> str:
    """A TeX macro name part: letters only, digits spelled out."""
    words = re.split(r"[^A-Za-z0-9]+", text)
    out = []
    for w in words:
        w = re.sub(r"\d", lambda m: DIGITS[int(m.group())], w)
        out.append(w[:1].upper() + w[1:])
    return "".join(out)


def escape(text: str) -> str:
    return re.sub(r"([&%$#_{}])", r"\\\1", text)


def pct(value: float | None, digits: int = 1) -> str:
    return MISSING if value is None else f"{value * 100:.{digits}f}\\%"


def number(value: float | None, digits: int = 0) -> str:
    return MISSING if value is None else f"{value:,.{digits}f}".replace(",", "{,}")


def macro(name: str, value: str) -> str:
    return f"\\newcommand{{\\{name}}}{{{value}}}\n"


def numbers(
    agents: list[dict[str, Any]], matrix: dict[str, Any], games: int, replayed: int = 0
) -> str:
    out = [macro("MatrixGames", number(games)), macro("MatrixReplayedGames", number(replayed))]
    for a in agents:
        k = key(a["spec"])
        has = a["games"] > 0
        low, high = a["ratingCi"]
        out += [
            macro(f"Rating{k}", number(a["rating"])),
            macro(f"RatingLow{k}", number(low)),
            macro(f"RatingHigh{k}", number(high)),
            macro(f"Win{k}", pct(a["win"] if has else None)),
            macro(f"Loss{k}", pct(a["loss"] if has else None)),
            macro(f"Items{k}", number(a["items"] if has else None, 1)),
            macro(f"MoveMs{k}", number(a["medianP99MoveMs"] if has else None, 1)),
            macro(f"MaxMoveMs{k}", number(a["maxMoveMs"] if has else None, 1)),
        ]
    specs = matrix["agents"]
    for i, a in enumerate(specs):
        for j, b in enumerate(specs):
            cell = matrix["cells"][i][j]
            if i == j or a not in HEAD_TO_HEAD:
                continue
            seen = cell if cell is not None and cell["games"] > 0 else None
            name = f"{key(a)}Vs{key(b)}"
            out += [
                macro(f"{name}Win", pct(seen["win"] if seen else None)),
                macro(f"{name}Loss", pct(seen["loss"] if seen else None)),
                macro(f"{name}Draw", pct(1 - seen["win"] - seen["loss"] if seen else None)),
                macro(f"{name}Games", number(seen["games"] if seen else None)),
            ]
    return "".join(out)


def leaderboard(agents: list[dict[str, Any]]) -> str:
    rows = sorted(
        (a for a in agents if a["rating"] is not None and a["games"] > 0),
        key=lambda a: -a["rating"],
    )
    lines = [
        r"\begin{tabular}{lrrrrrrr}",
        r"\toprule",
        r"Agent & Rating & 95\% interval & Won & Lost & Drawn & Items & p99 ms \\",
        r"\midrule",
    ]
    for a in rows:
        low, high = a["ratingCi"]
        lines.append(
            f"{escape(a['name'])} & {number(a['rating'])} & {number(low)} to {number(high)} & "
            f"{pct(a['win'])} & {pct(a['loss'])} & {pct(a['draw'])} & {number(a['items'], 1)} & "
            f"{number(a['medianP99MoveMs'], 1)} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def rating_plot(agents: list[dict[str, Any]]) -> str:
    """Plot coordinates for the rating figure: rating with its 95% interval as
    asymmetric error bars, best agent on top, our versions as a separate series."""
    rows = sorted(
        (a for a in agents if a["rating"] is not None and a["games"] > 0),
        key=lambda a: a["rating"],
    )
    ours, others = [], []
    for y, a in enumerate(rows, start=1):
        low, high = a["ratingCi"]
        rating = a["rating"]
        point = f"({rating:.0f},{y}) += ({high - rating:.0f},0) -= ({rating - low:.0f},0)"
        (ours if a["spec"].startswith("snap:") else others).append(point)
    labels = ",".join("{" + escape(a["name"]) + "}" for a in rows)
    return (
        f"\\newcommand{{\\RatingPlotOurs}}{{{' '.join(ours)}}}\n"
        f"\\newcommand{{\\RatingPlotOthers}}{{{' '.join(others)}}}\n"
        f"\\newcommand{{\\RatingPlotLabels}}{{{labels}}}\n"
        f"\\newcommand{{\\RatingPlotCount}}{{{len(rows)}}}\n"
    )


def experiment_table(e: dict[str, Any], names: dict[str, str]) -> str:
    lines = [
        r"\begin{tabular}{llrrrr}",
        r"\toprule",
        r"Variant & Opponent & Games & Won & Lost & Items \\",
        r"\midrule",
    ]
    for r in e["rows"]:
        lines.append(
            f"{escape(r['variant'])} & {escape(names.get(r['opponent']) or r['opponent'])} & "
            f"{number(r['games'])} & {pct(r['win'])} & {pct(r['loss'])} & "
            f"{number(r['items'], 1)} \\\\"
        )
    if not e["rows"]:
        lines.append(r"\multicolumn{6}{c}{\NotAvailable{}} \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def write_all(
    agents: list[dict[str, Any]],
    matrix: dict[str, Any],
    experiments: list[dict[str, Any]],
    games: int,
    out: Path = OUT,
    replayed: int = 0,
) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers.tex").write_text(numbers(agents, matrix, games, replayed))
    (out / "leaderboard.tex").write_text(leaderboard(agents))
    (out / "rating-plot.tex").write_text(rating_plot(agents))
    names = {a["spec"]: a["name"] for a in agents}
    for e in experiments:
        (out / f"exp-{e['id']}.tex").write_text(experiment_table(e, names))
