# AI Engine

Do not interpret toy XOR, spiral or perceptron results as general intelligence. The native VM exercises the example paths; full transformer training remains reference-authoritative.

Use the [captured terminal session](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/terminal.txt) to check XOR output. The C bootstrap runs XOR and selected dense training examples. The standalone Linux compiler also implements the documented portable training/evaluation/convolution functions. Use the reference runtime for the complete API.

[Home](Home.md) · [Transformers](Transformers.md) · [Runtime](Runtime.md)

Reference: [`docs/ai-engine/tensors.md`](https://github.com/Raghav549/Peacock/blob/main/docs/ai-engine/tensors.md)
· [`docs/ai-engine/agents.md`](https://github.com/Raghav549/Peacock/blob/main/docs/ai-engine/agents.md)

`peacock/intelligence/` is a standard-library CPU implementation of established numerical methods. It does not require NumPy or PyTorch. Training the original optional neural assistant in `assistant/neural.py` uses PyTorch; its prepackaged inference and local adaptation are separate.

## Tensors

- **Storage:** flat Python lists + shape tuple. Dtypes: Bool, Int32, Float32,
  Float64. f32 rounds on construction/storage; arithmetic uses binary64 before
  storage (documented deviation).
- **Ops:** broadcasting, elementwise arithmetic, matmul (rank-2 and batched N-D),
  reductions, reshape, transpose, row select, softmax/log-softmax, activations,
  `scaled_dot_product_attention` with optional `causal_mask`.
- **Autodiff:** reverse-mode. Each op records parents + a backward closure;
  `backward()` topologically sorts and accumulates; `zero_grad()` clears.
  Non-scalar outputs need an explicit gradient.

## Layers & models

| Component | Notes |
| --- | --- |
| `Dense`, `Sequential`, `Model` | `parameters()`, `zero_grad()`, `forward()` |
| `LayerNorm` | per-last-dim γ/β, finite-difference verified |
| `positional_encoding(seq, d_model)` | sin/cos |
| `MultiHeadAttention` | Xavier init, split/combine heads |
| `TransformerBlock` | self-attn → add+norm → FFN(ReLU) → add+norm (872 params @ 8/2/16) |
| `CrossAttention` | Q from decoder, K/V from encoder |
| `DecoderBlock` | masked self-attn → cross-attn → FFN, 3 LayerNorms |

`Model.architecture()` / `build_model()` give a dict round-trip for serialisation
to the **`.ज्ञान`** model format.

## Training DSL in `.सूत्र`

```text
अभ्यास विषमयोगाभ्यासः {
    उद्देश्य: "अन्तरएन्ट्रॉपी"
    अनुकूलक: "आदम"
    आवृत्ति: ४००
    अधिगमदर: ०.०५
    समूहमान: ४
    बीज: ७
}
```

Verified reference results (commit `fbdfb0a`, 2026-12-15):

- **XOR, 400 epochs** → final loss `0.0013468142908857894`, accuracy **1.0**
  (`examples/xor.सूत्र`, 29.54 ms for 100 epochs on the reference machine)
- **Autodiff vs closed-form gradient** → max abs difference **0.0**
  (`examples/tensors.सूत्र`)

## Deterministic agents

`peacock/intelligence/agent.py` provides bounded agents over an inspectable
string blackboard + production rules — usable from `.सूत्र` with no network
service:

- `अभिकर्तृ.सृज(लक्ष्यसूची, लक्ष्यमूल्य, अधिकतमचरण)` — create
- `अभिकर्तृ.योजना` — Dijkstra over sorted fact states; salience breaks ties
- `अभिकर्तृ.चलाय` / `अनुसरण` — execute + trace

Planning/execution require `गणना`. LLM-backed providers are host-configured,
schema-checked and bounded — see `docs/ai-engine/agents.md`.

## Benchmarks (reference machine)

| Workload | Result |
| --- | --- |
| MLP train step | 2.528 ms |
| Matmul 48×48 | 7.873 ms (28.09 MFLOP/s) |
| Train XOR 100 epochs | 29.54 ms |
| VM execution | 2,746,295 steps/s |

Raw JSON: [`benchmarks/reference-machine.json`](https://github.com/Raghav549/Peacock/blob/main/benchmarks/reference-machine.json).

**Next:** [Transformers](Transformers.md) · [Tutorials](Tutorials.md)
