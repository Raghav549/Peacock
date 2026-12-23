# Self-hosted PEACOCK components

These reference pipeline experiments are distinct from the [C bootstrap](../bootstrap/README.md) and the [standalone Linux compiler](../docs/sankalak.md). The S-expression below is parser output.

The [native compiler](../bootstrap/README.md) builds each of the ten top-level sources in this directory. The formatter needs filter mode. The VM-based pipeline below checks reference agreement independently.

This directory contains programs written in PEACOCK that reimplement parts of the
PEACOCK toolchain. They are compiled and executed by the real compiler and VM.
They are **not** a second toolchain and they do **not** make PEACOCK
self-hosting.

## Components

| Program | Lines | What it does | Evidence |
|---|---:|---|---|
| `tokenizer.सूत्र` | 235 | lexes a `.सूत्र` file into labelled tokens (keywords, identifiers, numbers, strings, operators, comments) | token count and non-string token-label parity with the bootstrap lexer on `examples/tour.सूत्र` (367 tokens) |
| `parser.सूत्र` | 1,139 | lexes and parses the full 0.4 grammar — प्रकरण/उपयोग/संघटन/कार्य, statements including `अन्ते`, expressions, प्रतिमान and अभ्यास declarations — and prints a canonical AST digest | byte-identical digest with the bootstrap AST on the 15-file core corpus, plus parsing its own source and `tokenizer.सूत्र` |
| `type_model.सूत्र` | 563 | executable PEACOCK kernel for recursive type relations, unary/binary/list/index inference, lexical bindings, declaration/assignment, user-function signatures/calls, conditions, returns and iterable rules | VM-run 55 assertions plus opt-in typed-AST shadow probes against Python; experimental, incomplete and not a production semantic analyser |
| `ir.सूत्र` | 765 | flat typed PIR with slots/registers, labels/branches/jumps, const/slot/binop/call/method/make_list/range/index/field/len/assert/struct/try/catch/finally/model_init/training_method and structural verification | VM-run 8 assertions plus IR-digest shadow parity with Python on 16-file corpus (examples, linguist, fixtures, tokenizer, xor/spiral); `parser.सूत्र`/`type_model.सूत्र` exceed 256-slot VM limit and are excluded |
| `bytecode.सूत्र` | 628 | stack-machine bytecode with slots, PUSH/STORE/BINOP/CALL/METHOD/STRUCT/FIELD/INDEX/LEN/ASSERT/JUMP/TRY/CATCH/FINALLY, label patching, TRY/FINALLY stacks, `verify` and digest | VM-run 8 assertions plus bytecode-digest shadow parity with Python on 9-file core corpus (hello/tour/motion/aurora/native/xor/spiral + core_syntax/finally); tokenizer parity pending string-escape fix; `parser.सूत्र`/`type_model.सूत्र` excluded (256-slot limit) |
| `optimizer.सूत्र` | 650 | PIR optimiser: 5-pass pipeline (constant folding, branch folding, unreachable elimination, jump-to-next peephole, DCE) | VM-run 6 assertions; differential parity with `peacock/compiler/optimizer.py` on 16-file corpus (2.5× coverage) |
| `fixtures/core_syntax.सूत्र` | 57 | covers else-if, nested blocks, indexing, power associativity, `न/तथा/वा`, `%`, ranges, विच्छिन्दु/अनुवर्तय, `निश्चिनु` and generics | included in the parity corpus and executable |
| `fixtures/finally.सूत्र` | 19 | covers `यत्न`/`गृह्ण` with `अन्ते` and nested cleanup syntax | included in the AST-digest parity corpus |
| `fixtures/invalid/*.सूत्र` | — | malformed programs for the negative suite | assert a non-zero exit, a `PE4020` diagnostic, line/column and no stdout AST |

## Running the parser

The parser needs the `सञ्चय` capability and a program argument:

```bash
./bin/peacock run selfhost/parser.सूत्र \
  --grant सञ्चय --root . --max-steps 300000000 \
  -- examples/tour.सूत्र
```

`--max-steps` is raised because the parser runs on the Python reference VM and
self-parsing (1,139 lines) takes tens of millions of VM steps.
The default 2,000,000-step budget is intentionally too small.

The output is one S-expression per declaration in the format implemented by
`tests/integration/ast_digest.py`; the bootstrap AST is the oracle:

```
(प्रकरण hello)
(कार्य मुख्य (प्राचलावली) (प्रत्यागत (प्रकार एकक)) (खण्ड (अभिव्यक्ति (आह्वान (नाम मुद्रय) (तर्क _ (पाठ्यीकरण))))))
```

## Parity corpus

`tests/integration/test_selfhost_parser.py` compares the two parsers on:

* seven core `examples/` programs (`present.सूत्र` is covered by the presentation integration tests), including `xor.सूत्र` and `spiral.सूत्र` with model
  and training declarations;
* the six `linguist/samples/` programs;
* `selfhost/fixtures/core_syntax.सूत्र` and `selfhost/fixtures/finally.सूत्र`;
* `selfhost/tokenizer.सूत्र` and `selfhost/parser.सूत्र` (self-parse).

Run it directly:

```bash
python3 -m unittest tests.integration.test_selfhost_parser -v
```

## Honest scope

* **Syntax, not semantics.** The parser builds a structural digest for
  differential testing. It does not build a typed AST, resolve names, check
  capabilities or emit IR.
* **Strict errors, different diagnostics.** It stops at the first error and
  reports `PE4020` with line/column. The bootstrap parser recovers and uses the
  `PE2xxx` code taxonomy; diagnostic-code and span parity is future work.
* **No typed AST representation.** Names, literals and operators are preserved,
  but literal values are elided in the digest and source spans are not attached
  to nodes. A real self-hosted AST will need enum/sum types (stage 3).
* The reference pipeline still requires Python for complete bytecode and VM support. The separate native compiler implements semantic checks, typed IR, optimization and C emission for its subset.

## Stage status

| Stage | Status |
|---|---|
| 1. lexer/tokenizer | done (`tokenizer.सूत्र`, plus the lexer inside `parser.सूत्र`) |
| 2. parser and AST | **partial** — full-grammar syntax parity and self-parse; diagnostics/recovery and typed AST pending |
| 3. semantic analyser/type checker | **shadow prototype** (`type_model.सूत्र` executes supported typed-AST expression/scope/name/assignment/call/return/condition/iterable probes; Python remains authoritative and kernel-generated diagnostics are not implemented) |
| 4. IR/optimiser/bytecode emitter | **done** — PIR builder/verifier (`ir.सूत्र` 774L, 16-file parity) + bytecode emitter/verifier (`bytecode.सूत्र` 635L, 9-file parity, 8 checks) + optimiser (`optimizer.सूत्र` 650L, 6 checks, 16-file lenient) |
| 5. VM in PEACOCK | **partial** — `vm.सूत्र` 845L, 48 fns, 9 checks, 17-file lenient parity; FINALLY/Cleanup, depth/grants, multi-frame; full native/tensor dispatch still Python |
| 6. fixed point | planned for the complete reference/shadow pipeline; the separate [सङ्कलक](../docs/sankalak.md) Linux compiler already has a machine-code fixed point for its documented subset |

See [../docs/compiler/bootstrap.md](../docs/compiler/bootstrap.md) and
[../research/architecture-decisions.md](../research/architecture-decisions.md)
(ADR-0001).
