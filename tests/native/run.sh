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

# रूपान्तरकः: single-head transformer block on the autodiff tape (embedding
# gather, transpose, scaled causal attention, FFN), trained end to end.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/transformer.सूत्र" "${library[@]}" -o "$out/transformer$ext"
(
    cd "$out"
    native_exec "./transformer$ext"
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

# सञ्चय.नामान्तरणम्: atomic renameat2/MoveFileExW replace used by the replay
# state writer; the replaced file keeps owner-only mode on POSIX targets.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/rename.सूत्र" "${library[@]}" -o "$out/rename$ext"
(
    cd "$out"
    rm -f नामान्तरण-अस्थायी.txt नामान्तरण-लक्ष्य.txt नामान्तरण-अन्य.txt
    native_exec "./rename$ext"
    case "$target" in
        ""|linux-*|macos-*) test "$(ls -l नामान्तरण-लक्ष्य.txt | cut -c1-10)" = "-rw-------" ;;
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

# प्राचीनगणितम् numeral systems: Sanskrit cardinal words (generator/parser
# round trip), positional digit scripts, Brahmi/Kharoshthi additive numerals,
# Roman and bhūta-saṅkhyā words, the Katapayadi inverse and Pandulipi fractions.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/numerals.सूत्र" "${library[@]}" -o "$out/numerals$ext"
(cd "$out" && native_exec "./numerals$ext")

# Source numeral literals: positional digits in the other Indic scripts
# (Bengali, Tamil, Telugu, Kannada) and Brahmi/Kharoshthi additive signs
# lex to plain integer tokens in both the native and Python lexers.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/numeral-literals.सूत्र" "${library[@]}" -o "$out/numeral-literals$ext"
(cd "$out" && native_exec "./numeral-literals$ext")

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
) || { echo "beej tool section failed"; exit 1; }

# तन्त्रजाल keeps its own SHA-256 because the Python reference still executes that module and
# cannot run गूढलेख; until that path is retired, the two digests are held equal here.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/digest_parity.सूत्र" "${library[@]}" -o "$out/digest_parity$ext"
(
    cd "$out"
    native_exec "./digest_parity$ext" > digest-parity.out
    grep -q "(204 " digest-parity.out
)

# प्रक्रिया.धावनम् (fork/execve/wait4 on Unix, CreateProcessW on Windows),
# सञ्चय.गुप्तनिष्पाद्यलेखन and सञ्चय.लोपः: the test starts itself as a child and checks
# arguments (including spaces and an empty argument), exit statuses, a missing executable
# and the owner-only executable copy on every target.
native_exec "$compiler" "${target_args[@]}" "$root/tests/native/process.सूत्र" "${library[@]}" -o "$out/process$ext"
(
    cd "$out"
    rc=0
    native_exec "./process$ext" "./process$ext" > process.out 2> process.err || rc=$?
    if [ "$rc" -ne 0 ] || ! grep -q '^process: ok (26 checks)$' process.out; then
        echo "--- process test failed (exit $rc); its output follows ---"
        cat process.out process.err
        exit 1
    fi
)

