#!/usr/bin/env bash
set -euo pipefail
cd "${1:?direct build directory}"
ext=${2:-elf}
for name in sum hello limits recursion arithmetic lists learning negative bounds empty capacity arena assert overflow depth zero remainder; do
    f=$name.$ext
    chmod +x "$f"
    if [[ $ext == exe ]]; then
        if command -v objdump >/dev/null; then
            objdump -p "$f" > "$f.headers"
            test "$(awk '/DLL Name/ {print $3}' "$f.headers")" = KERNEL32.dll
        fi
    elif command -v readelf >/dev/null; then
        readelf -lW "$f" > "$f.headers"
        grep -q 'GNU_STACK.*RW ' "$f.headers"
        if grep -Eq 'INTERP|DYNAMIC|RWE' "$f.headers"; then exit 1; fi
    fi
    code=0
    timeout 5 env -i "./$f" > "$f.actual" || code=$?
    case "$name" in
        assert|overflow|depth|zero|remainder|negative|bounds|empty|capacity|arena) test "$code" = 1 && test ! -s "$f.actual" || exit 1 ;;
        *) test "$code" = 0; cmp "$name.expected" "$f.actual" ;;
    esac
done
echo "$ext x86-64 standalone tests passed"
