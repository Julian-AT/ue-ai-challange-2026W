"""Pack the Python code the browser needs into web/public/py/bundle.zip.

    python -m arena.webbundle

The Pyodide worker unpacks it and runs the same code as the arena: the
course framework, the course agents, our agent and its snapshots, and
`arena.live`. The DQN's weights are converted to numpy here (needs torch).
"""

import zipfile
from pathlib import Path

from learning_agent import net_input

from arena.dqn_numpy import export_weights

ROOT = Path(__file__).resolve().parent.parent
STUDENTS = ROOT / "pommerman_students"
OUT = ROOT / "web" / "public" / "py" / "bundle.zip"
ARENA_FILES = ("__init__.py", "zoo.py", "live.py", "dqn_numpy.py")

# (directory to pack, path inside the zip)
TREES = (
    (STUDENTS / "pommerman", "course/pommerman"),
    (STUDENTS / "student_agents/very_simple_agent/very_simple_agent", "agents/very_simple_agent"),
    (STUDENTS / "student_agents/heuristic_agent/heuristic_agent", "agents/heuristic_agent"),
    (STUDENTS / "student_agents/group187/group187", "g187/group187"),
    (ROOT / "arena/snapshots", "repo/arena/snapshots"),
)


def python_files(tree: Path) -> list[Path]:
    return sorted(p for p in tree.rglob("*.py") if "__pycache__" not in p.parts)


def build(out: Path = OUT) -> list[str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    weights = out.parent / "dqn.npz"
    export_weights(Path(net_input.__file__).parent / "resources" / "model.pt", weights)
    names: list[str] = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for tree, prefix in TREES:
            for path in python_files(tree):
                name = f"{prefix}/{path.relative_to(tree).as_posix()}"
                z.write(path, name)
                names.append(name)
        for name in ARENA_FILES:
            z.write(ROOT / "arena" / name, f"repo/arena/{name}")
            names.append(f"repo/arena/{name}")
        z.write(weights, "repo/arena/dqn.npz")
        names.append("repo/arena/dqn.npz")
    weights.unlink()
    return names


def main() -> None:
    names = build()
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(names)} files)")


if __name__ == "__main__":
    main()
