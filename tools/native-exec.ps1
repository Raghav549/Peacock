# Launch a target executable without going through the x64 Git Bash exec path.
# Used only on windows-11-arm, where Actions' bash is an x64 process.  The
# child is still the requested native PE executable; this script only preserves
# its arguments, working directory, output, and exit status.
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Executable,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Arguments
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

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
        foreach ($argument in $Arguments) {
            Convert-MSYSPath $argument
        }
    )

    & $nativeExecutable @nativeArguments
    if ($null -eq $LASTEXITCODE) { exit 126 }
    exit $LASTEXITCODE
} catch {
    [Console]::Error.WriteLine("native launcher: $($_.Exception.Message)")
    exit 126
}
