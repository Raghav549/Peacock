# Launch a target executable without going through the x64 Git Bash exec path.
# Used only on windows-11-arm, where Actions' bash is an x64 process.  The
# child is still the requested native PE executable; this script only preserves
# its arguments, working directory, output, and exit status.
# Do not declare a param block: PowerShell would otherwise interpret compiler
# switches such as -o as launcher parameters.  The automatic $args array keeps
# every native command-line argument, including empty strings, untouched.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
[Console]::Error.WriteLine("native launcher host: process=$([System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture); os=$([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture); path=$([Environment]::ProcessPath); cwd=$($PWD.Path)")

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
    if (-not [System.IO.Path]::IsPathRooted($nativeExecutable)) {
        $nativeExecutable = [System.IO.Path]::GetFullPath($nativeExecutable, $base)
    }
    $nativeArguments = @(
        for ($index = 1; $index -lt $scriptArgs.Count; $index++) {
            Convert-MSYSPath ([string]$scriptArgs[$index])
        }
    )

    & $nativeExecutable @nativeArguments
    if ($null -eq $LASTEXITCODE) { exit 126 }
    exit $LASTEXITCODE
} catch {
    [Console]::Error.WriteLine("native launcher: $($_.Exception.Message)")
    exit 126
}
