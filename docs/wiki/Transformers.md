# Transformers & Attention

Use the [AI Engine](AI-Engine.md) for native vs reference scope. The optional assistant's base-model training is a separate PyTorch-backed experiment, not part of the default runtime.

Use `python -m peacock check examples/transformer_demo.सूत्र --strict-source` to validate the model example. The bootstrap VM also runs this example. The full Python API is described below.

[Home](Home.md) · [AI Engine](AI-Engine.md) · [Tutorials](Tutorials.md)

The complete transformer stack is Python-authoritative (`peacock/intelligence/`), while the `.सूत्र` DSL compiles to those implementations. The native example initializes supported layers; native initialization is not evidence of full sequence forward/backward parity. Tests live
in `tests/ai/` (18 attention tests: causal, cross and decoder variants).

## Building blocks

| DSL keyword | Component |
| --- | --- |
| `एकाग्रता(प्रारूपविस्तार:, शीर्षसंख्या:)` | multi-head scaled dot-product attention |
| `सामान्यीकरण(सामान्यमान:)` | LayerNorm (add & norm) |
| `रूपान्तरक(प्रारूपविस्तार:, शीर्षसंख्या:, अग्रविस्तार:)` | full transformer block |
| `सघन(एककानि:)` | feed-forward dense layer |

## A minimal encoder (from `examples/transformer_demo.सूत्र`)

```text
प्रतिमान TinyTransformer {
    निवेश क्ष: आयाम<दशमलव३२, [4, 8]>
    निर्गम य: आयाम<दशमलव३२, [4, 8]>
    क्रम {
        एकाग्रता(प्रारूपविस्तार: ८, शीर्षसंख्या: २)
        सामान्यीकरण(सामान्यमान: ८)
        रूपान्तरक(प्रारूपविस्तार: ८, शीर्षसंख्या: २, अग्रविस्तार: १६)
        सघन(एककानि: ८)
    }
}
```

The reference profile trains on a synthetic sequence task with `अभ्यास` (objective
`माध्यवर्गदोष`, Adam, 10 epochs).

## Python API

```python
from peacock.intelligence import (
    MultiHeadAttention, TransformerBlock, CrossAttention, DecoderBlock,
    scaled_dot_product_attention, causal_mask,
)
```

- **Causal masking** — `causal_mask` applied inside scaled dot-product attention
  for decoder self-attention.
- **Cross-attention** — Q from decoder state, K/V from encoder context.
- **Decoder block** — masked self-attn → cross-attn → FFN with **3 LayerNorms**.
- Everything supports `parameters()`, `zero_grad()`, `forward()` and architecture
  round-trip serialisation.

## Evidence

- `tests/ai/test_attention.py` — 18 tests covering causal/cross/decoder paths.
- `./bin/peacock check examples/transformer_demo.सूत्र` passes.
- Fuzz target `model` (133 handled, 0 crashes in the seed-1 run).

## Limits (honest)

- CPU-only by default; OpenCL parity tests exist but skip on machines without
  devices (one of the two suite skips).
- The selfhost IR has not yet caught up with the full decoder/cross/causal DSL —
  Python remains authoritative for those paths (see
  [Roadmap & Status](Roadmap-and-Status.md)).

**Next:** [AI Engine](AI-Engine.md) · [Graphics](Graphics.md) · [Tutorials](Tutorials.md)
