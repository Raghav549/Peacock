"""Package already built native binaries and verify on their target host."""
from pathlib import Path
import argparse
import json
import http.client
import tempfile
import zlib
import struct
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
    return subprocess.check_output(command, input=data, env={**os.environ, "PATH": ""}, timeout=360 if "--steps" in command else 90)


sources = {"compiler": ["bootstrap/compiler"], "tour": ["examples/tour"],
           "attention": ["bootstrap/portable/attention", "bootstrap/portable/ध्यानम्"],
           "depth": ["bootstrap/portable/depth", "bootstrap/portable/आलेखम्"],
           "train": ["bootstrap/portable/train", "bootstrap/portable/शिक्षणम्"],
           "render": ["bootstrap/portable/render", "bootstrap/portable/आलेखम्"],
           "modules": ["examples/modules/main", "examples/modules/सहायक"]}
def check_png(data, width, height):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i = 8
    chunks = {}
    while i < len(data):
        n, kind = struct.unpack_from(">I4s", data, i)
        block = data[i+8:i+8+n]
        assert struct.unpack_from(">I", data, i+8+n)[0] == zlib.crc32(kind+block)
        chunks[kind] = block
        i += n+12
    assert i == len(data) and chunks[b"IEND"] == b""
    assert chunks[b"IHDR"] == struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = zlib.decompress(chunks[b"IDAT"])
    stride = width*3+1
    assert len(pixels) == height*stride and not any(pixels[::stride])
    assert len(set(pixels)) > 12
    return lambda x, y: pixels[y*stride+x*3+1:y*stride+x*3+4]


def serve(command):
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          env={**os.environ, "PATH": ""}) as server:
        try:
            port = int(server.stdout.readline().split()[-1])
            client = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            client.request("POST", "/test", "नमस्ते".encode())
            response = client.getresponse()
            assert response.status == 200
            assert response.read().decode() == "PEACOCK सेवक\nmethod: POST\nbody: नमस्ते\n"
            client.close()
            output = server.communicate(timeout=15)[0]
            assert server.returncode == 0 and b"request: POST /test" in output
            return output
        finally:
            if server.poll() is None:
                server.kill()


dimensions = {"scene3d": (320, 200), "spectral_scene": (480, 300), "aurora": (960, 540),
              "colour_spectral": (640, 240), "present": (320, 180)}


def exercise(name, path, bytecode):
    args = [vm]
    if name in ("spiral", "aurora", "spectral_scene", "colour_spectral", "present"):
        args += ["--steps", "1000000000"]
    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory) / "result"
        if name in ("ui_events", "present"):
            args += ["--frames", dest]
            if name == "ui_events":
                args += ["--click", "80,120"]
        elif name in dimensions or name == "ui_builder":
            args += ["--output", dest]
        elif name == "http_server":
            return serve([vm, "--listen", "--run" if bytecode else "--source", path]), []
        args += ["--run" if bytecode else "--source", path]
        output = run(*args, data=b"")
        files = [f.read_bytes() for f in sorted(Path(directory).iterdir())]
        if name in dimensions:
            assert len(files) == (4 if name == "present" else 1)
            samples = [check_png(data, *dimensions[name]) for data in files]
            if name == "present":
                assert len(set(files)) == 4
            if name == "spectral_scene":
                # Reversed camera pitch hides both coloured rings below the terrain.
                red = samples[0](165, 155)
                yellow = samples[0](300, 190)
                assert red[0] > red[1]+50 and yellow[0] > yellow[2]+50, (red, yellow)
            if name == "colour_spectral":
                assert b"650 nm: rgb(255 0 0)" in output and b"6500 K: rgb(255 247 253)" in output
        elif name == "ui_builder":
            assert len(files) == 1 and "आरभ्यताम्" in files[0].decode()
        elif name == "ui_events":
            assert len(files) == 2 and "क्लिक: ०" in files[0].decode() and "क्लिक: १" in files[1].decode()
        elif name == "tensors":
            assert b"max abs difference: 0.0" in output and b"loss: 0.675" in output
        elif name == "vyakarana":
            assert b"s\xc5\xabtra texts: 3983" in output and "रामेन्द्रः" in output.decode()
        elif name == "autonomous_agent":
            assert "1.1.1 वृद्धिरादैच्" in output.decode()
        return output, files


originals = sorted(p.stem for p in Path("examples").glob("*.सूत्र"))
expected = set("""agents aurora autonomous_agent colour_lab colour_spectral gpu hello
historical_math http_server layernorm_demo motion native present scene3d spectral_scene
spiral tensors tour transformer_demo ui_builder ui_events viparyaya vyakarana xor""".split())
assert set(originals) == expected, set(originals) ^ expected
sources.update({name: ["examples/" + name] for name in originals})
for name, files in sources.items():
    source = b"\n".join(Path(f+".सूत्र").read_bytes() for f in files)
    blob = run(vm, "--emit", data=source)
    (base / (name+".pkb")).write_bytes(blob)
    assert run(vm, "--compile-with", base / "compiler.pkb", data=source) == blob
    if name != "compiler":
        if name in originals:
            replay, artifacts = exercise(name, base / (name+".pkb"), True)
            assert (replay, artifacts) == exercise(name, Path(files[0]+".सूत्र").resolve(), False)
            print("Verified", name, flush=True)
        else:
            replay = run(vm, "--run", data=blob)
            assert replay == run(vm, data=source)
        if name == "historical_math":
            assert "चक्रवालम्: 1766319049, 226153980" in replay.decode()
            assert 1766319049**2 - 61 * 226153980**2 == 1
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
    for p in [Path("docs/direct.md"), *sorted(Path("bootstrap/direct").glob("*.सूत्र")), Path("bootstrap/compiler.सूत्र"), Path("tools/direct.sh"), Path("tools/test-standalone.sh"), *sorted(Path("examples/modules").glob("*.सूत्र")), *(Path("examples") / (n + ".सूत्र") for n in originals), Path("LICENSE"), Path("LICENSE.md"), Path("licenses/legacy-project-license.txt"), Path("licenses/README.md"), Path("assets/peacock-coral.png"), Path("assistant/json/LICENSE"), Path("assistant/README.md"), Path("peacock/vyakarana/data/PROVENANCE.md"), *sorted(Path("bootstrap/portable").glob("*.सूत्र")),
              *sorted(Path("editors/vscode").rglob("*"))]:
        if p.is_file() and "node_modules" not in p.parts:
            info = zipfile.ZipInfo(p.as_posix())
            info.create_system = 3
            info.external_attr = (0o100755 if p.suffix == ".sh" else 0o100644) << 16
            z.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
print("Packaged", args.archive)