# मयूरः: build, verify, compile and run protected source natively.  The driver is the
# compiler plus the बीजकोश container in one executable; the source in an artifact is
# authenticated (and decrypted) in memory and never written to disk.
native_exec "$compiler" "${target_args[@]}" "$root/सङ्कलक/मयूरः.सूत्र" "${library[@]}" --library "$root/bootstrap/grammar.inc" -o "$out/mayura$ext"
(
    cd "$out"
    rm -rf mayura-test
    mkdir mayura-test
    cp -R "$root/tests/native/mayura" mayura-test/source
    cd mayura-test
    mayura=../mayura$ext
    beej=../beej$ext
    native_exec "$beej" passphrase pass.txt > /dev/null
    native_exec "$beej" passphrase wrong.txt > /dev/null
    native_exec "../kunchika$ext" keygen sign.key > /dev/null
    native_exec "../kunchika$ext" keygen other.key > /dev/null

    # An unsigned, unencrypted artifact: three source modules travel inside it.
    native_exec "$mayura" build source/entry.सूत्र -o plain.beej > build.out
    grep -q '3 source modules' build.out
    native_exec "$mayura" verify plain.beej > /dev/null
    # A signed and encrypted artifact with a sequence number.
    native_exec "$mayura" build source/entry.सूत्र -o sealed.beej --name app --sequence 5 \
        --iterations 2000 --passphrase-file pass.txt --key sign.key > /dev/null
    native_exec "$beej" inspect sealed.beej > inspect.out
    grep -q '^version   3$' inspect.out
    grep -q '^encrypted yes$' inspect.out
    grep -q '^signed    yes$' inspect.out
    # The source directory is moved away before anything is compiled from the artifacts.
    rm -rf ../mayura-source
    mv source ../mayura-source
    native_exec "$mayura" verify sealed.beej --passphrase-file pass.txt --trust sign.key \
        --require-signature --name app --min-sequence 5 > /dev/null

    # Every refusal is status 1 and leaves no executable behind.
    refuse() {
        status=0
        native_exec "$mayura" "$@" > refuse.out || status=$?
        test "$status" -eq 1
        grep -q "^mayura: rejected: " refuse.out
    }
    refuse verify sealed.beej
    refuse verify sealed.beej --passphrase-file wrong.txt
    refuse verify sealed.beej --passphrase-file pass.txt --trust other.key
    refuse verify sealed.beej --passphrase-file pass.txt --min-sequence 6
    refuse verify sealed.beej --passphrase-file pass.txt --name other
    refuse verify plain.beej --require-signature
    refuse compile plain.beej --trust sign.key -o refused-program
    test ! -e refused-program
    test ! -e refused-program.exe
    head -c 700 sealed.beej > truncated.beej
    refuse verify truncated.beej --passphrase-file pass.txt
    cp sealed.beej appended.beej
    printf 'x' >> appended.beej
    refuse verify appended.beej --passphrase-file pass.txt
    # An artifact of the legacy pipeline holds compiled JSON, not source: explicit refusal.
    refuse verify ../beej-fixtures/v1.beej
    grep -q 'PE5017' refuse.out
    refuse verify ../beej-fixtures/v2-signed.beej
    grep -q 'PE5017' refuse.out

    # compile: the artifact becomes an ordinary executable for this target.
    native_exec "$mayura" compile sealed.beej --passphrase-file pass.txt --trust sign.key -o "program$ext" > /dev/null
    status=0
    native_exec "./program$ext" one two > program.out || status=$?
    test "$status" -eq 9
    grep -q '^मयूरः 42 \[one|two\]$' program.out
    grep -q '^ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad$' program.out

    # run: compile to an owner-only temporary executable, start it, pass its exit status on,
    # remove it.  Not implemented for the Windows targets (PE5016, status 2, nothing left).
    status=0
    native_exec "$mayura" run sealed.beej --passphrase-file pass.txt --trust sign.key -- alpha > run.out || status=$?
    case "$ext" in
        .exe)
            test "$status" -eq 2
            grep -q 'not implemented on Windows' run.out
            ;;
        *)
            test "$status" -eq 8
            grep -q '^मयूरः 42 \[alpha\]$' run.out
            status=0
            native_exec "$mayura" run plain.beej > run.out || status=$?
            test "$status" -eq 7
            ;;
    esac
    test -z "$(find . -name '.mayura-*')"

    # Stored replay state: the highest accepted sequence per artifact name is remembered in an
    # owner-only file; an older artifact is refused afterwards without any --min-sequence.
    native_exec "$mayura" build ../mayura-source/entry.सूत्र -o newer.beej --name app --sequence 6 \
        --iterations 2000 --passphrase-file pass.txt --key sign.key > /dev/null
    native_exec "$beej" state replay.state > /dev/null
    native_exec "$mayura" verify sealed.beej --passphrase-file pass.txt --trust sign.key --state replay.state > /dev/null
    native_exec "$mayura" verify newer.beej --passphrase-file pass.txt --trust sign.key --state replay.state > /dev/null
    native_exec "$mayura" verify newer.beej --passphrase-file pass.txt --trust sign.key --state replay.state > /dev/null
    refuse verify sealed.beej --passphrase-file pass.txt --trust sign.key --state replay.state
    grep -q 'PE5014' refuse.out
    status=0
    native_exec "$beej" verify --passphrase-file pass.txt --state replay.state sealed.beej > refuse.out || status=$?
    test "$status" -eq 1
    grep -q 'PE5014' refuse.out
    # Without the state file the older artifact is still valid: the refusal came from the state.
    native_exec "$mayura" verify sealed.beej --passphrase-file pass.txt --trust sign.key > /dev/null
    # An unauthenticated artifact cannot move the state, a legacy version has no sequence,
    # and a missing state file is an error rather than an empty state.
    refuse verify plain.beej --state replay.state
    grep -q 'PE5011' refuse.out
    refuse verify ../beej-fixtures/v2-signed.beej --trust sign.key --state replay.state
    status=0
    native_exec "$mayura" verify newer.beej --passphrase-file pass.txt --state absent.state > /dev/null || status=$?
    test "$status" -ne 0
    test ! -e absent.state

    # A small-order public key is never a trust root (usage error, status 2), and the forged
    # signature that the identity key would accept for every message is refused.
    identity=0100000000000000000000000000000000000000000000000000000000000000
    for tool in "$mayura" "$beej"; do
        status=0
        native_exec "$tool" verify sealed.beej --passphrase-file pass.txt --trust "$identity" > small-order.out || status=$?
        test "$status" -eq 2
    done
    printf 'm' > forged.txt
    status=0
    native_exec "../kunchika$ext" verify "$identity" forged.txt \
        edc876d6831fd2105d0b4389ca2e283166469289146e2ce06faefe98b22548df0500000000000000000000000000000000000000000000000000000000000000 > /dev/null || status=$?
    test "$status" -eq 1

    # `beej migrate` re-seals an authenticated older artifact as version 3 without writing
    # its payload; an encrypted one is not migrated to plaintext.
    native_exec "$beej" migrate --key sign.key --sequence 2 ../beej-fixtures/v1.beej migrated.beej > /dev/null
    native_exec "$beej" open --trust sign.key --require-signature --min-sequence 2 migrated.beej migrated.out > /dev/null
    cmp ../beej-fixtures/payload.json migrated.out
    status=0
    native_exec "$beej" migrate ../beej-fixtures/v2-encrypted.beej refused.beej > /dev/null || status=$?
    test "$status" -eq 2
    test ! -e refused.beej
) || { echo "mayura driver section failed"; exit 1; }

