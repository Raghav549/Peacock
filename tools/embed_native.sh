#!/usr/bin/env bash
# Embed portable PEACOCK sources into the bootstrap virtual filesystem.
# This is a shell-only replacement for the former Python generator; its output
# is checked byte-for-byte against the checked-in C string includes.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-"$root/bootstrap"}
mkdir -p "$out"

modules=(
    "गति" "गणनयन्त्र" "अभिकर्तृ" "तन्त्रजाल" "आलेखम्" "ध्यानम्"
    "शिक्षणम्" "मात्रिकाः" "रङ्ग" "चित्र" "दृश्य" "त्रिअयाम" "व्याकरण"
    "सेवक" "महासङ्ख्या" "भिन्नाङ्क" "प्राचीनगणितम्" "सङ्केतसूची" "सङ्ख्यमात्रिका" "गूढलेख" "रक्षासङ्केत" "बीजकोश" "सूक्ष्माङ्क" "अष्टकक्रम" "रूपान्तरकः"
)

# Emit one JSON-style C string per input line. Bash performs the escaping; no
# host language interpreter or compiler is needed.
emit_lines() {
    local file=$1 line escaped suffix rc
    while true; do
        if IFS= read -r line; then rc=0; else rc=$?; fi
        if (( rc != 0 )) && [[ -z $line ]]; then break; fi
        escaped=${line//\\/\\\\}
        escaped=${escaped//\"/\\\"}
        escaped=${escaped//$'\t'/\\t}
        escaped=${escaped//$'\r'/\\r}
        escaped=${escaped//[?]/\\?}
        if (( rc == 0 )); then suffix='\n'; else suffix=''; fi
        printf '"%s%s"\n' "$escaped" "$suffix"
        if (( rc != 0 )); then break; fi
    done < "$file"
}

: > "$out/library.inc"
for name in "${modules[@]}"; do
    printf 'if (path->length == sizeof(":%s")-1 && !memcmp(path->data, ":%s", path->length)) return p_cstring(\n' \
        "$name" "$name" >> "$out/library.inc"
    emit_lines "$root/bootstrap/portable/$name.सूत्र" >> "$out/library.inc"
    printf ');\n' >> "$out/library.inc"
done

emit_lines "$root/selfhost/formatter.सूत्र" > "$out/formatter.inc"
