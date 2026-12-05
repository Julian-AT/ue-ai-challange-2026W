"""Build the Moodle upload: dist/group187.zip plus dist/description.txt.

The zip holds the whole group187 folder (setup.py and the package), as the
manual requires, without caches or build metadata.
"""

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
AGENT_DIR = ROOT / "pommerman_students/student_agents/group187"
DESCRIPTION = ROOT / "docs/submission/description.txt"
DIST = ROOT / "dist"
LIMIT_BYTES = 20 * 2**20
EXCLUDED_PARTS = {"__pycache__", "group187.egg-info", ".DS_Store"}


def build() -> Path:
    if not DESCRIPTION.is_file():
        sys.exit(f"missing {DESCRIPTION.relative_to(ROOT)}")
    DIST.mkdir(exist_ok=True)
    archive = DIST / "group187.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(AGENT_DIR.rglob("*")):
            relative = path.relative_to(AGENT_DIR.parent)
            if path.is_file() and not EXCLUDED_PARTS & set(relative.parts):
                zf.write(path, relative)
    shutil.copy(DESCRIPTION, DIST / "description.txt")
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
