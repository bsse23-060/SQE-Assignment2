"""Package source, plans and current evidence; exclude private settings and venv.

Review redaction before sharing an archive containing genuine execution evidence.
"""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    destination = ROOT / "dist/Edenrobe_SQE_Assignment_2.zip"
    destination.parent.mkdir(exist_ok=True)
    files = []
    for folder in ("src", "tests", "tools", "docs", "reports", "data", "artifacts"):
        for path in (ROOT / folder).rglob("*"):
            relative = path.relative_to(ROOT)
            if path.is_file() and not any(part.startswith(".") or part in {"__pycache__"} or part.endswith(".egg-info") for part in relative.parts):
                files.append(path)
    files += list((ROOT / "config").glob("*.example.*"))
    files += [ROOT / name for name in ("README.md", "pyproject.toml", "requirements.txt", "requirements-lock.txt", "run_all_tests.ps1", ".gitignore")]
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            archive.write(path, path.relative_to(ROOT).as_posix())
    print(f"Packaged {len(set(files))} files: {destination}")
    print("Private settings/fixtures, credentials, browser profiles and .venv are excluded; review any genuine evidence before sharing.")


if __name__ == "__main__":
    main()
