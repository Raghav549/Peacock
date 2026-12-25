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
    if ! command -v pwsh >/dev/null 2>&1; then
        echo "pwsh is required for native ARM64 execution" >&2
        return 126
    fi
    pwsh -NoLogo -NoProfile -File "$PEACOCK_NATIVE_PWSH_SCRIPT" "$@"
}
