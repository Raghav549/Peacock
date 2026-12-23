"""Build the reference CLI archive used by the in-browser playground."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def build(root: Path, target: Path) -> None:
    # Fixed timestamps and sorted source paths keep repeat builds comparable.
    files = [p for p in (root / "peacock").rglob("*")
             if p.is_file() and p.suffix in {".py", ".json", ".c", ".h"}]
    files += [root / "LICENSE", root / "licenses/legacy-project-license.txt",
              root / "peacock/vyakarana/data/PROVENANCE.md"]
    with ZipFile(target, "w") as archive:
        for path in sorted(files):
            info = ZipInfo(path.relative_to(root).as_posix())
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_text(encoding="utf-8").encode("utf-8"))


if __name__ == "__main__":
    checkout = Path(__file__).resolve().parents[1]
    build(checkout, checkout / "docs/playground/peacock-pkg.zip")