# assistant-train: the native frequency-model trainer must reproduce the
# checked-in assistant/model.tsv from the tracked .सूत्र files byte for byte
# (this is also what the Native release workflow checks).
native_exec "$compiler" "${target_args[@]}" "$root/tools/assistant-train.सूत्र" -o "$out/assistant-train$ext"
(
    cd "$root"
    sutra_files=()
    while IFS= read -r -d '' sutra_file; do sutra_files+=("$sutra_file"); done < <(git ls-files -z -- '*.सूत्र')
    native_exec "$out/assistant-train$ext" "$out/model-check.tsv" "${sutra_files[@]}" > "$out/assistant-train.out"
    cmp "$root/assistant/model.tsv" "$out/model-check.tsv"
)

# सहायक: the native assistant (peacock-sahayak) end to end — the packer
# embeds weights/head/model as data.inc, the CLI modes answer on stdin, the
# MCP server speaks JSON-RPC over stdio lines, and assistant-fit fine-tunes
# the head on a small corpus with the same formats and exits as the retired
# C tools.  All of it is PEACOCK source compiled by sankalak; no C, no Python.
native_exec "$compiler" "${target_args[@]}" "$root/tools/assistant-pack.सूत्र" -o "$out/assistant-pack$ext"
(
    cd "$out"
    native_exec "./assistant-pack$ext" assistant-data.inc "$root/assistant/weights.inc" "$root/assistant/head.inc" "$root/assistant/model.tsv" > assistant-pack.out
    grep -q '172 vocab' assistant-pack.out
    test -s assistant-data.inc
)
native_exec "$compiler" "${target_args[@]}" "$root/सङ्कलक/सहायक.सूत्र" --library "$out/assistant-data.inc" "${library[@]}" --library "$root/bootstrap/grammar.inc" -o "$out/peacock-sahayak$ext"
native_exec "$compiler" "${target_args[@]}" "$root/tools/assistant-fit.सूत्र" --library "$out/assistant-data.inc" -o "$out/assistant-fit$ext"
(
    cd "$out"
    sahayak="./peacock-sahayak$ext"
    # fix: a semicolon is inserted before the trailing comment.
    printf 'कार्य मुख्य() {\n    मुद्रय("test") // comment\n}\n' > fix-in.txt
    native_exec "$sahayak" fix < fix-in.txt > fix-out.txt
    grep -q 'मुद्रय("test"); // comment' fix-out.txt
    # suggest and neural: corpus lines through the cursor; neural is exact.
    printf 'मुद्र' | native_exec "$sahayak" suggest > suggest-out.txt
    grep -q '^मुद्र' suggest-out.txt
    printf 'कार्य मुख' | native_exec "$sahayak" neural > neural-out.txt
    grep -qx 'कार्य मुख्य() -> एकक {' neural-out.txt
    # CLI refusals: no mode and an unknown mode are status 2.
    status=0
    native_exec "$sahayak" < /dev/null > /dev/null 2>&1 || status=$?
    test "$status" -eq 2
    status=0
    printf 'x' | native_exec "$sahayak" bogus > /dev/null 2>&1 || status=$?
    test "$status" -eq 2
    # MCP over stdio: replies are flushed per line; a notification (valid
    # request without id) gets no reply; malformed JSON is -32700 and the
    # stream recovers on the next line.
    cat > mcp-in.txt <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"initialize"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"ping"}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"check","arguments":{"source":"प्रकरण प्रोग्र\nकार्य मुख्य() -> एकक { प्रत्यानय; }"}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check","arguments":{"source":"कार्य मुख्य() {\n    मुद्रय(\"x\") // comment\n}\n"}}}
{bad json}
{"jsonrpc":"2.0","id":"ok","method":"ping"}
EOF
    native_exec "$sahayak" mcp < mcp-in.txt > mcp-out.txt 2> mcp-err.txt
    test ! -s mcp-err.txt
    test "$(wc -l < mcp-out.txt)" -eq 7
    grep -q '"protocolVersion":"2025-06-18"' mcp-out.txt
    grep -q '"name":"check"' mcp-out.txt
    grep -q '"name":"neural"' mcp-out.txt
    grep -q '"id":3,"result":{}' mcp-out.txt
    grep -q 'Accepted by the native PEACOCK compiler' mcp-out.txt
    grep -q '"id":5,"result":{"isError":true' mcp-out.txt
    grep -q '"code":-32700' mcp-out.txt
    grep -q '"id":"ok","result":{}' mcp-out.txt
    # fit: tiny corpus, exact stats shape, head.inc format, determinism,
    # and the C tool's exit codes (2 usage, 1 missing file).
    cat > fit-train.txt <<'EOF'
