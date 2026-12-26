#!/usr/bin/env bash
# Build the self-hosted x86-64 compiler and verify that it reproduces itself
# byte for byte.
#
#   seed ELF ----------------------------> stage1 -> stage2 -> stage3
#   C seed -> peacockc (C) -> stage0 (C) -> stage1 -> stage2 -> stage3
#
# The default uses the checked-in native seed and needs neither C nor Python.
# --c-seed starts from bootstrap/seed.c instead. Both routes must end in the same
# bytes, so each seed checks the other. --from uses any earlier sankalak binary.
#
# The checked-in seed is meant to be the bare fixed point (stage1) of the
# sources in this tree.  The default route reports whether it still is;
# --require-current-seed makes a stale seed an error (CI uses this), and
# tools/regenerate-seed.sh refreshes it.
#
# usage: tools/native-compiler.sh OUT-DIR [--require-current-seed | --c-seed | --from SANKALAK]
set -euo pipefail

usage() { echo "usage: tools/native-compiler.sh OUT-DIR [--require-current-seed | --c-seed | --from SANKALAK]" >&2; exit 2; }
root=$(cd "$(dirname "$0")/.." && pwd)
[ $# -ge 1 ] || usage
out=$1
mkdir -p "$out"
out=$(cd "$out" && pwd)
from=$out/seed-native
seed_check=
case "${2:-}" in
    ""|--require-current-seed) [ $# -le 2 ] || usage
        seed_check=${2:-report}
        gzip -dc "$root/bootstrap/native/sankalak-linux-x86_64.gz" > "$from"
        chmod +x "$from" ;;
    --c-seed) [ $# -eq 2 ] || usage; from= ;;
    --from) [ $# -eq 3 ] && [ -x "$3" ] || usage
        from=$(cd "$(dirname "$3")" && pwd)/$(basename "$3") ;;
    *) usage ;;
esac
src=$root/सङ्कलक
cc=${CC:-cc}

# The C route only: the compiler is larger and recurses deeper than the sandbox defaults allow.
limits=(-DINPUT_LIMIT='(4u*1024u*1024u)' -DP_MAX_OUTPUT='(16*1024*1024)'
        -DP_MAX_CALL_DEPTH=100000 -DP_MAX_STACK=1048576 -DPEACOCK_STEP_LIMIT=2000000000)
flags=(-std=c11 -O1 -I"$root/bootstrap" -I"$root/peacock/native" "${limits[@]}")
runtime=$root/peacock/native/runtime.c

core=(पदविभाग विस्तारः विन्यास अर्थ दशमलवरूपम् सङ्केतक उत्पादक निष्पाद्यम् सङ्कलनम् पुस्तकालयः)
library=(--library "$root/bootstrap/library.inc" --library "$root/bootstrap/grammar.inc")
runtime_modules=(आधारमूलम् आधारस्मृतिः आधारपाठः आधारसूची आधाररूपम् आधारयन्त्रम् आधारगणितम् आधारवर्गः)

# The generated Unicode tables are checked in.  The native build deliberately
# does not invoke a host-language generator or verifier; CI checks the checked-in
# tables separately when compatibility tooling is available.

if [ -n "$from" ]; then
    echo "== stage1 (built by a native binary, no C)"
    # Two rounds, so that an older compiler also reaches the fixed point. The older
    # compiler links its own embedded runtime into stage0; stage1 must take the
    # runtime from this source tree, or runtime edits would be silently ignored.
    (cd "$src" && "$from" आदेशः.सूत्र -o "$out/stage0" && "$out/stage0" --runtime ./ आदेशः.सूत्र -o "$out/stage1")
else
    echo "== C seed compiler"
    $cc "${flags[@]}" "$root/bootstrap/seed.c" "$runtime" -lm -o "$out/seed"
    "$out/seed" < "$root/bootstrap/compiler.सूत्र" > "$out/peacockc.c"
    $cc "${flags[@]}" "$out/peacockc.c" "$runtime" -lm -o "$out/peacockc"

    echo "== stage0 (compiler built through C)"
    {
        printf 'प्रकरण बीज\n'
        for module in "${core[@]}" बीज; do
            grep -v -E '^(प्रकरण|उपयोग) ' "$src/$module.सूत्र"
        done
    } > "$out/stage0.सूत्र"
    "$out/peacockc" < "$out/stage0.सूत्र" > "$out/stage0.c"
    $cc "${flags[@]}" "$out/stage0.c" "$runtime" -lm -o "$out/stage0"

    echo "== stage1 (first native ELF)"
    for module in आदेशः चालकः "${core[@]}" "${runtime_modules[@]}"; do
        printf '@@@ %s\n' "$module"
        cat "$src/$module.सूत्र"
    done > "$out/bundle"
    "$out/stage0" < "$out/bundle" > "$out/stage1.hex"
    tr -d '\n' < "$out/stage1.hex" | basenc --base16 -d > "$out/stage1"
    chmod +x "$out/stage1"
fi

echo "== bare fixed point (stage1 reproduces itself)"
(cd "$src" && "$out/stage1" आदेशः.सूत्र -o "$out/stage1-self")
cmp "$out/stage1" "$out/stage1-self"
if [ -n "$seed_check" ]; then
    if cmp -s "$out/seed-native" "$out/stage1"; then
        echo "seed: current (the checked-in seed is this bare fixed point, $(stat -c %s "$out/stage1") bytes)"
    elif [ "$seed_check" = --require-current-seed ]; then
        echo "seed: STALE - bootstrap/native/sankalak-linux-x86_64.gz is not the bare fixed point of सङ्कलक/;" >&2
        echo "      run tools/regenerate-seed.sh and commit the result" >&2
        exit 1
    else
        echo "seed: stale (an earlier compiler; run tools/regenerate-seed.sh to refresh it)"
    fi
fi

echo "== stage2 and stage3 (self-compiled, with the standard library)"
(cd "$src" && "$out/stage1" "${library[@]}" आदेशः.सूत्र -o "$out/stage2")
(cd "$src" && "$out/stage2" "${library[@]}" आदेशः.सूत्र -o "$out/stage3")

cmp "$out/stage2" "$out/stage3"
cp "$out/stage3" "$out/sankalak"
# मयूरः: the compiler plus the .बीज container (build, verify, compile and run protected source).
(cd "$src" && "$out/sankalak" "${library[@]}" मयूरः.सूत्र -o "$out/mayura")
echo "fixed point: $(stat -c %s "$out/sankalak") bytes -> $out/sankalak"
echo "protected-source driver: $(stat -c %s "$out/mayura") bytes -> $out/mayura"
