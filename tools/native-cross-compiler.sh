#!/usr/bin/env bash
# Cross-build the self-hosted compiler for every supported target.
# This script is intentionally Linux x86-64 only: it is a build stage, not
# evidence that a non-host binary has executed.  Native execution happens in
# tools/native-target.sh on the corresponding GitHub Actions runner.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
if [ $# -ne 2 ]; then
    echo "usage: tools/native-cross-compiler.sh OUT-DIR COMMIT" >&2
    exit 2
fi
out=$1
commit=$2
case "$(uname -s):$(uname -m)" in
    Linux:x86_64|Linux:amd64|Linux:AMD64) ;;
    *) echo "cross-build must run on native Linux x86-64" >&2; exit 1 ;;
esac
mkdir -p "$out"
out=$(cd "$out" && pwd)

# Start with the checked-in native seed and perform the complete stage 0/1/2/3
# fixed-point build.  No C compiler or host-language interpreter is used here.
# --require-current-seed: the checked-in seed must be exactly the bare fixed
# point of the compiler sources at this commit, so the binary seed can never
# drift from the source it claims to come from.
gzip -dc "$root/bootstrap/native/sankalak-linux-x86_64.gz" > "$out/seed-bin"
chmod +x "$out/seed-bin"
"$out/seed-bin" "$root/tools/native-compiler.सूत्र" -o "$out/native-compiler"
"$out/native-compiler" "$out/bootstrap" --require-current-seed
compiler=$out/bootstrap/sankalak

# Keep the target compilers free of the optional portable library.  Tests pass
# that library explicitly when they need it; the compiler itself only needs its
# embedded runtime modules.  This also makes self-compilation reproducible on
# every target without a host-language generated include.
targets=(linux-x86_64 linux-aarch64 windows-x86_64 windows-arm64 macos-x86_64 macos-arm64)
for target in "${targets[@]}"; do
    case "$target" in
        windows-*) name=sankalak.exe ;;
        *) name=sankalak ;;
    esac
    mkdir -p "$out/$target"
    echo "== cross-build $target"
    (cd "$root/सङ्कलक" && "$compiler" --runtime ./ --target "$target" \
        आदेशः.सूत्र -o "$out/$target/$name")
    test -s "$out/$target/$name"
done

# The manifest is deliberately plain text so every runner can verify it with
# the platform's standard SHA-256 utility, without Python or a new dependency.
manifest=$out/SHA256SUMS
: > "$manifest"
for target in "${targets[@]}"; do
    case "$target" in
        windows-*) name=sankalak.exe ;;
        *) name=sankalak ;;
    esac
    (cd "$out" && sha256sum "$target/$name") >> "$manifest"
done

printf 'commit=%s\n' "$commit" > "$out/provenance.txt"
printf 'source=%s\n' "$root" >> "$out/provenance.txt"
printf 'native-seed=%s\n' "$root/bootstrap/native/sankalak-linux-x86_64.gz" >> "$out/provenance.txt"
printf 'cross-build-host=%s:%s\n' "$(uname -s)" "$(uname -m)" >> "$out/provenance.txt"
printf 'native-execution=required-on-each-target-runner\n' >> "$out/provenance.txt"

echo "cross-built $((${#targets[@]})) target compilers"
cat "$manifest"
