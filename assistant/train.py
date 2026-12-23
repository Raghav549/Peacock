"""Fit a line unigram and conditional next-line frequency model from tracked sources."""
from collections import Counter
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def fit(paths):
    counts = Counter()
    for path in paths:
        previous = ""
        for raw in path.read_text(encoding="utf8").splitlines():
            line = raw.strip()
            if not line or line.startswith(("//", "/*", "*")):
                continue
            if len(line.encode()) <= 384 and line not in ("}", "};"):
                counts["", line] += 1
                if previous:
                    counts[previous, line] += 1
            previous = line if len(line.encode()) <= 384 else ""
    return counts


if __name__ == "__main__":
    paths = subprocess.check_output(["git", "ls-files", "-z", "*.सूत्र"], cwd=ROOT)
    files = [ROOT / p for p in paths.decode().split("\0") if p and "/invalid/" not in p]
    # Generated sources (marked "do not edit") hold data tables, not code worth suggesting.
    files = [f for f in files if "मा सम्पादयत" not in f.read_text(encoding="utf8").partition("\n")[0]]
    model = fit(files)
    def quote(s):
        return json.dumps(s, ensure_ascii=False).replace("?", "\\?")
    data = "".join("{" + quote(prev) + "," + quote(line) + "," + str(n) + "},\n"
                   for (prev, line), n in sorted(model.items()))
    (ROOT / "assistant/model.inc").write_bytes(data.encode())
    print(f"{len(files)} files, {len(model)} frequency entries")
