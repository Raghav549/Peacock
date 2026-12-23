# CLI Reference

The full reference CLI, C-backed peacockvm and Linux-only सङ्कलक expose different command sets. See the [direct compiler](../direct.md) and [standalone compiler](../sankalak.md) guides for executable emission.

## Native .सूत्र commands

See [Release History](Release-History.md) for published native archives; the 0.15 preview 2 candidate is documented in [preview.md](../preview.md). In the extracted directory use `./peacockvm examples/modules/main.सूत्र` or `.\peacockvm.exe examples/modules/main.सूत्र` on Windows. The native subset handles transitive local imports with no PowerShell launcher. The C-backed preview checks 24 top-level examples; it does not provide the full 1,327-key reference command catalog. The [native guide](../../bootstrap/README.md) covers परीक्षस्व, प्रारूपय, निरीक्षस्व, सङ्कलय, विवृणु, निष्पादय and पदसीमा.

## Reference CLI

For Zig-backed native builds set PEACOCK_ZIG to the Zig executable. For a build with no Python CLI see the [seed instructions](../../bootstrap/README.md).

[Home](Home.md) · [Getting Started](Getting-Started.md) · [Security](Security.md)

Entry point: `./bin/peacock` (POSIX) or `bin/peacock.cmd` (Windows). Full manual:
[`docs/cli.md`](https://github.com/Raghav549/Peacock/blob/main/docs/cli.md).

```
peacock <command> [options]
```

## Commands

| Command | Purpose |
| --- | --- |
| `version` | versions, extensions, implementation status |
| `check <file.सूत्र>` | full pipeline; `--json`, `--no-opt`, `--quiet`, `--semantic-shadow` |
| `run <file.सूत्र\|file.बीज>` | compile if needed, execute (grants/root/budgets/hosts) |
| `build <file.सूत्र> [-o out.बीज]` | verified image + SHA-256 |
| `native <file.सूत्र> -o BIN` | AOT subset → executable or `--library` |
| `disasm <file>` | readable instructions, models, training decls |
| `audit <file.सूत्र>` | static capability report (`--json`) |
| `tokens` / `ast` | lexer / parser dumps (debug) |
| `debug <file>` | detailed diagnostics (`--show-ir`, `--show-bytecode`) |
| `व्याकरण <op>` | offline sūtra corpus, pratyāhāra, sandhi, coverage |
| `bench` | benchmark suite (`--json PATH`, `--quick`) |
| `fuzz` | deterministic fuzzers (`--iterations`, `--seed`, `--json`) |
| `test` | unittest suite (`-p PATTERN`, `--quiet`) |
| `fmt` / `lint` / `doc` | format, lint, docs tooling |
| `package [DIR]` / `install PKG` / `update [PKG]` | deterministic manifests, local module installs |
| `train <file>` | run training (grants `गणना` by default) |
| `infer <file>` | inference |
| `agent [file]` / `scene [file]` / `colour [value]` | list/run agents, scenes, colour tools |
| `new` / `init` | scaffold new projects/files |

## Grants & roots

```bash
--grant गणना           # compute (training, agents)
--grant सञ्चय          # storage
--grant दृश्य          # display
--grant सञ्जाल          # network
--root DIR             # sandbox root for file operations
--present DIR          # write presentation frames
```

Grants compose: `./bin/peacock run app.सूत्र --grant सञ्चय --grant दृश्य --root .`
See [Security](Security.md) for the three-layer model.

## Grammar operations (no grants needed)

```bash
./bin/peacock व्याकरण सूत्र 1.1.1
./bin/peacock व्याकरण अन्वेषय गुण --अवधि 5
./bin/peacock व्याकरण प्रत्याहार अच्
./bin/peacock व्याकरण संधि राम इन्द्रः      # → रामेन्द्रः
```

## Typical workflows

```bash
# develop
./bin/peacock check app.सूत्र && ./bin/peacock run app.सूत्र

# ship bytecode
./bin/peacock build app.सूत्र -o app.बीज
./bin/peacock run app.बीज

# evidence
./bin/peacock test && ./bin/peacock bench --json bench.json
./bin/peacock fuzz --iterations 200 --seed 1
```

**Next:** [Troubleshooting](Troubleshooting.md) · [API Reference](API-Reference.md)
