"""Package already built native binaries and verify on their target host."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import zipfile

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument("archive", type=Path)
parser.add_argument("--cross", action="store_true", help="use Windows host for PKB generation only")
args = parser.parse_args()
base = args.directory.resolve()
host = Path("build/dist8/x86_64-windows-gnu").resolve() if args.cross else base
suffix = ".exe" if os.name == "nt" else ""
vm = host / ("peacockvm" + suffix)
assist = host / ("peacock-assist" + suffix)


def run(*command, data):
    return subprocess.check_output(command, input=data, env={**os.environ, "PATH": ""}, timeout=60)


sources = {"compiler": ["bootstrap/compiler"], "tour": ["examples/tour"],
           "train": ["bootstrap/portable/train", "bootstrap/portable/शिक्षणम्"],
           "render": ["bootstrap/portable/render", "bootstrap/portable/आलेखम्"],
           "modules": ["examples/modules/main", "examples/modules/सहायक"]}
for name, files in sources.items():
    source = b"\n".join(Path(f+".सूत्र").read_bytes() for f in files)
    blob = run(vm, "--emit", data=source)
    (base / (name+".pkb")).write_bytes(blob)
    assert run(vm, "--compile-with", base / "compiler.pkb", data=source) == blob
    if name != "compiler":
        assert run(vm, "--run", data=blob) == run(vm, data=source)
(base / "mcp.mjs").write_bytes(Path("assistant/mcp.mjs").read_bytes())
if not args.cross:
    bad = 'कार्य मुख्य() {\n    मुद्रय("test") // comment\n}\n'
    fixed = run(assist, "fix", data=bad.encode()).decode()
    assert fixed == bad.replace(') //', '); //')
    assert run(vm, "--emit", data=fixed.encode()).startswith(b"PKB")
    assert run(assist, "suggest", data="मुद्र".encode()).decode().startswith("मुद्र")
    calls = [("initialize", {}), ("tools/list", {})] + [
        ("tools/call", {"name": tool, "arguments": {"source": text}})
        for tool, text in [("fix", bad), ("check", bad), ("suggest", "मुद्र"), ("check", fixed)]]
    messages = "".join(json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p))+"\n"
                       for i, (m, p) in enumerate(calls))
    replies = [json.loads(line)["result"] for line in subprocess.check_output(
        ["node", base/"mcp.mjs"], input=messages.encode(), timeout=30).splitlines()]
    assert len(replies[1]["tools"]) == 3 and replies[3]["isError"]
    assert replies[2]["content"][0]["text"] == fixed
    assert replies[4]["content"][0]["text"].startswith("मुद्र")
    assert not replies[5].get("isError")
with zipfile.ZipFile(args.archive, "w", zipfile.ZIP_DEFLATED) as z:
    for file in sorted(base.iterdir()):
        if file.name not in ("peacockvm", "peacockvm.exe", "peacock-assist", "peacock-assist.exe",
                             "mcp.mjs") and file.suffix != ".pkb":
            continue
        info = zipfile.ZipInfo(file.name)
        info.create_system = 3
        info.external_attr = (0o100755 if file.name.startswith("peacock") else 0o100644) << 16
        z.writestr(info, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    for p in [Path("LICENSE"), Path("assistant/README.md"), *Path("bootstrap/portable").glob("*.सूत्र"),
              *Path("editors/vscode").rglob("*")]:
        if p.is_file() and "node_modules" not in p.parts:
            z.write(p)
print("Packaged", args.archive)
