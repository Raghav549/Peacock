#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$Zig = 'zig',
    [string]$Source,
    [string]$BuildDir = (Join-Path $PSScriptRoot '../build/native'),
    [switch]$Rebuild,
    [switch]$Filter
)
$ErrorActionPreference = 'Stop'
$cc = (Get-Command $Zig -CommandType Application -ErrorAction Stop).Source
$runtime = (Resolve-Path (Join-Path $PSScriptRoot '../peacock/native')).Path
$dir = (New-Item -ItemType Directory -Force -Path $BuildDir).FullName
$compiler = Join-Path $dir 'peacockc.exe'

function Build-PeacockBinary([string]$CFile, [string]$Binary, [string[]]$Flags = @()) {
    & $cc cc -std=c11 -O1 -s -I $PSScriptRoot -I $runtime @Flags $CFile (Join-Path $runtime 'runtime.c') -lm -o $Binary
    if ($LASTEXITCODE -ne 0) { throw "Failed to compile $CFile" }
}

function Export-PeacockC([string]$Executable, [string]$InputFile, [string]$CFile) {
    $start = [Diagnostics.ProcessStartInfo]::new($Executable)
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.CreateNoWindow = $true
    $proc = [Diagnostics.Process]::Start($start)
    try {
        $output = [IO.MemoryStream]::new()
        $copy = $proc.StandardOutput.BaseStream.CopyToAsync($output)
        $data = [IO.File]::ReadAllBytes($InputFile)
        $proc.StandardInput.BaseStream.Write($data, 0, $data.Length)
        $proc.StandardInput.Close()
        $proc.WaitForExit()
        $copy.GetAwaiter().GetResult() | Out-Null
        if ($proc.ExitCode -ne 0) { throw "PEACOCK rejected $InputFile" }
        [IO.File]::WriteAllBytes($CFile, $output.ToArray())
    } finally {
        $proc.Dispose()
    }
}

if ($Rebuild -or !$Source -or !(Test-Path -LiteralPath $compiler)) {
    $seed = Join-Path $dir 'seed.exe'
    $one = Join-Path $dir 'one.c'
    $two = Join-Path $dir 'two.c'
    $kernel = Join-Path $PSScriptRoot 'compiler.सूत्र'
    Build-PeacockBinary (Join-Path $PSScriptRoot 'seed.c') $seed
    Export-PeacockC $seed $kernel $one
    Build-PeacockBinary $one $compiler
    Export-PeacockC $compiler $kernel $two
    if ((Get-FileHash -LiteralPath $one).Hash -ne (Get-FileHash -LiteralPath $two).Hash) {
        throw 'The two generated translation units differ.'
    }
    Write-Output "Verified native compiler $compiler"
}
if ($Source) {
    $file = (Resolve-Path -LiteralPath $Source).Path
    if ([IO.Path]::GetExtension($file) -ne '.सूत्र') { throw 'Expected a .सूत्र file.' }
    $base = Join-Path $dir ('program-' + [IO.Path]::GetFileNameWithoutExtension($file))
    Export-PeacockC $compiler $file "$base.c"
    $flags = @()
    if ($Filter) { $flags += '-DPEACOCK_FILTER=1' }
    Build-PeacockBinary "$base.c" "$base.exe" $flags
    Write-Output "Built $base.exe"
}
