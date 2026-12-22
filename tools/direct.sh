#!/usr/bin/env bash
# Run from the repository root. The output directory must be new.
set -euo pipefail
vm=${1:?peacockvm path}
out=${2:?new directory}
mkdir "$out"
d=bootstrap/direct
run() { "$vm" --steps 1000000000 "$@"; }
compose() {
    cat bootstrap/compiler.सूत्र "$d/अष्टक.सूत्र" "$@" | run --run "$out/join.pkb"
}
compile() { run --output "$2" --run "$1" < "$3"; }
run --emit "$d/संयोजन.सूत्र" > "$out/join.pkb"
compose "$d/निर्देश.सूत्र" > "$out/compiler.सूत्र"
run --emit "$out/compiler.सूत्र" > "$out/seed.pkb"
compile "$out/seed.pkb" "$out/first.pkb" "$out/compiler.सूत्र"
cc="$out/direct.pkb"
compile "$out/first.pkb" "$cc" "$out/compiler.सूत्र"
cmp "$out/seed.pkb" "$cc"
cmp "$out/first.pkb" "$cc"
compile "$cc" "$out/rejoin.pkb" "$d/संयोजन.सूत्र"
cmp "$out/join.pkb" "$out/rejoin.pkb"
count=0
for f in examples/*.सूत्र; do
    name=$(basename "$f" .सूत्र)
    compile "$cc" "$out/$name.pkb" "$f"
    run --emit "$f" > "$out/reference.pkb"
    cmp "$out/reference.pkb" "$out/$name.pkb"
    count=$((count+1))
done
test "$count" -ge 23
echo "PKB fixed point and $count example images verified"
if printf 'कार्य मुख्य() { मुद्रय(१); }' | run --output "$out/error.pkb" --run "$cc"; then exit 1; fi
test ! -e "$out/error.pkb"
