# Runtime

These are three distinct profiles, plus the constrained direct x86-64 emitter. The following frame/stack/budget details describe the Python reference runtime; the C-backed bootstrap and सङ्कलक differ in errors, memory and sandbox semantics.

In the C bootstrap, child calls inherit computation grants. Returning restores the parent scope. See [execution profiles](../runtime/execution.md).

The [C AOT runtime](../native.md) links directly into compiled programs. The separate [सङ्कलक runtime](../sankalak.md) is PEACOCK-written, with a mark-sweep collector and optional runtime grants; standalone programs are not subject to the reference VM step budget.

[Home](Home.md) · [Compiler](Compiler.md) · [Security](Security.md)

Reference: [`docs/runtime/execution.md`](https://github.com/Raghav549/Peacock/blob/main/docs/runtime/execution.md).

## Model

The reference VM is a **deterministic, single-threaded stack machine** (explicit HTTP/X11
hosts may use implementation threads *outside* language execution).

- **Frames** — fixed slot arrays, operand stack, program counter with source
  line entries, active try/finally handlers, cleanup/completion stacks, and the
  frame's declared capability set.
- **Values** — `पूर्णाङ्क`, `दशमलव`, `तार्किक`, `पाठ्य`, `एकक`, ranges are
  value-like; lists, tensors, structs, canvases, models, datasets, UIs and agents
  are references.
- **Arithmetic** — 64-bit checked integers; binary64 floats; truncated division;
  remainder follows dividend sign; **zero division is a catchable fault**.
- **Locals** — reading an uninitialised slot faults; `स्थापय` initialises in
  order, no hoisting.
- **Calls** — recursion to the host depth limit; no closures/default args/varargs
  at language level.

## Errors

| Class | Behaviour |
| --- | --- |
| `VMFault` | catchable (`गृह्ण`) |
| `CapabilityError` | catchable, **grants nothing** |
| `PanicError`, `ResourceLimitError` | terminate the run |

Stack traces record function, line and column per frame.

## Finalisation

`अन्ते` saves the pending completion (normal/error/return/break/continue) and
runs cleanup inner-to-outer. Cleanup can supersede the saved completion; outer
cleanup still unwinds. Fatal panic/resource exits bypass cleanup.

## Budgets (HostPolicy)

Enforced limits: steps, call depth, output characters, tensor elements, dataset
samples, training epochs, file bytes. Interactive UI, HTTP, LLM and OpenCL hosts
add their own documented queue/byte/step/element limits.

## Determinism

No randomness unless the program seeds a dataset/model initialiser. No
source-level wall-clock API. Host network/UI events are explicitly external
inputs. Same seed ⇒ same trace — this underpins the fuzz and benchmark suites.

**Next:** [Security](Security.md) · [AI Engine](AI-Engine.md)
