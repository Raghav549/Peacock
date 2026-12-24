# Compiler

Native self-hosting now includes a Linux x86-64 compiler/runtime fixed point; this does not mean all reference modules or development tools were rewritten. See [independence audit](../../research/independence-audit.md).

For a Linux x86-64 fixed point without Python or C, follow the [standalone build](../sankalak.md).

The [C-backed bootstrap](../../bootstrap/README.md) executes the self-compiler and PKB modules. The separate [direct compiler](../direct.md) emits a constrained Windows/Linux x86-64 executable profile; सङ्कलक emits native Linux x86-64 code directly. The pipeline below targets the reference VM.

[Home](Home.md) · [Runtime](Runtime.md) · [Language Syntax](Language-Syntax.md)

Deep reference: [`docs/compiler/bytecode.md`](https://github.com/Raghav549/Peacock/blob/main/docs/compiler/bytecode.md)
and [`docs/compiler/bootstrap.md`](https://github.com/Raghav549/Peacock/blob/main/docs/compiler/bootstrap.md).

## Pipeline

```
.सूत्र source
   │  Unicode NFC identifier normalisation
   ▼
Lexer ── tokens ──► Parser ── AST ──► Type checker / semantic analyser
                                          │
                                          ▼
                                   PIR (typed, linear)
                                          │  optimisation passes
                                          ▼
                              .बीज bytecode image + SHA-256
                                          │
                                          ▼
                                 independent verifier
                                          │
                                          ▼
                                    VM execution
```

CLI surfaces for each stage: `tokens`, `ast`, `check`, `disasm`, `debug --show-ir
--show-bytecode`.

## PIR (mid IR)

A linear, typed instruction list per function:

- `dest` — temporary register (or `None`),
- `op` — mnemonic,
- `args` — operands,
- `dest_type` — static type checked by the verifier.

Locals/parameters live in numbered **slots** from the semantic analyser;
temporaries are per-function and single-assignment in spirit.

### Optimisation passes

1. constant folding (arithmetic, comparisons);
2. constant branch folding;
3. unreachable-code elimination (preserving try/finally, labels, resume records);
4. dead temporary elimination;
5. peephole (`not not`, identity arithmetic where safe).

The verifier runs **before and after** optimisation: register range, labels,
terminators, binop operand types.

## Bytecode image (`.बीज`)

JSON envelope, format `peacock-bytecode`, `format_version: 1`, carrying
`language_version`, `compiler_version`, `module`, `uses`, functions,
constants and a SHA-256 digest produced by `peacock build`:

```bash
./bin/peacock build hello.सूत्र -o hello.बीज
./bin/peacock disasm hello.बीज
```

`run` accepts either `.सूत्र` (compiles in-process) or a prebuilt `.बीज`.

## Semantic shadow (experimental)

`check --semantic-shadow` keeps the Python analyser authoritative, then re-runs
AST-derived checks through `selfhost/type_model.सूत्र` inside the VM. Disagreement
is an internal compiler error. JSON stats expose `selfhost_type_cases` and
friends. This is part of the **self-hosting migration**, not yet the default path
— see [Roadmap & Status](Roadmap-and-Status.md).

## Bootstrap boundary

The reference compiler is written in Python (`peacock/`), without third-party runtime dependencies, and is a
**bootstrap** implementation (ADR-0001): PEACOCK-written kernels in `selfhost/`
(tokenizer, parser, type model, bytecode…) achieve pipeline-digest parity for
stages they cover; Python remains authoritative for the complete reference semantics. सङ्कलक resolves the 1,153 expanded commands natively; the 2,185-symbol registry has not been embedded in the native toolchains.

**Next:** [Runtime](Runtime.md) · [CLI Reference](CLI-Reference.md)
