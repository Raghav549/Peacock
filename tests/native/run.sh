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

# Base-16 and base-2 literals, the modular operator words (चक्रयोग, चक्रान्तर,
# चक्रगुण, शून्यगति, वामावर्त, दक्षिणावर्त) and the सूक्ष्माङ्क machine-word library,
# against vectors from an independent reference (tests/fixtures/integer).
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/integer.सूत्र" "${library[@]}" -o "$out/integer$ext"
(cd "$out" && native_exec "./integer$ext")

# अष्टकक्रम: fixed-width, variable-length and length-prefixed encodings with
# hand-computed bytes, 28 rejections, 4000 round trips, and the memory operations.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/serialization.सूत्र" "${library[@]}" -o "$out/serialization$ext"
(cd "$out" && native_exec "./serialization$ext")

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

# प्रक्रिया.स्मृतिमार्जनम्(): wiping free memory and the dead stack must leave
# live data, the free lists and the callers' frames intact, on every target.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/wipe.सूत्र" "${library[@]}" -o "$out/wipe$ext"
(cd "$out" && native_exec "./wipe$ext")

# गूढलेख against 452 seeded cases whose expected values were computed by
# independent implementations (tests/fixtures/crypto/generate.py).  Only the
# checked-in fixture file is read here; no other language runs.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/differential.सूत्र" "${library[@]}" -o "$out/differential$ext"
(
    cd "$out"
    rm -rf crypto-fixtures
    mkdir crypto-fixtures
    cp "$root/tests/fixtures/crypto/differential.txt" crypto-fixtures/
    native_exec "./differential$ext" | tee differential.out
    grep -q "(452 " differential.out
)

# बीजकोश: the native `.बीज` container.  Versions 1 and 2 must equal the legacy
# writer byte for byte (checked-in fixtures); version 3 must equal the
# independent reference and reject modified, truncated, reordered, spliced
# and replayed artifacts.  Only the fixtures are read; no other language runs.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/artifact.सूत्र" "${library[@]}" -o "$out/artifact$ext"
(
    cd "$out"
    rm -rf beej-fixtures
    mkdir beej-fixtures
    cp "$root"/tests/fixtures/beej/*.beej "$root/tests/fixtures/beej/payload.json" "$root/tests/fixtures/beej/source.txt" beej-fixtures/
    native_exec "./artifact$ext"
)

# बीज: the native artifact tool end to end, with a generated passphrase file
# and key file (both owner-only, both checked by the runtime before use).
native_exec "$compiler" "${target_args[@]}" "$root/tools/beej.सूत्र" "${library[@]}" -o "$out/beej$ext"
(
    cd "$out"
    rm -f beej-test.pass beej-test.key beej-test.beej beej-test.out beej-legacy.beej beej-legacy.out beej-tampered.beej
    native_exec "./beej$ext" passphrase beej-test.pass > /dev/null
    native_exec "./kunchika$ext" keygen beej-test.key > /dev/null
    native_exec "./beej$ext" seal --lines --name source.sutra --sequence 7 --iterations 2000 \
        --passphrase-file beej-test.pass --key beej-test.key beej-fixtures/source.txt beej-test.beej > /dev/null
    native_exec "./beej$ext" inspect beej-test.beej > beej-inspect.out
    grep -q '^version   3$' beej-inspect.out
    grep -q '^records   4 lines$' beej-inspect.out
    native_exec "./beej$ext" verify --passphrase-file beej-test.pass --trust beej-test.key \
        --require-signature --name source.sutra --min-sequence 7 beej-test.beej > /dev/null
    native_exec "./beej$ext" open --passphrase-file beej-test.pass beej-test.beej beej-test.out > /dev/null
    cmp beej-fixtures/source.txt beej-test.out
    # Rollback, missing passphrase, wrong name and a flipped byte are all refused with status 1.
    for refusal in "--passphrase-file beej-test.pass --min-sequence 8" "--name other.sutra --passphrase-file beej-test.pass" "--require-signature"; do
        status=0
        # shellcheck disable=SC2086
        native_exec "./beej$ext" verify $refusal beej-test.beej > /dev/null || status=$?
        test "$status" -eq 1
    done
    cp beej-test.beej beej-tampered.beej
    printf 'x' >> beej-tampered.beej
    status=0
    native_exec "./beej$ext" verify --passphrase-file beej-test.pass beej-tampered.beej > /dev/null || status=$?
    test "$status" -eq 1
    # Recovered plaintext of an encrypted artifact is never written over an existing file.
    status=0
    native_exec "./beej$ext" open --passphrase-file beej-test.pass beej-test.beej beej-test.out > /dev/null || status=$?
    test "$status" -eq 2
    # The legacy (version 2) writer and reader remain available.
    native_exec "./beej$ext" seal --legacy --key beej-test.key beej-fixtures/payload.json beej-legacy.beej > /dev/null
    native_exec "./beej$ext" open --trust beej-test.key beej-legacy.beej beej-legacy.out > /dev/null
    cmp beej-fixtures/payload.json beej-legacy.out
)

echo "native registry, neural, binary64/resume, exact-rational, tensor, security, bitwise, integer, serialization, cryptography, memory-wipe, differential, signing-tool, and artifact regressions: ok ($target)"
