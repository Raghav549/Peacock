#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$Zig = 'zig',
    [string]$Source,
    [string[]]$Module = @(),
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

function Export-PeacockC([string]$Executable, [string]$InputFile, [string]$CFile, [string[]]$Libraries = @()) {
    $files = @($InputFile) + $Libraries
    $data = [IO.MemoryStream]::new()
    foreach ($path in $files) {
        $full = (Resolve-Path -LiteralPath $path).Path
        if ([IO.Path]::GetExtension($full) -ne '.सूत्र') { throw 'Expected a .सूत्र module.' }
        $bytes = [IO.File]::ReadAllBytes($full)
        if ($data.Length) { $data.WriteByte(10) }
        $data.Write($bytes, 0, $bytes.Length)
        if ($data.Length -gt 262144) { throw 'Combined source exceeds 256 KiB.' }
    }
    $start = [Diagnostics.ProcessStartInfo]::new($Executable)
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.CreateNoWindow = $true
    $proc = [Diagnostics.Process]::Start($start)
    try {
        $output = [IO.MemoryStream]::new()
        $copy = $proc.StandardOutput.BaseStream.CopyToAsync($output)
        $data.WriteTo($proc.StandardInput.BaseStream)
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
    $controller = Join-Path $dir 'control.inc'
    Export-PeacockC $compiler (Join-Path $PSScriptRoot 'control.सूत्र') $controller
    if ((Get-FileHash $controller).Hash -ne (Get-FileHash (Join-Path $PSScriptRoot 'control.inc')).Hash) {
        throw 'The VM controller differs from the checked-in translation.'
    }
    Build-PeacockBinary (Join-Path $PSScriptRoot 'vm.c') (Join-Path $dir 'peacockvm.exe') @('-lws2_32')
    $assistant = Join-Path $PSScriptRoot '../assistant'
    if (Test-Path -LiteralPath (Join-Path $assistant 'weights.inc')) {
        Build-PeacockBinary (Join-Path $assistant 'assist.c') (Join-Path $dir 'peacock-assist.exe')
        Build-PeacockBinary (Join-Path $assistant 'mcp.c') (Join-Path $dir 'peacock-mcp.exe') @(
            '-DCJSON_NESTING_LIMIT=64', (Join-Path $assistant 'json/cJSON.c')
        )
    }
    Write-Output "Verified native compiler $compiler"
}
if ($Source) {
    $file = (Resolve-Path -LiteralPath $Source).Path
    if ([IO.Path]::GetExtension($file) -ne '.सूत्र') { throw 'Expected a .सूत्र file.' }
    $base = Join-Path $dir ('program-' + [IO.Path]::GetFileNameWithoutExtension($file))
    Export-PeacockC $compiler $file "$base.c" $Module
    $flags = @()
    if ($Filter) { $flags += '-DPEACOCK_FILTER=1' }
    Build-PeacockBinary "$base.c" "$base.exe" $flags
    Write-Output "Built $base.exe"
}
