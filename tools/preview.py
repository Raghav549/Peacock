"""Resolve the native release tag from project metadata and record build evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))
VERSION = PROJECT["project"]["version"]
PREVIEW = PROJECT["tool"]["peacock"].get("preview", 0)
# preview = 0 is the stable v<version> tag; positive values retain the
# established v<version>-preview.<n> convention for candidate releases.
TAG = f"v{VERSION}" if PREVIEW == 0 else f"v{VERSION}-preview.{PREVIEW}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--compiler")
    args = parser.parse_args()
    if not args.archive:
        print(TAG)
        return
    with zipfile.ZipFile(args.archive) as archive:
        members = {name: hashlib.sha256(archive.read(name)).hexdigest()
                   for name in sorted(archive.namelist())}
    manifest = {
        "tag": TAG,
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "compiler": subprocess.check_output([args.compiler, "--version"], text=True).splitlines()[0],
        "archive": args.archive.name,
        "sha256": hashlib.sha256(args.archive.read_bytes()).hexdigest(),
        "members_sha256": members,
    }
    args.archive.with_suffix(".json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    main()
