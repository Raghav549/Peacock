# Contributing

Test native changes on all three release platforms. Before tagging, confirm the package/release metadata in `pyproject.toml`, the tag from the native preview tool (`tools/preview.सूत्र`), `docs/preview.md`, and the evidence statements. Update the generated [independence audit](../../research/independence-audit.md) after inventory changes. See [Release History](Release-History.md) for gated publication.

Run `python -m pytest tests/integration/test_documentation.py` to exercise complete reference programs in the guides.

If you change interpreter sources, rebuild docs/playground/peacock-pkg.zip with the native builder (`sankalak tools/build_playground.सूत्र -o build-playground`, then `./build-playground` from the repository root) and run the archive integration test.

[Home](Home.md) · [Troubleshooting](Troubleshooting.md) · [Roadmap & Status](Roadmap-and-Status.md)

Full guide: [`CONTRIBUTING.md`](https://github.com/Raghav549/Peacock/blob/main/CONTRIBUTING.md).
Security issues: [private advisories](https://github.com/Raghav549/Peacock/security/advisories/new).

## The evidence-first rule

> A feature is not "done" because the code exists; it is done when the
> **specification, positive tests, negative tests, diagnostics, documentation
> and status report agree.**

## Before you start

1. Read [`SPECIFICATION.md`](https://github.com/Raghav549/Peacock/blob/main/SPECIFICATION.md),
   [`ARCHITECTURE.md`](https://github.com/Raghav549/Peacock/blob/main/ARCHITECTURE.md),
   [`STATUS.md`](https://github.com/Raghav549/Peacock/blob/main/STATUS.md).
2. Check [`ROADMAP.md`](https://github.com/Raghav549/Peacock/blob/main/ROADMAP.md)
   for phase prerequisites.
3. **Language change?** Open a design issue first: syntax, semantics, typing
   rules, capability impact, failure modes, grammar delta, compatibility with
   existing `.सूत्र` files.

## Development loop

```bash
python3 --version                 # 3.11+
./bin/peacock test                # full regression suite
./bin/peacock check examples/*.सूत्र
# … your change …
./bin/peacock test
./bin/peacock bench               # if performance-sensitive
```

- **Zero third-party dependencies** — stdlib only. New deps need a design issue.
- Lint: flake8 (CI runs it — see `.github/workflows/python-package.yml`).
- Style: match the surrounding code; `./bin/peacock fmt` for `.सूत्र`.

## Pull requests

Use the PR template. Every PR needs:

- [ ] tests added/updated, `./bin/peacock test` green locally
- [ ] examples still `check` clean
- [ ] docs updated (`docs/`, spec, STATUS as applicable)
- [ ] language change → design issue linked with grammar delta
- [ ] benchmarks re-run for performance work

## Where to help now

| Area | Entry point |
| --- | --- |
| Self-hosting migration | `selfhost/`, `docs/compiler/bootstrap.md` |
| Linguist submission | `linguist/`, `docs/linguist.md` |
| Editor tooling | `editors/vscode/` |
| Executable grammar breadth | `peacock/vyakarana/`, roadmap phase notes |
| Native AOT coverage | `docs/native.md` |
| Examples & docs | `examples/`, `docs/` |

## Attribution & licensing

- [PEACOCK Public License 1.0](../../LICENSE.md) for expressly covered new material; [earlier and third-party notices](../../licenses/README.md) remain effective. New contributions require authorization from their rights holder.
- Keep legitimate authorship and history intact; don't rewrite git history.
- Corpus provenance (Aṣṭādhyāyī data): `peacock/vyakarana/data/PROVENANCE.md`.

**Next:** [Roadmap & Status](Roadmap-and-Status.md) · [Home](Home.md)
