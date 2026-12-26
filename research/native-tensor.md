# Native tensor and differentiation ledger — 2026-12-25

## Status and provenance

`bootstrap/portable/सङ्ख्यमात्रिका.सूत्र` is executable PEACOCK source implementing
flat row-major tensors and a differentiable node tape. It provides both reverse-mode
gradients and forward-mode tangent propagation. `tests/native/tensor.सूत्र` compiles
and executes through the real native `sankalak` compiler/runtime. No Python or C
implementation of these operations or their new regression was added.

The algorithms are standard automatic-differentiation rules; background references
include Baydin et al. and Griewank–Walther in `references.bib`. Finite differences
are used only as an independent numerical check for the cubic derivative, never as
the production derivative implementation.

This is an experimental, scoped increment. It does not establish complete
Python-tensor parity, higher-order differentiation, a native tensor compiler, or
independence of the full AI ecosystem.

## Implemented and verified scope

| Area | Native scope | Explicit limit |
|---|---|---|
| Storage | flat `दशमलव` values, `पूर्णाङ्क` shapes, checked shape products | no Python dtype object model or every tensor layout |
| Broadcasting | right-aligned shape broadcast and flat-index mapping for supported binary ops | not every NumPy broadcasting/diagonal/stride case |
| Binary graphs | `योग`, `अन्तर`, `गुणन`, `भाग` | no arbitrary user-defined operators |
| Unary graphs | `ऋण`, `घाताङ्क`, `लघुगणक`, `सिग्मॉइड`, `स्पर्शाति` | not every Python unary operation |
| Matrix graphs | rank-two row-major `आव्यूहगुणन`; batched `पुंजआव्यूहगुणन` over the final two axes with right-aligned broadcast batch dimensions | no contraction over arbitrary axis pairs beyond the final two |
| Reductions / transpose | `अक्षयोगसम_अक्षेण` / `अक्षरमाध्य_अक्षेण` over any axis, `अक्षविपर्यय` over any axis pair (negative axes normalised) | no multi-axis or keep-dims reductions |
| Losses | stable row `सॉफ्टमैक्स`, mean `क्रॉसएन्ट्रॉपी`, composed `माध्यवर्गदोष`, `योगसम` | no complete neural reporting API |
| Reverse mode | parent indices and gradient buffers for the operations above | no higher-order derivatives |
| Forward mode | tangent buffers, shape-checked seeds, propagation, reset, and `अवकलग्राफ_अग्रअवकल` convenience API | no Jacobian/Hessian or forward-over-forward mode |
| Faults | invalid shapes, zero division, invalid class labels/domains, empty cross-entropy | not a complete malformed-graph verifier |

## Differentiation checks

The native regression checks forward and reverse results against independent
oracles on the same tape:

- broadcast squared-sum directional derivative: **98**;
- matrix-product sum directional derivative: **50**;
- cross-entropy directional derivative: **-0.312970190273758** within `1e-12`;
- cubic derivative at 2: **12**, and agreement with a central finite difference
  within `1e-4` (the analytic assertion itself uses `1e-12`);
- unary operations, scalar broadcasting, weighted softmax, and MSE reverse
  gradients; and
- tangent reset, tangent-shape rejection, and existing fault paths.

The softmax and cross-entropy checks exercise the full row Jacobian rather than
only row normalization. The matrix test checks both input gradients. Broadcast
reverse gradients are summed back to the broadcast input shape.

## Verification evidence

The current source's native-seed fixed-point build and C-seed bootstrap route both
produced **4,512,756-byte** compilers, byte-identical by `cmp` (SHA-256
`410a8b53dd7894e0671769c0a0a7c3f37823a2a878ba44482cb0bd869a6b7e61`). The
checked-in bootstrap seed was then the original **85,491-byte** seed (it was
regenerated on 2026-12-26; see `docs/sankalak.md`). The C-seed
route is bootstrap evidence only; it is not a C implementation of the tensor
feature.

```bash
tools/embed_native.सूत्र (seed-built)
bash tools/native-compiler.sh /tmp/peacock-current-native-fixed
bash tools/native-compiler.sh /tmp/peacock-current-c-fixed --c-seed
cmp /tmp/peacock-current-native-fixed/sankalak \
    /tmp/peacock-current-c-fixed/sankalak

/tmp/peacock-current-native-fixed/sankalak tests/native/tensor.सूत्र \
  --library bootstrap/library.inc -o /tmp/peacock-audit-forward-tensor
/tmp/peacock-audit-forward-tensor
# सङ्ख्यमात्रिकापरीक्षा: सिद्धम्

bash tests/native/run.sh /tmp/peacock-current-native-fixed/sankalak \
  /tmp/peacock-current-full-native
```

The complete native runner verified 2,185 registry entries, neural training and
checkpoint reload, binary64/exact resume, exact rational, forward/reverse tensor,
and security regressions with the current fixed-point compiler. The earlier
Linux x86-64 cross-built compiler also passed stage1=stage2=stage3 and hello
execution. The refreshed current-source six-target cross-build is recorded in
`/tmp/peacock-current-cross`, and its Linux x86-64 target passed the fixed-point,
native-runner, and hello gates. Windows, macOS, and Linux AArch64 targets were
not executed locally.

## Remaining blockers

1. Differentially verify and implement the remaining Python tensor operations,
   dtypes and higher-order derivatives before
   retiring any reference path.
2. Connect the native tensor tape to general neural layers, optimizer-state
   checkpointing, VM model dispatch, and native AOT code generation.
3. Use the [fifteen-section independence audit](independence-sections.md) to drive
   the remaining actual-body audits of compiler stubs, foreign CI/tooling,
   assistant generators, security prototypes, and the other scoped areas.
4. Run hosted native target execution and release verification on every claimed
   platform. Cross-builds and binary inspection are not native execution.
5. The fifteen-section audit is recorded, but this ledger remains evidence for
   the scoped tensor increment, not a release certification or full independence
   claim.
