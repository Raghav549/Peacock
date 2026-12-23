#!/usr/bin/env bash
# Build the self-hosted x86-64 compiler from the C seed and verify that it
# reproduces itself byte for byte.
#
#   C seed -> peacockc (C) -> stage0 (C) -> stage1 (ELF) -> stage2 -> stage3
#
# A C compiler is needed only for the first two arrows. stage1 and later are
# static ELF programs produced by the Peacock compiler itself. stage1 must
# reproduce itself; stage2 adds the standard library (--library) and must
# reproduce itself too.
#
# usage: tools/native-compiler.sh OUT-DIR
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
out=${1:?usage: tools/native-compiler.sh OUT-DIR}
src=$root/सङ्कलक
cc=${CC:-cc}
mkdir -p "$out"
out=$(cd "$out" && pwd)

# The compiler is larger and recurses deeper than the sandbox defaults allow.
limits=(-DINPUT_LIMIT='(4u*1024u*1024u)' -DP_MAX_OUTPUT='(16*1024*1024)'
        -DP_MAX_CALL_DEPTH=100000 -DP_MAX_STACK=1048576 -DPEACOCK_STEP_LIMIT=2000000000)
flags=(-std=c11 -O1 -I"$root/bootstrap" -I"$root/peacock/native" "${limits[@]}")
runtime=$root/peacock/native/runtime.c

core=(पदविभाग विस्तारः विन्यास अर्थ दशमलवरूपम् सङ्केतक उत्पादक निष्पाद्यम् सङ्कलनम् पुस्तकालयः)
library=(--library "$root/bootstrap/library.inc" --library "$root/bootstrap/grammar.inc")
runtime_modules=(आधारमूलम् आधारस्मृतिः आधारपाठः आधारसूची आधाररूपम् आधारयन्त्रम् आधारगणितम् आधारवर्गः)

# The generated Unicode tables are checked in; verify them when Python is present.
if command -v python3 >/dev/null; then
    python3 "$root/tools/generate_native_unicode.py" --check
fi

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
for module in आदेशः "${core[@]}" "${runtime_modules[@]}"; do
    printf '@@@ %s\n' "$module"
    cat "$src/$module.सूत्र"
done > "$out/bundle"
"$out/stage0" < "$out/bundle" > "$out/stage1.hex"
tr -d '\n' < "$out/stage1.hex" | basenc --base16 -d > "$out/stage1"
chmod +x "$out/stage1"

echo "== bare fixed point (stage1 reproduces itself)"
(cd "$src" && "$out/stage1" आदेशः.सूत्र -o "$out/stage1-self")
cmp "$out/stage1" "$out/stage1-self"

echo "== stage2 and stage3 (self-compiled, with the standard library)"
(cd "$src" && "$out/stage1" "${library[@]}" आदेशः.सूत्र -o "$out/stage2")
(cd "$src" && "$out/stage2" "${library[@]}" आदेशः.सूत्र -o "$out/stage3")

cmp "$out/stage2" "$out/stage3"
cp "$out/stage3" "$out/sankalak"
echo "fixed point: $(stat -c %s "$out/sankalak") bytes -> $out/sankalak"
