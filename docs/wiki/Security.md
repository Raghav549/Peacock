# Security & Capabilities

Native executables inherit OS permissions unless separately isolated. सङ्कलक checks source capability declarations and supports opt-in runtime flags `--sandbox`, `--grant` and `--root`; its userspace confinement is not an OS security boundary. The bootstrap VM rejects arbitrary byte-file paths and propagates compute grants to child calls only for the call's duration.

The bootstrap rejects arbitrary byte-file paths. See [backend-specific limits](../security/capabilities.md).

Review the [native code boundary](../../SECURITY.md) before executing compiled programs. Restricting compiler inputs does not restrict OS permissions at runtime.

[Home](Home.md) · [Runtime](Runtime.md) · [Contributing](Contributing.md)

Reference: [`docs/security/capabilities.md`](https://github.com/Raghav549/Peacock/blob/main/docs/security/capabilities.md)
· Policy: [`SECURITY.md`](https://github.com/Raghav549/Peacock/blob/main/SECURITY.md)

## Threat model in one paragraph

Reference VM programs run **without ambient authority** for protected calls. File access, compute,
display and network are unreachable unless three independent layers all say yes.
The sandbox root confines file operations; budgets bound resource exhaustion;
the verifier rejects malformed `.बीज` before execution.

## Reference VM: three layers (all required)

1. **Static** — a function must contain `अधिकार नाम;` in its *own body* to call a
   protected native. Capabilities are **not inherited by callees**.
2. **VM** — at dispatch, the executing frame's declared set ∩ the host's grants
   must cover the operation. Missing either ⇒ `PE4001`.
3. **Host** — `HostPolicy` gates file/presentation operations, enforces budgets
   and the sandbox root, and refuses to present with no backend (`PE4006`).

```text
उपयोग सञ्चय
कार्य मुख्य() -> एकक {
    अधिकार सञ्चय;                          // layer 1
    सञ्चय.निधिरचना("out/generated");
    सञ्चय.पाठ्यलेखन("out/generated/status.txt", "सिद्धम्");
}
```

```bash
./bin/peacock run app.सूत्र --grant सञ्चय    # layer 2+3
```

Neither side alone is sufficient: `--grant` without `अधिकार` fails the static
check; `अधिकार` without `--grant` fails at VM dispatch.

## The four capabilities (0.4)

| Grant | Domain |
| --- | --- |
| `गणना` | compute: training, gradients, agents |
| `सञ्चय` | storage: sandbox-rooted file read/write/mkdir |
| `दृश्य` | display: canvases, UI, presentation |
| `सञ्जाल` | network: HTTP hosts |

## Filesystem confinement

`सञ्चय.निधिरचना(पथ)` creates parents **inside the same sandbox root** as
read/write. Symlink escapes, traversal and absolute paths outside the root are
rejected. Confinement is best-effort and documented as such — it does not
eliminate all risk; budgets bound blast radius.

## Auditing your program

```bash
./bin/peacock audit app.सूत्र        # static capability report
./bin/peacock audit app.सूत्र --json
```

## Reporting

Security issues: use
[private advisories](https://github.com/Raghav549/Peacock/security/advisories/new)
— never a public issue.

**Next:** [CLI Reference](CLI-Reference.md) · [Contributing](Contributing.md)
