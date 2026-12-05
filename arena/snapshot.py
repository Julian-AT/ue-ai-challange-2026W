"""Freeze the current agent package as a regression opponent `snap:<tag>`.

    python -m arena.snapshot s1

The package must use relative imports, since the copy is imported as
`g187_<tag>` instead of `group187`.
"""

import argparse
import shutil
from pathlib import Path

from arena.zoo import SNAPSHOT_DIR

PACKAGE = Path(__file__).parent.parent / "pommerman_students/student_agents/group187/group187"


def snapshot(tag: str) -> Path:
    if not tag.isidentifier():
        raise ValueError(f"tag must be a Python identifier, got {tag!r}")
    target = SNAPSHOT_DIR / tag / f"g187_{tag}"
    if target.exists():
        raise FileExistsError(f"{target} exists, pick a new tag")
    shutil.copytree(PACKAGE, target, ignore=shutil.ignore_patterns("__pycache__"))
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    print(f"snapshot written to {snapshot(parser.parse_args().tag)}")


if __name__ == "__main__":
    main()
