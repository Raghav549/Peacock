#!/usr/bin/env bash
# Execute a target compiler and its native tests on the matching host.
# Usage: tools/native-target.sh TARGET COMPILER OUT-DIR COMMIT
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
. "$root/tools/native-exec.sh"
if [ $# -ne 4 ]; then
    echo "usage: tools/native-target.sh TARGET COMPILER OUT-DIR COMMIT" >&2
    exit 2
fi
target=$1
compiler=$2
out=$3
commit=$4
case "$target" in
    linux-x86_64|linux-aarch64|windows-x86_64|windows-arm64|macos-x86_64|macos-arm64) ;;
    *) echo "unknown target: $target" >&2; exit 2 ;;
esac
host_os=${RUNNER_OS:-$(uname -s)}
shell_arch=$(uname -m)
host_arch=${RUNNER_ARCH:-$shell_arch}
case "$host_os" in
    MINGW*|MSYS*|CYGWIN*) host_os=Windows ;;
    macOS) host_os=Darwin ;;
esac
case "$host_arch" in
    X64|x86_64|AMD64|amd64) host_arch=x86_64 ;;
    ARM64|arm64|aarch64) host_arch=arm64 ;;
    X86|x86) host_arch=x86 ;;
esac
case "$host_os:$host_arch:$target" in
    Linux:x86_64:linux-x86_64|Linux:arm64:linux-aarch64|\
    Windows:x86_64:windows-x86_64|Windows:arm64:windows-arm64|\
    Darwin:x86_64:macos-x86_64|Darwin:arm64:macos-arm64) ;;
    *) echo "host $host_os:$host_arch (shell $shell_arch) does not match $target" >&2; exit 1 ;;
esac
if [ "$host_os:$host_arch" = Windows:arm64 ]; then
    export PEACOCK_NATIVE_PWSH=1
    export PEACOCK_NATIVE_PWSH_SCRIPT="$root/tools/native-exec.ps1"
else
    export PEACOCK_NATIVE_PWSH=0
fi
test -f "$compiler"
chmod +x "$compiler"
compiler=$(cd "$(dirname "$compiler")" && pwd)/$(basename "$compiler")
mkdir -p "$out"
out=$(cd "$out" && pwd)
case "$target" in
    windows-*) ext=.exe ;;
    *) ext= ;;
esac

# This is native execution on the target OS and CPU.  The first compiler was
# cross-built on Ubuntu, but every subsequent stage is executed here.  Comparing
# all stages with the input also detects a compiler that cannot reproduce its
# own source on the target ABI.
echo "== native fixed point: $target on $(uname -s):$(uname -m)"
stage1=$out/stage1$ext
stage2=$out/stage2$ext
stage3=$out/stage3$ext
(
    cd "$root/सङ्कलक"
    native_exec "$compiler" --runtime ./ --target "$target" आदेशः.सूत्र -o "$stage1"
    native_exec "$stage1" --runtime ./ --target "$target" आदेशः.सूत्र -o "$stage2"
    native_exec "$stage2" --runtime ./ --target "$target" आदेशः.सूत्र -o "$stage3"
)
cmp "$compiler" "$stage1"
cmp "$stage1" "$stage2"
cmp "$stage2" "$stage3"

echo "== native registry, arguments, and neural regressions: $target"
bash "$root/tests/native/run.sh" "$compiler" "$out/tests" "$target"

echo "== native hello execution: $target"
(
    cd "$root"
    native_exec "$compiler" --target "$target" examples/hello.सूत्र -o "$out/hello$ext"
)
(
    cd "$out"
    native_exec "./hello$ext" > hello.out
)
printf 'Hello from PEACOCK\n' > "$out/hello.expected"
cmp "$out/hello.expected" "$out/hello.out"

# Record only observed local results.  In particular, this file is not copied
# from the Ubuntu cross-build job and is not a substitute for native execution.
{
    printf 'target=%s\n' "$target"
    printf 'host=%s:%s\n' "$(uname -s)" "$(uname -m)"
    printf 'runner-os=%s\n' "${RUNNER_OS:-$(uname -s)}"
    printf 'runner-arch=%s\n' "${RUNNER_ARCH:-$shell_arch}"
    printf 'shell-arch=%s\n' "$shell_arch"
    printf 'commit=%s\n' "$commit"
    printf 'fixed-point=stage1=stage2=stage3=input\n'
    printf 'hello=Hello from PEACOCK\n'
    printf 'regressions=native-registry-arguments-neural\n'
} > "$out/result.txt"
if command -v sha256sum >/dev/null 2>&1; then
    (cd "$out" && sha256sum stage1$ext stage2$ext stage3$ext hello$ext result.txt > SHA256SUMS)
elif command -v shasum >/dev/null 2>&1; then
    (cd "$out" && shasum -a 256 stage1$ext stage2$ext stage3$ext hello$ext result.txt > SHA256SUMS)
else
    echo "no SHA-256 utility available" >&2
    exit 1
fi
cat "$out/result.txt"
cat "$out/SHA256SUMS"
