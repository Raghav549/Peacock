#!/usr/bin/env bash
# Trace-equality check for the secret-dependent operations of गूढलेख.
#
# For each operation the probe (tools/evidence/ct_probe.सूत्र) is run several
# times with different secrets of the same length under tools/evidence/elfrun.py.
# The sequence of executed basic blocks between the two markers is hashed; with
# --mem the sequence of data addresses read and written is hashed as well.  If
# the hashes agree, control flow (and memory addressing) did not depend on the
# secret in those runs.  With --div the operands of every executed division
# instruction are hashed too: division is the one instruction the compiler
# emits whose duration depends on its operands on common processors.
#
# What this does and does not show:
#   + no secret-dependent branch, loop count, call, allocation or table index
#     was taken in the compared runs, in the machine code the compiler emitted;
#   - it compares a handful of inputs, not all of them;
#   - apart from division (--div) it says nothing about instructions whose
#     duration depends on operand values (multiplication on some processors),
#     nor about caches, speculation or power.  It is not a constant-time proof.
#
# Evidence tooling: needs python3 with the `unicorn` package.  Not part of the
# build or of tests/native/run.सूत्र.
#
# usage: tools/evidence/ct_trace.sh SANKALAK OUT-DIR [--mem] [--div] [--target linux-aarch64] [--only OP]
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
[ $# -ge 2 ] || { echo "usage: tools/evidence/ct_trace.sh SANKALAK OUT-DIR [--mem] [--div] [--target T] [--only OP]" >&2; exit 2; }
compiler=$1
out=$2
shift 2
mem=()
target=()
only=
while [ $# -gt 0 ]; do
    case "$1" in
        --mem) mem+=(--mem) ;;
        --div) mem+=(--div) ;;
        --target) target=(--target "$2"); shift ;;
        --only) only=$2; shift ;;
        *) echo "unknown option $1" >&2; exit 2 ;;
    esac
    shift
done
python=${PYTHON:-python3}
mkdir -p "$out"
out=$(cd "$out" && pwd)
"$compiler" "${target[@]}" "$root/tools/evidence/ct_probe.सूत्र" --library "$root/bootstrap/library.inc" -o "$out/ct_probe"
# A host-runnable probe builds the inputs for `open`.
"$compiler" "$root/tools/evidence/ct_probe.सूत्र" --library "$root/bootstrap/library.inc" -o "$out/ct_probe_host"

zero=0000000000000000000000000000000000000000000000000000000000000000
ones=ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
s1=a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4
s2=4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d
s3=9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60
point=e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c
nonce=070000004041424344454647
aad=50515253c0c1c2c3c4c5c6c7
text=4c616469657320616e642047656e746c656d656e206f662074686520636c617373206f66202739393a
m1=000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f202122232425262728292a2b2c2d2e2f30
m2=fffefdfcfbfaf9f8f7f6f5f4f3f2f1f0efeeedecebeae9e8e7e6e5e4e3e2e1e0dfdedddcdbdad9d8d7d6d5d4d3d2d1d0cf
m3=00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000

