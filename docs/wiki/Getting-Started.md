# Getting Started

Use the [FAQ](FAQ.md) to choose a toolchain. The standalone [सङ्कलक compiler](../sankalak.md) rebuilds from a checked-in native seed and resolves the expanded 1,153-command catalog natively. Its current verified native-execution target is Linux x86-64; Linux AArch64 has cross-build/header evidence only, and other platforms remain outside the verified execution profile. Native registry evaluation remains Python-authoritative, with byte-for-byte `dump-json` parity coverage.

Use `python -m peacock version` from the checkout to distinguish the 0.16.0 toolchain from language 0.4.

For the native subset check the [releases](https://github.com/Raghav549/Peacock/releases) for an archive matching your OS; verify its checksum before extraction. Alternatively, follow [the seed build](../../bootstrap/README.md). Run only trusted code. The Python prerequisites below cover the full reference CLI.

[Home](Home.md) · [Tutorials](Tutorials.md) · [CLI Reference](CLI-Reference.md)

## Reference requirements

- **Python 3.11+** (CPython; no third-party packages needed)
- A POSIX shell (Linux, macOS, WSL) — `bin/peacock.cmd` exists for Windows
- Optional: a C compiler for the `native` AOT subset, X11/OpenCL for those test gates

## Install

```bash
git clone https://github.com/Raghav549/Peacock.git
cd Peacock
./bin/peacock version
```

Or into a virtualenv:

```bash
pip install git+https://github.com/Raghav549/Peacock.git
peacock version
```

## Your first program

Save as `hello.सूत्र` (the Devanagari extension is canonical):

```text
प्रकरण hello

कार्य मुख्य() -> एकक {
    मुद्रय("Hello from PEACOCK");
}
```

```bash
./bin/peacock run hello.सूत्र
```

`प्रकरण` declares the module, `कार्य` a function, `मुद्रय` prints,
`एकक` is the unit return type.

## Understand grants

The reference VM is **capability-sandboxed**: protected operations require an explicit
grant on both sides (source declaration *and* host flag):

```bash
./bin/peacock run app.सूत्र --grant गणना    # compute (training, agents)
./bin/peacock run app.सूत्र --grant सञ्चय --root .   # file I/O, rooted
./bin/peacock run app.सूत्र --grant दृश्य --present out/preview  # frames
./bin/peacock run app.सूत्र --grant सञ्जाल    # network
```

Details: [Security](Security.md).

## Run the bundled examples

```bash
./bin/peacock run examples/tour.सूत्र             # language tour
./bin/peacock run examples/xor.सूत्र --grant गणना    # neural net → accuracy 1.0
./bin/peacock run examples/tensors.सूत्र --grant गणना # autodiff sanity check
./bin/peacock run examples/transformer_demo.सूत्र --grant गणना
./bin/peacock run examples/aurora.सूत्र --grant सञ्चय  # renders PNG
./bin/peacock run examples/scene3d.सूत्र --grant सञ्चय --root .
./bin/peacock check examples/vyakarana.सूत्र        # grammar engine
```

All 21 examples pass `./bin/peacock check`.

## Verify your checkout

```bash
./bin/peacock test          # full regression suite
./bin/peacock bench         # performance report
./bin/peacock fuzz --iterations 200 --seed 1
```

## Next steps

- [Language Syntax](Language-Syntax.md) · [Tutorials](Tutorials.md)
- [CLI Reference](CLI-Reference.md) · [Troubleshooting](Troubleshooting.md)
