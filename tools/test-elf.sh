#!/usr/bin/env bash
set -euo pipefail
cd "${1:?direct build directory}"
for f in sum hello limits assert overflow; do
    chmod +x "$f"
    if command -v readelf >/dev/null; then
        readelf -lW "$f" > "$f.headers"
        grep -q 'GNU_STACK.*RW ' "$f.headers"
        if grep -Eq 'INTERP|DYNAMIC|RWE' "$f.headers"; then exit 1; fi
    fi
    code=0
    timeout 5 env -i "./$f" > "$f.actual" || code=$?
    case "$f" in
        assert|overflow) test "$code" = 1 && test ! -s "$f.actual" || exit 1 ;;
        *) test "$code" = 0; cmp "$f.expected" "$f.actual" ;;
    esac
done
echo "Linux x86-64 standalone tests passed"
