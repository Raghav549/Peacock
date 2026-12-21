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
    return subprocess.check_output(command, input=data, env={**os.environ, "PATH": ""}, timeout=240 if "--steps" in command else 60)


sources = {"compiler": ["bootstrap/compiler"], "tour": ["examples/tour"],
           "attention": ["bootstrap/portable/attention", "bootstrap/portable/ध्यानम्"],
           "depth": ["bootstrap/portable/depth", "bootstrap/portable/आलेखम्"],
           "train": ["bootstrap/portable/train", "bootstrap/portable/शिक्षणम्"],
           "render": ["bootstrap/portable/render", "bootstrap/portable/आलेखम्"],
           "modules": ["examples/modules/main", "examples/modules/सहायक"]}
originals = ("spiral", "transformer_demo", "motion", "agents", "gpu", "xor", "layernorm_demo", "hello", "native", "viparyaya", "tour")
sources.update({name: ["examples/" + name] for name in originals})
for name, files in sources.items():
    source = b"\n".join(Path(f+".सूत्र").read_bytes() for f in files)
    blob = run(vm, "--emit", data=source)
    (base / (name+".pkb")).write_bytes(blob)
    assert run(vm, "--compile-with", base / "compiler.pkb", data=source) == blob
    if name != "compiler":
        budget = ["--steps", "1000000000"] if name == "spiral" else []
        replay = run(vm, *budget, "--run", data=blob)
        assert replay == run(vm, *budget, data=source)
        if name == "spiral":
            assert b"epochs: 250" in replay and b"accuracy: 1.0" in replay
        if name == "transformer_demo":
            assert b"params: 976" in replay
        if name == "modules":
            assert replay == run(vm, "examples/modules/main.सूत्र", data=b"")
        if name in originals:
            assert run(vm, "सङ्कलय", files[0]+".सूत्र", data=b"") == blob
server = host / ("peacock-mcp" + suffix)
if not args.cross:
    bad = 'कार्य मुख्य() {\n    मुद्रय("test") // comment\n}\n'
    formatted = run(vm, "प्रारूपय", data=bad.encode())
    assert formatted == bad.encode() and formatted == run(vm, "--format", data=formatted)
    fixed = run(assist, "fix", data=bad.encode()).decode()
    assert fixed == bad.replace(') //', '); //')
    assert run(vm, "--emit", data=fixed.encode()).startswith(b"PKB")
    assert run(assist, "suggest", data="मुद्र".encode()).decode().startswith("मुद्र")
    assert run(assist, "neural", data="कार्य मुख".encode()).decode().strip() == "कार्य मुख्य() -> एकक {"
    calls = [("initialize", {}), ("tools/list", {})] + [
        ("tools/call", {"name": tool, "arguments": {"source": text}})
        for tool, text in [("fix", bad), ("check", bad), ("suggest", "मुद्र"), ("check", fixed), ("neural", "कार्य मुख")]]
    messages = "".join(json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p))+"\n"
                       for i, (m, p) in enumerate(calls))
    # No external Node, Python, compiler or shell available to this process.
    replies = [json.loads(line)["result"] for line in run(server, data=messages.encode()).splitlines()]
    assert len(replies[1]["tools"]) == 4 and replies[3]["isError"]
    assert replies[2]["content"][0]["text"] == fixed
    assert replies[4]["content"][0]["text"].startswith("मुद्र")
    assert not replies[5].get("isError")
    assert replies[6]["content"][0]["text"].strip() == "कार्य मुख्य() -> एकक {"
    malformed = b'{bad}\n{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
    ping = b'{"jsonrpc":"2.0","id":"ok","method":"ping"}\n'
    recovered = [json.loads(x) for x in run(server,data=malformed+ping).splitlines()]
    assert len(recovered)==2 and recovered[0]["error"]["code"]==-32700 and recovered[1]["id"]=="ok"
with zipfile.ZipFile(args.archive, "w", zipfile.ZIP_DEFLATED) as z:
    for file in sorted(base.iterdir()):
        if file.name not in ("peacockvm", "peacockvm.exe", "peacock-assist", "peacock-assist.exe",
                             "peacock-mcp","peacock-mcp.exe") and file.suffix != ".pkb":
            continue
        info = zipfile.ZipInfo(file.name)
        info.create_system = 3
        info.external_attr = (0o100755 if file.name.startswith("peacock") else 0o100644) << 16
        z.writestr(info, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    for p in [*Path("examples/modules").glob("*.सूत्र"), *(Path("examples") / (n + ".सूत्र") for n in originals), Path("LICENSE"), Path("assistant/json/LICENSE"), Path("assistant/README.md"), *Path("bootstrap/portable").glob("*.सूत्र"),
              *Path("editors/vscode").rglob("*")]:
        if p.is_file() and "node_modules" not in p.parts:
            z.write(p)
print("Packaged", args.archive)
