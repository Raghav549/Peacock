# Intelligence engine

The [bootstrap VM](../../bootstrap/README.md) runs the XOR and transformer examples. The computation grant is scoped to the call chain. Use the reference runtime for arbitrary model file paths.

To exercise tensor operations in the reference runtime, run `python -m peacock run examples/xor.सूत्र --strict-source --grant गणना`. Compare the training result with the historical [captured terminal session](../assets/showcase/terminal.txt). Native list operations alone do not provide autodiff; the standalone library has a separate bounded tensor subset described in [सङ्कलक](../sankalak.md).

`peacock/intelligence/` is an original CPU implementation with no NumPy/PyTorch.

* **Storage:** flat Python lists plus a shape tuple. Dtypes: Bool, Int32,
  Float32, Float64. Float32 rounds on construction/storage; arithmetic uses
  binary64 before storage (documented deviation).
* **Ops:** broadcasting, elementwise arithmetic, matmul (rank 2 and batched
  N-D), reductions, reshape, transpose (including last-2 transpose), select rows,
  softmax/log-softmax, activations, scaled dot-product attention with causal
  masking (`causal_mask`, `scaled_dot_product_attention`), 2-D convolution
  (`conv2d`: NCHW × OIHW, stride/zero-padding, optional per-channel bias,
  reverse-mode gradients to input/weight/bias) and dense linear solves
  (`intelligence/linalg.py`: `lu_decomposition` with partial pivoting,
  `lu_solve`, `solve`; numerically singular matrices raise `TensorError`).
* **Autodiff:** reverse-mode; each op records parents and a backward closure.
  `backward()` topologically sorts the graph and accumulates gradients;
  `zero_grad()` clears them. Non-scalar outputs need an explicit gradient.
* **Layers:** Dense / Sequential / Model plus LayerNorm (per-last-dim, γ/β,
  finite-difference verified), `positional_encoding(seq_len, d_model)` (sin/cos),
  `MultiHeadAttention(input_dim, d_model, num_heads, is_causal)` (Xavier,
  split/combine heads, 4 tensors), `TransformerBlock(d_model, num_heads, d_ff)`
  (self-attn → add+norm → FFN(ReLU) → add+norm, 872 params @8/2/16),
  `CrossAttention(input_dim, context_dim, d_model, num_heads)` (Q from decoder,
  K/V from encoder), and `DecoderBlock(d_model, num_heads, d_ff)` (masked
  self-attn → cross-attn → FFN with 3 LayerNorms). All support `parameters()`,
  `zero_grad()`, `forward()` and `Model.architecture()`/`build_model()` dict
  round-trip.
* **DSL:** `सामान्यीकरण(सामान्यमान: N, सहिष्णुता: eps)`,
  `एकाग्रता(प्रारूपविस्तार: M, शीर्षसंख्या: H, कारणबद्ध: सत्य/असत्य)`,
  `रूपान्तरक(प्रारूपविस्तार: M, शीर्षसंख्या: H, अग्रविस्तार: F)`,
  `विसंकेतक(प्रारूपविस्तार: M, शीर्षसंख्या: H, अग्रविस्तार: F)` and
  `तिर्यगेकाग्रता(प्रारूपविस्तार: M, शीर्षसंख्या: H)` — see
  `tests/ai/test_attention.py` and `examples/transformer_demo.सूत्र`. `is_causal`
  compiles to a lower-triangular `causal_mask` and is preserved in `.बीज`.
* **Training:** Dense/Sequential/Model, SGD (optional momentum) and Adam,
  mini-batches, cross-entropy/MSE, finite-loss checks, deterministic seeding,
  per-epoch losses/accuracies and a report with dataset provenance.
* **Evaluation:** accuracy, confusion matrix, per-class precision/recall/F1.
* **Serialisation:** `.ज्ञान` v1 with a versioned header, parameter table, float32
  payload, metadata and SHA-256; `quantize_tensor`/`quantization_report` provide
  int8 size/error analysis. Quantised models are not an executable artifact
  format yet.

Gradient checks: tests compare analytic gradients to central finite differences
for matmul/softmax/MSE, a small MLP and `conv2d` (fixed seed, Float64, central
differences against reverse-mode gradients, relative error < 1e-6), with
tolerances appropriate to Float32 elsewhere. That is numerical evidence, not a
proof. `solve` is checked against an independent exact-rational Gaussian
elimination on a 4×4 system (≤1e-4) and against `P A = L U` reconstruction
(≤1e-12); singular inputs raise.

Limits: one input/output per declared model, small datasets, and no
declarative convolution model layers (the `संवहनद्विक`/`nn.conv2d` native
operation is available and differentiable). Attention variants (causal, cross)
are implemented and tested; beam search, KV-cache and distributed training
remain open. Trainable
tensors require the `गणना` capability. Accelerated operations below are separate
from autodiff/training and do not provide GPU gradients or GPU model execution.

## Compute backends (0.4)

`peacock/intelligence/gpu.py` and the `गणनयन्त्र` native namespace expose a CPU
reference backend and a real OpenCL 1.2 backend without NumPy/PyTorch. Supported
operations are equal-shape Float32/Float64 addition, multiplication, ReLU and
compatible rank-2 matrix multiplication. OpenCL returns Float32 tensors.

```bash
./bin/peacock run examples/gpu.सूत्र --grant गणना
# "स्वतः" selects OpenCL when usable and otherwise CPU.
# "त्वरक" explicitly requires an OpenCL GPU/accelerator; it never falls back.
# "क्रमक" explicitly selects CPU.
```

`गणनयन्त्र.पश्चात्तन्त्राणि()` lists usable backend names;
`गणनयन्त्र.विवरण(name)` reports backend/device/vendor/version and whether this is
hardware. `संकलय`, `गुणय`, `धनाङ्क` and `आव्यूहगुणन` perform the operations.

The OpenCL path dynamically loads the platform driver, enumerates actual GPU or
accelerator devices, compiles four kernels, allocates device buffers, enqueues
work, waits and reads results. Each operation is synchronous and bounded to
16,777,216 output elements; contexts and per-operation resources are released.
Matrix multiplication validates `[m,k] × [k,n]`, not equal elementwise shapes.

CPU operation tests pass, including non-square matrix multiplication. The
OpenCL hardware parity test is **skipped in the current environment because no
OpenCL device/driver is available**. Source presence, CPU fallback and kernel
text are not evidence of GPU execution. CUDA, Metal, Vulkan, asynchronous
streams, device-resident tensor graphs and distributed compute are not
implemented.
