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

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/binary64.सूत्र" "${library[@]}" -o "$out/binary64$ext"
(
    cd "$out"
    native_exec "./binary64$ext"
)

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/resume.सूत्र" "${library[@]}" -o "$out/resume$ext"
(
    cd "$out"
    rm -f resume-adam.ज्ञान resume-adam.ज्ञान.state resume-sgd.ज्ञान resume-sgd.ज्ञान.state
    native_exec "./resume$ext"
)

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/fractions.सूत्र" "${library[@]}" -o "$out/fractions$ext"
(
    cd "$out"
    native_exec "./fractions$ext"
)

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/tensor.सूत्र" "${library[@]}" -o "$out/tensor$ext"
(
    cd "$out"
    native_exec "./tensor$ext"
)

native_exec "$compiler" "${target_args[@]}" "$root/tests/native/security.सूत्र" "${library[@]}" -o "$out/security$ext"
(
    cd "$out"
    native_exec "./security$ext"
)

# Bitwise operators, the operating-system random source and the owner-only
# file writer that the cryptography library is built on.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/bitwise.सूत्र" "${library[@]}" -o "$out/bitwise$ext"
(
    cd "$out"
    rm -f द्वयङ्क-गुप्तम्.दत्त
    native_exec "./bitwise$ext"
    case "$target" in
        ""|linux-*|macos-*) test "$(ls -l द्वयङ्क-गुप्तम्.दत्त | cut -c1-10)" = "-rw-------" ;;
    esac
)

# गूढलेख: SHA-2, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519 and Ed25519
# against published known answers, plus the owner-only keyfile writer.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/cryptography.सूत्र" "${library[@]}" -o "$out/cryptography$ext"
(
    cd "$out"
    rm -f गूढलेख-परीक्षा.कुञ्चिका
    native_exec "./cryptography$ext"
    case "$target" in
        ""|linux-*|macos-*) test "$(ls -l गूढलेख-परीक्षा.कुञ्चिका | cut -c1-10)" = "-rw-------" ;;
    esac
)

# कुञ्चिका: the native signing tool end to end. A tampered file must fail with
# exit status 1 and an existing keyfile must never be overwritten.
native_exec "$compiler" "${target_args[@]}" "$root/tools/kunchika.सूत्र" "${library[@]}" -o "$out/kunchika$ext"
(
    cd "$out"
    rm -f kunchika-test.key kunchika-test.txt
    native_exec "./kunchika$ext" keygen kunchika-test.key > /dev/null
    printf 'सत्यमेव जयते\n' > kunchika-test.txt
    signature=$(native_exec "./kunchika$ext" sign kunchika-test.key kunchika-test.txt)
    test "${#signature}" -eq 128
    native_exec "./kunchika$ext" verify kunchika-test.key kunchika-test.txt "$signature" > /dev/null
    public=$(native_exec "./kunchika$ext" public kunchika-test.key | sed -n 's/^public  //p')
    native_exec "./kunchika$ext" verify "$public" kunchika-test.txt "$signature" > /dev/null
    printf 'x' >> kunchika-test.txt
    status=0
    native_exec "./kunchika$ext" verify kunchika-test.key kunchika-test.txt "$signature" > /dev/null || status=$?
    test "$status" -eq 1
    status=0
    native_exec "./kunchika$ext" keygen kunchika-test.key > /dev/null || status=$?
    test "$status" -eq 2

    # A private key is read only from a protected file.  The check is made by
    # the native runtime on the opened file; this harness only changes the
    # protection with the platform's own tool and observes the exit status.
    case "$target" in
        windows-*)
            MSYS2_ARG_CONV_EXCL='*' icacls kunchika-test.key | tee kunchika-acl.txt
            grep -q 'OWNER RIGHTS:(F)' kunchika-acl.txt
            test "$(grep -c ':(' kunchika-acl.txt)" -eq 1
            MSYS2_ARG_CONV_EXCL='*' icacls kunchika-test.key /grant 'Everyone:(R)' > /dev/null
            status=0
            native_exec "./kunchika$ext" sign kunchika-test.key kunchika-test.txt > kunchika-insecure.out || status=$?
            test "$status" -eq 2
            grep -q 'DACL' kunchika-insecure.out
            ;;
        *)
            chmod 644 kunchika-test.key
            status=0
            native_exec "./kunchika$ext" sign kunchika-test.key kunchika-test.txt > kunchika-insecure.out || status=$?
            test "$status" -eq 2
            grep -q 'रीतिः ०६०० अपेक्षिता' kunchika-insecure.out
            chmod 600 kunchika-test.key
            native_exec "./kunchika$ext" sign kunchika-test.key kunchika-test.txt > /dev/null
            rm -f kunchika-link.key
            ln -s kunchika-test.key kunchika-link.key
            status=0
            native_exec "./kunchika$ext" sign kunchika-link.key kunchika-test.txt > kunchika-link.out || status=$?
            test "$status" -eq 2
            grep -q 'सङ्केतबन्धः' kunchika-link.out
            # The owner-only writer must not create a file through a dangling link.
            rm -f kunchika-dangling.key kunchika-target.key
            ln -s kunchika-target.key kunchika-dangling.key
            status=0
            native_exec "./kunchika$ext" keygen kunchika-dangling.key > /dev/null || status=$?
            test "$status" -eq 2
            test ! -e kunchika-target.key
            rm -f kunchika-link.key kunchika-dangling.key
            ;;
    esac
)

echo "native registry, neural, binary64/resume, exact-rational, tensor, security, bitwise, cryptography, and signing-tool regressions: ok ($target)"
