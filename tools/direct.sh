#!/usr/bin/env bash
# Run from the repository root. The output directory must be new.
# Optional third argument: a sankalak binary used to build the native
# standalone checker (tools/test-standalone.सूत्र); on Linux x86-64 the
# checked-in seed is extracted and used when it is omitted.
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
compile "$cc" "$out/ranges.pkb" "$d/प्रत्याहारपरीक्षा.सूत्र"
run --run "$out/ranges.pkb" > "$out/ranges.txt"
test "$(wc -l < "$out/ranges.txt")" -eq 546
test "$(grep -c ' -$' "$out/ranges.txt")" -eq 245
compile "$cc" "$out/roles.pkb" "$d/कारकपरीक्षा.सूत्र"
run --run "$out/roles.pkb"
count=0
for f in examples/*.सूत्र; do
    name=$(basename "$f" .सूत्र)
    compile "$cc" "$out/$name.pkb" "$f"
    run --emit "$f" > "$out/reference.pkb"
    cmp "$out/reference.pkb" "$out/$name.pkb"
    count=$((count+1))
done
test "$count" -ge 24
echo "PKB fixed point and $count example images verified"
if printf 'कार्य मुख्य() { मुद्रय(१); }' | run --output "$out/error.pkb" --run "$cc"; then exit 1; fi
test ! -e "$out/error.pkb"

compose "$d/विण्डोज.सूत्र" "$d/यन्त्र.सूत्र" > "$out/windows.सूत्र"
compile "$cc" "$out/windows.pkb" "$out/windows.सूत्र"
compose "$d/लिनक्स.सूत्र" "$d/यन्त्र.सूत्र" > "$out/linux.सूत्र"
compile "$cc" "$out/linux.pkb" "$out/linux.सूत्र"
targets() {
    compile "$out/linux.pkb" "$out/$1.elf" "$2"
    compile "$out/windows.pkb" "$out/$1.exe" "$2"
}
targets sum "$d/वर्गयोग.सूत्र"
targets hello examples/hello.सूत्र
targets recursion "$d/पुनरावृत्ति.सूत्र"
targets arithmetic "$d/भाजक.सूत्र"
run "$d/पुनरावृत्ति.सूत्र" > "$out/recursion.expected"
run "$d/भाजक.सूत्र" > "$out/arithmetic.expected"
cat > "$out/depth.सूत्र" <<'EOF'
कार्य आवर्तनम्() -> एकक { आवर्तनम्(); }
कार्य मुख्य() -> एकक { आवर्तनम्(); }
EOF
printf 'कार्य मुख्य() { मुद्रय(पाठ्यीकरण(१ / ०)); }\n' > "$out/zero.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = -९२२३३७२०३६८५४७७५८०७ - १; मुद्रय(पाठ्यीकरण(क %% -१)); }\n' > "$out/remainder.सूत्र"
for name in depth zero remainder; do
    run --check "$out/$name.सूत्र"
    targets "$name" "$out/$name.सूत्र"
done
cat > "$out/limits.सूत्र" <<'EOF'
प्रकरण सीमा
कार्य मुख्य() -> एकक {
    स्थापय क = -९२२३३७२०३६८५४७७५८०७ - १;
    मुद्रय(पाठ्यीकरण(क));
    मुद्रय(पाठ्यीकरण(०));
    मुद्रय(पाठ्यीकरण(९२२३३७२०३६८५४७७५८०७));
    यदि न (क < ०) { मुद्रय("दोषः"); }
    अन्यथा { मुद्रय("🦚 \"?\" \\ \n"); }
}
EOF
targets limits "$out/limits.सूत्र"
targets lists "$d/सङ्ग्रह.सूत्र"
targets learning "$d/शिक्षणप्रयोग.सूत्र"
run "$d/सङ्ग्रह.सूत्र" > "$out/lists.expected"
run "$d/शिक्षणप्रयोग.सूत्र" > "$out/learning.expected"
printf 'कार्य मुख्य() { स्थापय क = [१]; मुद्रय(पाठ्यीकरण(क[-१])); }\n' > "$out/negative.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = [१]; क[१] = ७; }\n' > "$out/bounds.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = [१]; क.निष्कासय(); क.निष्कासय(); }\n' > "$out/empty.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = [१]; यावत् दैर्घ्य(क) <= १२८ { क.योजय(०); } }\n' > "$out/capacity.सूत्र"
printf 'कार्य मुख्य() { स्थापय परिवर्तनीय इ = ०; यावत् इ < १२९ { स्थापय क = [इ]; इ += १; } }\n' > "$out/arena.सूत्र"
for name in negative bounds empty capacity arena; do
    run --check "$out/$name.सूत्र"
    targets "$name" "$out/$name.सूत्र"
done
printf 'कार्य मुख्य() { निश्चिनु असत्य; }\n' > "$out/assert.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = ९२२३३७२०३६८५४७७५८०७ + १; }\n' > "$out/overflow.सूत्र"
targets assert "$out/assert.सूत्र"
targets overflow "$out/overflow.सूत्र"
printf 'कार्य मुख्य() { स्थापय क = [सत्य,असत्य]; }\n' > "$out/list.सूत्र"
run --check "$out/list.सूत्र"
if compile "$out/linux.pkb" "$out/list" "$out/list.सूत्र"; then exit 1; fi
test ! -e "$out/list"
run "$d/वर्गयोग.सूत्र" > "$out/sum.expected"
run examples/hello.सूत्र > "$out/hello.expected"
run "$out/limits.सूत्र" > "$out/limits.expected"
standalone_ext=
[[ $(uname -sm) == "Linux x86_64" ]] && standalone_ext=elf
[[ $(uname -s) == MINGW* ]] && standalone_ext=exe
if [[ -n $standalone_ext ]]; then
    standalone_compiler=${3:-}
    if [[ -z $standalone_compiler && $standalone_ext == elf ]]; then
        gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > "$out/seed-bin"
        chmod +x "$out/seed-bin"
        standalone_compiler=$out/seed-bin
    fi
    if [[ -n $standalone_compiler ]]; then
        "$standalone_compiler" tools/test-standalone.सूत्र -o "$out/test-standalone.$standalone_ext"
        "$out/test-standalone.$standalone_ext" "$out" "$standalone_ext"
    else
        echo "standalone tests skipped (pass a sankalak binary as third argument)" >&2
    fi
fi
