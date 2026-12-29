# वज्रचक्र — native heterogeneous computing architecture

वज्रचक्र is PEACOCK's built-in heterogeneous-execution architecture: a
Sanskrit-native tensor/task-graph runtime, a native parallel-compute
compiler, a hardware-aware scheduler, hierarchical memory management, and
( in later slices ) native rendering and AI-training subsystems — all
implemented in PEACOCK itself (`.सूत्र` sources), never as foreign-language
glue. Hardware drivers may be interfaced, but all PEACOCK-owned graph,
scheduling, compilation, and memory logic stays native.

This page records, per slice, what is **implemented**, what is **verified**
(by the native regression suite and captured tool output), and what remains
**incomplete**. Nothing here claims physical-GPU performance; the CPU
backend is a deterministic reference, not a GPU emulator.

## Slice 1 — core runtime + native compute compiler (implemented, verified)

### `bootstrap/portable/वज्राधारः.सूत्र` (library module `वज्राधारः`)

The portable core runtime (binary64 `दशमलव` throughout):

- **Tensor/task graph** — `वज्रतन्तु` (name, shape, flat data, memory tier),
  `वज्रकार्य` (name, op, inputs, output, tile size), `वज्रग्राफ`
  (tensors, ops, memory budget in bytes). Memory tiers: `०` local,
  `१` shared, `२` main (RAM), `३` storage. Tier `३` is never labelled VRAM.
- **Shape math** — element counts, row-major strides, right-aligned
  broadcasting with incompatibility errors; every tensor's data length is
  checked against its declared shape at build time.
- **Ops** — binary `योजन` `गुणन` `भाग` (division by zero is an error),
  unary `धनाङ्क` (ReLU) `वर्ग` `ऋण`, reductions `योगसम` `माध्यसम`,
  and `आव्यूहगुणन` (matmul) with optional tiling (`तिलमानम्`);
  tiled and untiled matmul produce byte-identical results.
- **Fusion optimizer** (`वज्र_सङ्कोचन`) — a single-use unary op after a
  binary op folds into a fused op (`योजनधनाङ्क`, `गुणनवर्ग`, …); the
  consumed op is retired (`लोप`). Shared (multi-use) intermediates are
  never folded.
- **Scheduler/planner** (`वज्र_योजनानिर्माण`) — dependency levels
  (longest producer chain + 1), a stable topological order (Kahn's
  algorithm, index order breaks ties; cycles are errors), per-level
  round-robin worker assignment, liveness analysis, and memory-budget
  handling: when live main-tier bytes exceed the budget, the largest
  derived tensors are spilled to tier `३` first (inputs are never spilled
  silently). Flop accounting is per-op and shape-derived.
- **Deterministic CPU executor** (`वज्र_निष्पादन`) — executes the plan in
  the computed order; repeated runs are bit-identical. This is the
  reference backend; it makes no GPU claims.

### `tools/वज्रसङ्कलक.सूत्र` (native compute compiler)

A PEACOCK program that compiles `.गणना` compute programs:

| Command | Effect |
| --- | --- |
| `योजना <file.गणना> [--workers N] [--budget B]` | parse, fuse, plan; print fusion count, per-op level/worker, byte and flop totals |
| `निष्पादय <file.गणना> [--workers N]` | plan + execute on the CPU reference; print declared outputs |
| `सङ्कलय <file.गणना> -o <out.सूत्र>` | emit an equivalent standalone PEACOCK program (Devanagari numerals in code) |
| `द्वय <file.गणना> -o <out.यन्त्र>` | emit the binary IR (below) |
| `परीक्षा <file.यन्त्र>` | verify magic, version, bounds, and trailing SHA-256 |
| `यन्त्रनिष्पादय <file.यन्त्र> [--workers N]` | verify, rebuild the graph, execute |
| `मापन [--size N]` | deterministic workload measurement (below) |

Worker count defaults to the detected CPU count (`/proc/cpuinfo` where
available, else 1); `--workers` overrides. All diagnostics are Sanskrit;
exit codes: `०` ok, `१` error, `२` usage.

**.गणना format** (line-based; ASCII or Devanagari digits accepted):

```
वज्रचक्रम् १
बजेट् 400
तन्तु क आकारः 8 8 स्तरः 2 दत्तम् 1 1 1 ...
कार्य ग योजन 0 क क
निर्गमः ग
```

**.यन्त्र binary IR** — magic `VJRA`, version `१`, little-endian lengths,
length-prefixed UTF-8 strings, decimal values stored as exact decimal
text (so binary64 round-trips losslessly), and a trailing SHA-256 over
all preceding bytes. Any corruption is detected by `परीक्षा` before
execution; a flipped byte was verified to be rejected.

### Verification (slice 1)

- `tests/native/vajra.सूत्र` (promoted into `tests/native/run.सूत्र` as the
  `vajra-runtime` section): shape/broadcast math and rejection, matmul
  values and tile-invariance (including odd shapes), broadcast execution,
  fusion (single-use only), fused-op values, plan levels/order/worker
  round-robin, hand-built cycle rejection, budget spilling to tier `३`
  with values intact, reduction values, division-by-zero rejection, and
  run-to-run determinism.
- Tool end-to-end (captured): plan/execute of a matmul program
  (`ग [2, 2] : 4.0 5.0 10.0 11.0`), a fused chain
  (`योजन`+`धनाङ्क` → `योजनधनाङ्क`, result `40.0` for the fixture),
  budget spill (`भण्डारबाइटाः: 512` for a 512-byte derived tensor under a
  400-byte budget), source emission → compile → identical output, and
  `.यन्त्र` write → verify → execute → identical output.
- `मापन` is a **deterministic operation-count** measurement, not a timer
  (PEACOCK has no clock native): it reports exact flop counts, a fusion
  before/after op count, and confirms tiled-vs-untiled matmul difference
  `0.0`. It deliberately makes no speed claims.

## Not yet implemented (future slices)

- Hardware capability detection (cores/vector units/GPU/memory topology)
  feeding the planner; today the worker count is the only detected input.
- Device backends: direct native kernel codegen (x86-64/AArch64), SPIR-V
  or other device formats, GPU execution. The CPU executor above is the
  reference semantics those backends must match.
- Measured autotuning with the `.यन्त्र` profile format and constraint
  checking (accuracy/memory/latency) — `मापन` currently counts operations
  only because no wall-clock source exists in the language yet.
- The remaining वज्रचक्र subsystems: hierarchical memory services
  (pinning, pooling, compression, quantization), विश्वरूप/रश्मिपथ
  rendering, प्रज्ञाशक्ति/गणनाजाल AI training on top of this graph core,
  and the native application ecosystem (संरचना, रूपविन्यास, क्रियासूत्र,
  सेवायन्त्र, अन्तरजाल, निधि, अनुप्रयोग, भौतिकी).
- Physical-hardware validation (target class: Ryzen 7 7000-series, 16 GB
  RAM, RTX 3050 Laptop 4 GB VRAM, SSD, plus CPU-only). No GPU was used for
  the results above; nothing here should be read as GPU performance.
