# Launch a target executable without going through the x64 Git Bash exec path.
# Used only on windows-11-arm, where Actions' bash is an x64 process.  The
# child is still the requested native PE executable; this script only preserves
# its arguments, working directory, output, and exit status.
# Do not declare a param block: PowerShell would otherwise interpret compiler
# switches such as -o as launcher parameters.  The automatic $args array keeps
# every native command-line argument, including empty strings, untouched.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
# Deliberately no diagnostic banner: callers redirect the child's
# stdout/stderr to capture files and assert on their exact contents
# (the suite's assistant-section stderr-emptiness check), so the
# launcher must be transparent on both inherited streams.  Failures
# still report through the catch block below.

function Convert-MSYSPath([string]$Value) {
    if ([string]::IsNullOrEmpty($Value)) { return $Value }
    if ($Value -match '^/([A-Za-z])(?:/(.*))?$') {
        $drive = $Matches[1].ToUpperInvariant()
        $rest = $Matches[2]
        if ([string]::IsNullOrEmpty($rest)) { return $drive + ':' + '\' }
        return $drive + ':' + '\' + $rest.Replace('/', '\')
    }
    if ($Value -match '^[A-Za-z]:[\\/]') {
        return $Value.Replace('/', '\')
    }
    return $Value
}

try {
    $scriptArgs = @($args)
    if ($scriptArgs.Count -eq 0) {
        [Console]::Error.WriteLine('native launcher: missing executable')
        exit 2
    }
    $Executable = [string]$scriptArgs[0]

    # Git Bash supplies an MSYS cwd and absolute paths.  PowerShell and the
    # native child need their native Windows equivalents, including for
    # relative source files and executables launched from a test directory.
    $base = Convert-MSYSPath ([string]$PWD.Path)
    Set-Location -LiteralPath $base

    $nativeExecutable = Convert-MSYSPath $Executable
    # Only relative paths are resolved against the working directory.
    # A bare name (icacls, pwsh, ...) must reach PATH search instead:
    # cwd-joining it would look for a same-named file in the test dir.
    $hasSeparator = $nativeExecutable.Contains('/') -or $nativeExecutable.Contains('\')
    if ($hasSeparator -and -not [System.IO.Path]::IsPathRooted($nativeExecutable)) {
        $nativeExecutable = [System.IO.Path]::GetFullPath($nativeExecutable, $base)
    }
    $nativeArguments = @(
        for ($index = 1; $index -lt $scriptArgs.Count; $index++) {
            Convert-MSYSPath ([string]$scriptArgs[$index])
        }
    )

    # Use ProcessStartInfo rather than PowerShell's native-command splatting:
    # ArgumentList preserves empty arguments and does not re-quote Unicode or
    # whitespace-containing paths.  No redirection is enabled, so the child
    # inherits this process's console and standard streams.
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $nativeExecutable
    $startInfo.WorkingDirectory = $base
    $startInfo.UseShellExecute = $false
    foreach ($argument in $nativeArguments) {
        $startInfo.ArgumentList.Add([string]$argument)
    }
    $process = [System.Diagnostics.Process]::Start($startInfo)
    if ($null -eq $process) { exit 126 }
    $process.WaitForExit()
    $exitCode = $process.ExitCode
    $process.Dispose()
    exit $exitCode
} catch {
    [Console]::Error.WriteLine("native launcher: $($_.Exception.Message)")
    exit 126
}
