# Differential benchmark: VM vs native AOT

## Linux sample at 0b8d8d6

[Raw measurements](../../benchmarks/differential-0b8d8d6.json) from a clean checkout on CPython 3.12.14 and GCC 14.2.0 gave a 7.4173 s VM median and a 0.2513 s native median. Both printed checksum 40354591. The 29.5× ratio excludes compilation and applies only to this integer workload. Other verification jobs shared the machine. Use the command below in a fresh checkout to avoid replacing the older report.

## Earlier baseline

For native comparisons, use identical source bytes and compare stdout and exit status separately from generated C. Include the C compiler version and distinguish cold seed builds from compilation with an existing peacockc. The historical timings below measure their original workloads.

One program, two backends: the Python reference VM and the `peacock native`
C11 AOT executable. The checked-in result is
[`benchmarks/differential-vm-native.json`](../../benchmarks/differential-vm-native.json);
regenerate it with:

```bash
python3 benchmarks/differential.py
```

## Program and inputs

| Field | Value |
|---|---|
| Source | `benchmarks/differential_kernel.सूत्र` (20 lines, 986 bytes) |
| Workload | 10,000 outer × 10 inner integer mixing iterations (checksum kernel, integer-only so both backends print byte-identical output) |
| Max steps | 100,000,000 (VM `--max-steps` and native `p_runtime_init`) |
| Samples | VM: 3 runs (median); native: 7 runs (median, build timed separately) |

## Environment (from the checked-in JSON)

| Field | Value |
|---|---|
| Machine | Linux x86_64, 2 CPUs, 4.1 GB RAM, no GPU |
| Python | CPython 3.11.2 |
| C compiler | `cc (Debian 12.2.0-14+deb12u1) 12.2.0` |
| Flags | `-std=c11 -O2 -Wall -Wextra -Werror` |
| Commit | see `environment.git_commit` in the JSON |

## Result (2026-12-15)

| Backend | Median wall time | Notes |
|---|---|---|
| Python VM | ~2.07 s | plus ~2 ms compile |
| Native executable | ~0.055 s | plus ~0.50 s one-time C build |
| **Speedup (run time)** | **≈ 38×** | native is faster on this kernel |

Stdout is byte-identical on both backends
(`checksum: 40354591`, SHA-256 recorded in the JSON); the script fails if
the outputs diverge.

## Reading honestly

* This is **one integer-heavy kernel on one machine**, not a language-wide
  claim. The regular `peacock bench` suite covers VM-side compiler/VM/render
  performance; programs that stress Python-hosted natives (colour, tensors,
  PNG) are not AOT-compilable and are out of this comparison's scope.
* Native execution excludes the one-time C build (recorded separately as
  `build_seconds`); including it, native still wins after ~10 runs.
* If a future program makes native **slower** than the VM, publish that row
  here too — both columns are always recorded.
* Absolute numbers vary with load; compare medians from the same JSON
  generation run rather than mixing runs.