कार्य मुख्य() -> एकक {
    स्थापय क = १;
    मुद्रय(क);
}
कार्य वर्गः(क: पूर्णाङ्क) -> पूर्णाङ्क {
    प्रत्यानय क * क;
}
EOF
    cat > fit-val.txt <<'EOF'
कार्य मुख्य() -> एकक {
    स्थापय क = २;
    मुद्रय(क);
}
EOF
    native_exec "./assistant-fit$ext" fit-train.txt -- fit-val.txt > fit-out.txt 2> fit-err.txt
    grep -q 'validation tokens$' fit-err.txt
    grep -q '^base loss ' fit-err.txt
    grep -q '^adapted loss ' fit-err.txt
    grep -qx '#define ADAPTED_SCALE S20' fit-out.txt
    test "$(wc -l < fit-out.txt)" -eq 347
    native_exec "./assistant-fit$ext" fit-train.txt -- fit-val.txt > fit-out2.txt 2>/dev/null
    cmp fit-out.txt fit-out2.txt
    status=0
    native_exec "./assistant-fit$ext" fit-train.txt > /dev/null 2>&1 || status=$?
    test "$status" -eq 2
    status=0
    native_exec "./assistant-fit$ext" -- fit-val.txt > /dev/null 2>&1 || status=$?
    test "$status" -eq 2
    status=0
    native_exec "./assistant-fit$ext" absent.txt -- fit-val.txt > /dev/null 2> fit-miss.err || status=$?
    test "$status" -eq 1
    grep -q '^absent.txt: No such file or directory$' fit-miss.err
) || { echo "assistant section failed"; exit 1; }

echo "native registry, neural, binary64/resume, exact-rational, tensor, security, bitwise, integer, serialization, cryptography, memory-wipe, differential, signing-tool, artifact, digest-parity, process, assistant, and protected-source driver regressions: ok ($target)"
