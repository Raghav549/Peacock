# Welcome to PEACOCK

PEACOCK is a research programming language with Sanskrit source syntax and AI as a first-class subsystem. It brings together a compiler, runtime, differentiable computation, graphics and UI in one experimental ecosystem.

## Your first program

Save this as `hello.सूत्र`:

```text
प्रकरण hello

कार्य मुख्य() -> एकक {
    मुद्रय("Hello from PEACOCK");
}
```

Clone the repository, install Python 3.11 or newer and, from the repository root in a compatible shell, run:

```sh
./bin/peacock version
./bin/peacock run examples/hello.सूत्र
./bin/peacock run examples/xor.सूत्र --grant गणना
```

The `.सूत्र` extension is canonical. `.बीज` is compiled bytecode and `.ज्ञान` is the model format. English compatibility keywords are not a second supported dialect.

## Developer handbook

| Topic | Start here |
| --- | --- |
| Installation and CLI | [CLI manual](https://github.com/Raghav549/Peacock/blob/main/docs/cli.md) |
| Syntax and semantics | [Specification](https://github.com/Raghav549/Peacock/blob/main/SPECIFICATION.md) |
| Sanskrit and grammar | [Language design](https://github.com/Raghav549/Peacock/blob/main/docs/language/sanskrit.md), [व्याकरण](https://github.com/Raghav549/Peacock/blob/main/docs/language/vyakarana.md) |
| AI and models | [Tensor manual](https://github.com/Raghav549/Peacock/blob/main/docs/ai-engine/tensors.md), [examples](https://github.com/Raghav549/Peacock/tree/main/examples) |
| Graphics and UI | [UI builder](https://github.com/Raghav549/Peacock/blob/main/docs/frontend/ui-builder.md), [3D scenes](https://github.com/Raghav549/Peacock/blob/main/docs/frontend/scene3d.md) |
| Compiler and runtime | [Architecture](https://github.com/Raghav549/Peacock/blob/main/ARCHITECTURE.md), [bootstrap](https://github.com/Raghav549/Peacock/blob/main/docs/compiler/bootstrap.md) |
| Native hosts | [Native AOT](https://github.com/Raghav549/Peacock/blob/main/docs/native.md), [platform matrix](https://github.com/Raghav549/Peacock/blob/main/docs/platforms/README.md) |
| Verification and roadmap | [Status](https://github.com/Raghav549/Peacock/blob/main/STATUS.md), [roadmap](https://github.com/Raghav549/Peacock/blob/main/ROADMAP.md) |

## Contribute

Run the test suite before proposing changes. Include tests, diagnostics and documentation for new features. Read the [contribution guide](https://github.com/Raghav549/Peacock/blob/main/CONTRIBUTING.md) and [security policy](https://github.com/Raghav549/Peacock/blob/main/SECURITY.md). [Browse issues](https://github.com/Raghav549/Peacock/issues) for discussion and report reproducible bugs.

## Research status

PEACOCK v0.4.0 is a research preview. Python remains authoritative for production compiler semantics. Full self-hosting, full native AOT, mobile hardware validation, complete executable Pāṇinian grammar and official GitHub language recognition are not completed. See STATUS.md for the recorded evidence and limits.

If you find the research useful, consider starring the repository and following the project’s development.
