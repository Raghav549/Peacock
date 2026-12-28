# API Reference

For 0.17.0 (language 0.4), catalog counts are reference lookup keys, not a native portability guarantee: 1,327 keys include 174 original entries (with aliases) and 1,153 expanded commands. See [Standard Library](Standard-Library.md) and the [native profile differences](../sankalak.md).

The reference command inventory and signatures are checked by the native `tools/verify_command_catalog.सूत्र` (seed-built, run with `--compiler` pointing at the seed compiler). See the [generated registry](../../research/commands.md).

For an installed wheel, locate shipped PEACOCK sources through peacock.sources. Native library callers must copy error strings before unloading the DLL.

[Home](Home.md) · [CLI Reference](CLI-Reference.md) · [AI Engine](AI-Engine.md)

The Python reference PEACOCK embeds via the `peacock` package (install from GitHub; standard library only). Below: the stable integration surfaces. For internals, read the
module docstrings — they are part of the evidence trail.

## Package layout

```
peacock/
  peacock/          # package and CLI
  compiler/         # lexer, parser, types, PIR, bytecode, verifier
  runtime/          # VM, frames, faults, host policy
  math/             # 2,185-symbol registry + 1,153 expanded commands
  intelligence/     # tensors, autodiff, layers, training, agents
  frontend/         # colour, canvas, ui, scene3d, motion
  vyakarana/        # sūtra corpus + derivation engine
  tools/            # bench, fuzz, bootstrap, package
```

## Mathematics (0.17.0, native JSON registry)

```python
from peacock.math import symbols
from peacock.math import catalog

symbol = symbols.lookup("क")        # Āryabhaṭa syllable for 1
assert symbols.evaluate(symbol) == 1
assert catalog.invoke("anka.abhaajya_1", []) == 2
assert catalog.invoke("tarka.satyatrika_6", [False, False, True]) is True
```

The 2,185-symbol registry is implemented by the Python reference compiler/VM. A separate native PEACOCK `dump-json` command provides byte-for-byte JSON parity coverage.
The 1,153 expanded `अङ्क`/`तर्क` commands are implemented by both the Python
reference and the standalone सङ्कलक compiler (natively, with `क्रमगुणन`
returning exact decimal text); सङ्कलक's portable library covers the original 174
catalogued natives.

## Compile & run (embedding)

```python
from peacock.compiler import …      # pipeline entry points
from peacock.runtime import …       # VM + HostPolicy
```

Practical recipe — reuse the CLI layers rather than hand-wiring:

```python
import subprocess, sys
subprocess.run([sys.executable, "-m", "peacock.cli", "run", "app.सूत्र",
                "--grant", "गणना"], check=True)
```

## AI engine

```python
from peacock.intelligence import (
    tensor, matmul, softmax, scaled_dot_product_attention, causal_mask,
    Dense, Sequential, Model, LayerNorm, MultiHeadAttention,
    TransformerBlock, CrossAttention, DecoderBlock,
)
```

- Reverse-mode autodiff: build with ops, call `backward()`, read `.grad`,
  `zero_grad()` between steps.
- Serialisation: `Model.architecture()` → dict → `.ज्ञान` file; `build_model()`
  restores.

## Agents

```python
from peacock.intelligence.agent import (
    create as agent_create, plan, run, trace,   # names mirror अभिकर्तृ.*
)
```

Blackboard facts are `key=value` strings; rules = condition + label + effect +
salience + cost. Planning is Dijkstra over sorted fact states (deterministic).

## Grammar

```python
from peacock.vyakarana import …     # sutra lookup, pratyhara, sandhi
```

3,983 sūtra texts, 3,983 ordered rules, 46 executable transformations — fully
offline. Provenance and licences: `peacock/vyakarana/data/PROVENANCE.md`.

## Exit codes & JSON

- `check --json`, `audit --json`, `bench --json`, `fuzz --json` emit
  machine-readable reports.
- Exit codes and full flag list: [`docs/cli.md`](https://github.com/Raghav549/Peacock/blob/main/docs/cli.md).

## Versioning contract

- Package version: printed by `./bin/peacock version` (currently `0.17.0`).
- Language version: `peacock.LANGUAGE_VERSION` (`"0.4"`).
- Bytecode images carry `compiler_version` + `language_version`; the verifier
  rejects mismatches.

**Next:** [Contributing](Contributing.md) · [Troubleshooting](Troubleshooting.md)
