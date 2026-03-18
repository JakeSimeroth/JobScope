"""Pull latest LaTeX templates from an Overleaf git repository.

Clones (or pulls) the Overleaf project into a temporary directory, then
copies all .tex files into the project's templates/ folder.

Requires OVERLEAF_GIT_URL to be set in .env or the environment.

Usage:
    python scripts/import_overleaf.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Ensure project root is on sys.path so `src` is importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import settings


def import_overleaf() -> None:
    """Clone the Overleaf repo and copy .tex files to templates/."""
    git_url = settings.overleaf_git_url
    if not git_url:
        print("ERROR: OVERLEAF_GIT_URL is not set. Add it to .env or export it.")
        sys.exit(1)

    templates_dir = settings.templates_dir
    templates_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        print(f"Cloning {git_url} ...")

        result = subprocess.run(
            ["git", "clone", "--depth", "1", git_url, str(tmp_path / "overleaf")],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"ERROR: git clone failed:\n{result.stderr}")
            sys.exit(1)

        repo_path = tmp_path / "overleaf"
        tex_files = list(repo_path.rglob("*.tex"))

        if not tex_files:
            print("No .tex files found in the Overleaf repository.")
            return

        updated: list[str] = []
        for tex_file in tex_files:
            dest = templates_dir / tex_file.name
            shutil.copy2(tex_file, dest)
            updated.append(tex_file.name)
            print(f"  Copied: {tex_file.name}")

        print(f"\nImport complete: {len(updated)} template(s) updated.")


if __name__ == "__main__":
    import_overleaf()
