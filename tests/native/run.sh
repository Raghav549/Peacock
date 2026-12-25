#!/usr/bin/env bash
# Native-only regression runner. Pass a self-hosted सङ्कलक as the first argument.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
. "$root/tools/native-exec.sh"
compiler=${1:?"usage: tests/native/run.sh /path/to/sankalak [output-directory] [target]"}
out=${2:-"$root/build/native-tests"}
target=${3:-${PEACOCK_TARGET:-}}
mkdir -p "$out"
library=(--library "$root/bootstrap/library.inc")
target_args=()
if [ -n "$target" ]; then
    case "$target" in
        linux-x86_64|linux-aarch64|windows-x86_64|windows-arm64|macos-x86_64|macos-arm64) ;;
        *) echo "unknown target: $target" >&2; exit 2 ;;
    esac
    target_args=(--target "$target")
fi
case "$target" in
    windows-*) ext=.exe ;;
    *) ext= ;;
esac

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/symbol_registry.सूत्र" "${library[@]}" -o "$out/symbol_registry$ext"
(
    cd "$out"
    native_exec "./symbol_registry$ext"
)

native_exec "$compiler" "${target_args[@]}" "$root/tools/symbol_registry.सूत्र" "${library[@]}" -o "$out/symbol-registry$ext"
(
    cd "$out"
    native_exec "./symbol-registry$ext" verify
    test "$(native_exec "./symbol-registry$ext" count)" = "2185"
    test "$(native_exec "./symbol-registry$ext" family primes)" = "संख्या: 300"
    native_exec "./symbol-registry$ext" dump-json > symbol-registry.json
    cmp "$root/peacock/math/data/symbols.json" symbol-registry.json
)

# The dump is a native executable too: it emits every record for independent
# differential audits without embedding a host-language runtime.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/symbol_registry_dump.सूत्र" "${library[@]}" -o "$out/symbol_registry_dump$ext"
(
    cd "$out"
    native_exec "./symbol_registry_dump$ext" > symbol-registry-dump.txt
)
test "$(wc -l < "$out/symbol-registry-dump.txt")" -eq 2185

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/arguments.सूत्र" "${library[@]}" -o "$out/arguments$ext"
(
    cd "$out"
    native_exec "./arguments$ext" one "two words" "" > arguments.out
    printf 'arg:one\narg:two words\narg:\n' > arguments.expected
    cmp arguments.expected arguments.out
)

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/neural_roundtrip.सूत्र" "${library[@]}" -o "$out/neural_roundtrip$ext"
(
    cd "$out"
    native_exec "./neural_roundtrip$ext"
)

echo "native registry and neural regressions: ok ($target)"
