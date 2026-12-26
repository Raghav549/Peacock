#!/usr/bin/env bash
# Regenerate the checked-in native seed from the compiler sources in this tree.
#
# The seed, bootstrap/native/sankalak-linux-x86_64.gz, is the bare fixed point
# of सङ्कलक/: the compiler without the standard library, compiled by itself
# until the output stops changing (stage1 == stage1-self in
# tools/native-compiler.सूत्र, seed-built below).
#
#   1. build with the current seed (or with --c-seed: through bootstrap/seed.c
#      and a C compiler, which involves no earlier PEACOCK binary);
#   2. store stage1 with `gzip -9n` (no name, no timestamp: the bytes depend
#      only on stage1);
#   3. build again from the new seed with --require-current-seed and check that
#      the full compiler is byte-identical to the one from step 1.
#
# With --c-seed the new seed is derived from C source and PEACOCK source only,
# which is how anyone can check that the binary seed contains nothing that the
# sources do not.
#
# usage: tools/regenerate-seed.sh WORK-DIR [--c-seed]
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: tools/regenerate-seed.sh WORK-DIR [--c-seed]" >&2; exit 2; }
work=$1
route=()
case "${2:-}" in
    "") ;;
    --c-seed) route=(--c-seed) ;;
    *) echo "usage: tools/regenerate-seed.sh WORK-DIR [--c-seed]" >&2; exit 2 ;;
esac
mkdir -p "$work"
work=$(cd "$work" && pwd)
seed=$root/bootstrap/native/sankalak-linux-x86_64.gz

gzip -dc "$root/bootstrap/native/sankalak-linux-x86_64.gz" > "$work/seed-bin"
chmod +x "$work/seed-bin"
"$work/seed-bin" "$root/tools/native-compiler.सूत्र" -o "$work/native-compiler"
"$work/native-compiler" "$work/first" "${route[@]}"
gzip -9n -c "$work/first/stage1" > "$work/seed.gz"
if cmp -s "$work/seed.gz" "$seed"; then
    echo "the checked-in seed is already current"
else
    cp "$work/seed.gz" "$seed"
    echo "wrote $seed"
fi
"$work/native-compiler" "$work/second" --require-current-seed
cmp "$work/first/sankalak" "$work/second/sankalak"
echo "seed: $(stat -c %s "$seed") bytes compressed, $(stat -c %s "$work/first/stage1") bytes, sha256 $(sha256sum "$seed" | cut -d' ' -f1)"
echo "compiler from the new seed is identical: $(stat -c %s "$work/second/sankalak") bytes, sha256 $(sha256sum "$work/second/sankalak" | cut -d' ' -f1)"
