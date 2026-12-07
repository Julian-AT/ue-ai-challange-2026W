"""Build the Moodle upload: dist/group187.zip plus dist/description.txt.

The zip holds the whole group187 folder (setup.py and the package), as the
manual requires, without caches or build metadata. The description and the
paper go into that folder too, next to setup.py, so the zip stands on its own.
"""

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
AGENT_DIR = ROOT / "pommerman_students/student_agents/group187"
DESCRIPTION = ROOT / "docs/submission/description.txt"
PAPER = ROOT / "paper/main.pdf"
DIST = ROOT / "dist"
LIMIT_BYTES = 20 * 2**20
EXCLUDED_PARTS = {"__pycache__", "group187.egg-info", ".DS_Store"}


def build(dist: Path = DIST, paper: Path = PAPER) -> Path:
    for required in (DESCRIPTION, paper):
        if not required.is_file():
            sys.exit(f"missing {required}")
    dist.mkdir(exist_ok=True)
    archive = dist / "group187.zip"
    folder = Path(AGENT_DIR.name)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(AGENT_DIR.rglob("*")):
            relative = path.relative_to(AGENT_DIR.parent)
            if path.is_file() and not EXCLUDED_PARTS & set(relative.parts):
                zf.write(path, relative)
        zf.write(DESCRIPTION, folder / "description.txt")
        zf.write(paper, folder / "paper.pdf")
    shutil.copy(DESCRIPTION, dist / "description.txt")
    size = archive.stat().st_size + DESCRIPTION.stat().st_size
    if size > LIMIT_BYTES:
        sys.exit(f"upload is {size / 2**20:.1f} MB, Moodle limit is 20 MB")
    return archive


def main() -> None:
    archive = build()
    with zipfile.ZipFile(archive) as zf:
        for name in zf.namelist():
            print(name)
    print(f"{archive} {archive.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