status=0
expect=same
# run NAME OP -- ARGS-OF-RUN-1 -- ARGS-OF-RUN-2 ...
run() {
    local name=$1 op=$2
    shift 3
    if [ -n "$only" ] && [ "$only" != "$name" ]; then return 0; fi
    local index=0 args=() pids=()
    local -a traces=()
    while true; do
        if [ $# -eq 0 ] || [ "$1" = "--" ]; then
            index=$((index + 1))
            "$python" "$root/tools/evidence/elfrun.py" --trace "$out/$name.$index.trace" --window "${mem[@]}" \
                "$out/ct_probe" "$op" "${args[@]}" > "$out/$name.$index.out" &
            pids+=($!)
            traces+=("$out/$name.$index.trace")
            args=()
            if [ ${#pids[@]} -ge "${JOBS:-2}" ]; then wait "${pids[@]}"; pids=(); fi
            [ $# -eq 0 ] && break
            shift
        else
            args+=("$1")
            shift
        fi
    done
    [ ${#pids[@]} -eq 0 ] || wait "${pids[@]}"
    local first verdict=same
    first=$(cat "${traces[0]}")
    for trace in "${traces[@]}"; do
        [ "$(cat "$trace")" = "$first" ] || verdict=DIFFERENT
    done
    # Division instructions that the census could not hook would make --div meaningless.
    if grep -q 'unhooked [1-9]' "${traces[@]}"; then verdict=UNHOOKED; fi
    if [ "$verdict" != "$expect" ]; then
        status=1
        [ "$expect" = same ] || verdict="$verdict (the control must differ: the measurement is broken)"
    elif [ "$expect" = DIFFERENT ]; then
        verdict="differs, as a control must"
    fi
    printf '%-14s runs=%d %-9s %s\n' "$name" "$index" "$verdict" \
        "$(sed -E 's/ ([0-9a-f]{16})[0-9a-f]{48}/ \1/' "${traces[0]}" | tr '\n' ' ')"
    if [ "$verdict" != same ] && [ "$expect" = same ]; then
        for trace in "${traces[@]}"; do printf '    %s\n' "$(tr '\n' ' ' < "$trace")"; done
    fi
}

# Controls: deliberately leaky code in the probe.  The traces must differ; if
# they do not, a "same" below would mean nothing.
expect=DIFFERENT
run control-branch control-branch -- 00112233445566778899aabbccddeeff ff112233445566778899aabbccddeeff \
    -- 00112233445566778899aabbccddeeff 00112233445566778899aabbccddee00
case " ${mem[*]:-} " in
    *" --div "*) run control-div control-div -- $s1 -- $s2 ;;
esac
expect=same

run equal equal -- 00112233445566778899aabbccddeeff 00112233445566778899aabbccddeeff \
    -- 00112233445566778899aabbccddeeff ff112233445566778899aabbccddeeff \
    -- 00112233445566778899aabbccddeeff 00112233445566778899aabbccddee00 \
    -- 00112233445566778899aabbccddeeff ffeeddccbbaa99887766554433221100
run sha256 sha256 -- $m1 -- $m2 -- $m3
run sha512 sha512 -- $m1 -- $m2 -- $m3
run hmac hmac -- $s1 $text -- $s2 $text -- $zero $text -- $ones $text
run pbkdf2 pbkdf2 -- $s1 $nonce -- $s2 $nonce -- $zero $nonce
run seal seal -- $s1 $nonce $aad $text -- $s2 $nonce $aad $text -- $zero $nonce $aad $text -- $ones $nonce $aad $text
# open: every run verifies and decrypts successfully under its own key.
o1=$("$out/ct_probe_host" seal $s1 $nonce $aad $text)
o2=$("$out/ct_probe_host" seal $s2 $nonce $aad $text)
o3=$("$out/ct_probe_host" seal $ones $nonce $aad $text)
run open-valid open -- $s1 $nonce $aad "$o1" -- $s2 $nonce $aad "$o2" -- $ones $nonce $aad "$o3"
# open: the tag is wrong in its first byte, in its last byte, or everywhere.
length=${#o1}
head=${o1:0:$((length - 32))}
tag=${o1:$((length - 32))}
flip() { printf '%02x' $(( 0x$1 ^ 0x80 )); }
bad_first=$head$(flip "${tag:0:2}")${tag:2}
bad_last=$head${tag:0:30}$(flip "${tag:30:2}")
bad_all=${head}00000000000000000000000000000000
run open-invalid open -- $s1 $nonce $aad "$bad_first" -- $s1 $nonce $aad "$bad_last" -- $s1 $nonce $aad "$bad_all"
run x25519 x25519 -- $s1 $point -- $s2 $point -- $zero $point -- $ones $point
run x25519-base x25519-base -- $s1 -- $s2 -- $zero
run ed-public ed-public -- $s3 -- $s1 -- $zero -- $ones
run ed-sign ed-sign -- $s3 $text -- $s1 $text -- $zero $text -- $ones $text
exit $status
