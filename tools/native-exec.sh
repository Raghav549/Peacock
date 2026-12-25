#!/usr/bin/env bash
# Shared target-native process launcher.  Source this file before using
# native_exec.  PEACOCK_NATIVE_PWSH=1 is set only for Windows ARM64, whose
# Actions Git Bash is an x64 process and cannot directly execute ARM64 PEs.
native_exec() {
    if [ "${PEACOCK_NATIVE_PWSH:-0}" != 1 ]; then
        "$@"
        return
    fi

    if [ -z "${PEACOCK_NATIVE_PWSH_SCRIPT:-}" ]; then
        echo "PEACOCK_NATIVE_PWSH_SCRIPT is required for native ARM64 execution" >&2
        return 126
    fi
    native_pwsh=pwsh
    if [ -x "/c/Program Files/PowerShell/7/pwsh.exe" ]; then
        native_pwsh="/c/Program Files/PowerShell/7/pwsh.exe"
    elif ! command -v pwsh >/dev/null 2>&1; then
        echo "pwsh is required for native ARM64 execution" >&2
        return 126
    fi
    echo "native ARM64 launcher: PATH pwsh=$(command -v pwsh || echo missing); selected=$native_pwsh" >&2
    "$native_pwsh" -NoLogo -NoProfile -File "$PEACOCK_NATIVE_PWSH_SCRIPT" "$@"
}
