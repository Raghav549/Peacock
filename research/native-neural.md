# Native dense neural training and checkpoint ledger — 2026-12-25

## Status and provenance

`bootstrap/portable/तन्त्रजाल.सूत्र` is executable PEACOCK source. The general
constructor `सघनारम्भ_सक्रियणैः` accepts an explicit input width, output widths,
and Sanskrit activation names. The existing `सघनारम्भः` remains a two-input,
two-output compatibility wrapper. No Python or C implementation of this
constructor or of the new regression was added.

The implementation uses the module's existing seeded uniform initialization,
dense forward/backward passes, SGD and Adam updates, stable cross-entropy/MSE
losses, Float32 model payload encoding, and native SHA-256. Algorithm background
is standard dense-network/optimization material; see the Kingma–Ba Adam paper
and Glorot–Bengio initialization references in `references.bib`. No external
implementation or trained weight fixture is copied into this increment.

This is an experimental native increment, not a replacement for the complete
Python tensor/transformer stack and not a claim of general AI independence.

## Native regression coverage

`tests/native/neural_roundtrip.सूत्र`, run by `tests/native/run.सूत्र`, verifies:

- the original XOR Adam training run and model checkpoint round-trip;
- a three-input, three-output linear model trained with Adam and cross-entropy;
- all six samples classified correctly after training and after reload;
- SGD with MSE on the same general three-class dataset;
- sigmoid, tanh, and softmax in an explicit three-layer activation chain;
- Float32 checkpoint reload with prediction agreement below `0.0001`;
- softmax row normalization after reload; and
- rejection of a mismatched activation-list length.

The activation names accepted by the general constructor are normalized through
the existing `सघनसक्रियणनाम` operation. Thus the tests use native Sanskrit names
while the checkpoint format retains the established interoperability tokens.

## Exact training-state persistence

`tests/native/resume.सूत्र` now checks the stateful API in addition to the legacy
Float32 `.ज्ञान` model format. A checkpoint consists of the established model
file and a `.state` sidecar. The sidecar uses the `PEACTRN1` version-1 envelope
and exact binary64 values for weights, Adam/SGD moments and correction factors,
step and epoch counters, RNG state, shuffle order, and the dataset/model binding
digests. The original `.ज्ञान` v1 loader remains available independently of the
sidecar.

For both Adam and SGD, the regression compares an uninterrupted six-epoch run
with a two-epoch run followed by save/load/four-epoch continuation. The
comparison is exact for weights, optimizer moments and correction factors,
step/epoch counters, RNG state, shuffle order, and **all six caller-visible
losses** (the two pre-checkpoint losses plus the four resumed losses). It also checks
legacy v1 loading, wrong-dataset rejection, cross-checkpoint rejection, payload
tampering, truncated headers/digests, malformed magic/version/length fields with
recomputed hashes, and hash-valid payloads with a missing final byte or an extra
trailing byte. The last two cases exercise the bounded payload readers rather
than merely the outer integrity check. The test restores a valid sidecar and
loads it again at the end.

The sidecar's SHA-256 is an **unkeyed integrity check**, not keyed authentication.
It detects corruption and accidental or naive tampering, but a party able to
modify the file can recompute the digest. If the assignment requires
adversarial authentication rather than integrity validation, a keyed MAC or
signature with an explicit key/trust management design is still required; no
such authentication claim is made here.

`tests/native/binary64.सूत्र` separately checks twelve encode/decode known-answer
vectors, including signed zero, fractions, extreme exponents, maximum finite,
and the largest subnormal. A separate deterministic 40-value random finite
codec probe also passed on Linux x86-64; that probe is not a checked-in
regression fixture.

## Observed results

All results below came from the native executable compiled by the real
`sankalak` compiler on Linux x86-64. They are not Python reference outputs.

```text
native neural round-trip: ok
loss: 0.7314002985880707 -> 0.0005891757597478176
native multiclass and activation round-trip: ok
multiclass loss: 1.5843812500490315 -> 0.024459124388013787
यादृच्छिकअवरोह-माध्यवर्गदोष: 1.6177318387679152 -> 0.034447347271029154
```

The multiclass run used 120 epochs, batch size 6, learning rate `0.05`, Adam,
and seed 11. The SGD/MSE run used 100 epochs, batch size 3, learning rate `0.1`,
and seed 14. The original XOR run used 400 epochs, batch size 4, learning rate
`0.05`, Adam, and seed 7. These runs train and evaluate on the same small native
dataset; they are convergence checks, not held-out generalization results.

Architecture parameter counts, calculated as weights plus biases, are:

| Model | Shape | Parameters | Checkpoint size |
|---|---|---:|---:|
| XOR | 2 → 4 → 2 | 22 | 864 bytes |
| Three-class linear | 3 → 3 | 12 | 600 bytes |
| Sigmoid/tanh/softmax chain | 3 → 4 → 4 → 3 | 51 | 1,219 bytes |

Three executions of the complete native regression binary took **65 ms, 60 ms,
and 57 ms** wall-clock on the Linux x86-64 sandbox (measured with `date +%s%N`
around each process). This is one host-specific observation, not a portable
performance benchmark or a cross-device comparison.

## Verification commands

```bash
tools/embed_native.सूत्र (seed-built)
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > seed && chmod +x seed
./seed tools/native-compiler.सूत्र -o native-compiler
./native-compiler /tmp/peacock-current-native-fixed
./seed tests/native/run.सूत्र -o run
./run /tmp/peacock-current-native-fixed/sankalak \
  /tmp/peacock-current-full-native
```

The current native-seed build passed stage1 self-reproduction and stage2=stage3
at **4,512,756 bytes**. The complete native runner passed with that exact
compiler, including binary64 known answers, exact Adam/SGD resume, legacy v1
loading, and malformed-sidecar regressions. The earlier six-target cross-build
produced ELF64 x86-64/AArch64, PE32+ x86-64/ARM64, and Mach-O 64-bit x86-64/ARM64
headers; independent header inspection confirmed the expected machine fields.
The refreshed current-source six-target cross-build is in
`/tmp/peacock-current-cross`. Its Linux x86-64 target separately passed
stage1=stage2=stage3=input, the complete native runner, and hello execution.
The other five targets were not executed locally; cross-build and header
inspection are not target-execution evidence.

## Explicit limits

- The exact resume guarantee is limited to the tested dense Adam/SGD stateful
  API and its version-1 sidecar. It does not make the legacy Float32 `.ज्ञान`
  file itself an exact optimizer-state checkpoint, and it does not provide a
  keyed authentication mechanism.
- The native convergence checks do not provide a held-out train/validation/test
  split or report generalization accuracy.
- The general constructor covers dense layers only. It does not make the native
  attention, convolution, transformer, quantization, or VM model-dispatch paths
  complete replacements for their reference implementations.
- Float32 checkpoint interoperability is tested for supported dense architectures,
  not every Python model architecture or malformed-JSON case.
- No Windows, macOS, or AArch64 native execution is claimed from cross-build or
  header inspection. Hosted target runners remain required.
