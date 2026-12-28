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
        # Native tools (assistant-pack, peacock-sahayak) need a full sankalak;
        # the C-seed tokenizer alone cannot build them.  Step the bootstrap
        # route by hand, as .github/workflows/native-preview.yml does:
        # seed -> peacockc -> stage0 -> stage1 (sankalak).  The retired C
        # assistant (assist.c/mcp.c) is replaced by the native assistant.
        $stageFlags = @('-std=c11','-O1','-Ibootstrap','-Ipeacock/native','-DINPUT_LIMIT=(4u*1024u*1024u)','-DP_MAX_OUTPUT=(16*1024*1024)','-DP_MAX_CALL_DEPTH=100000','-DP_MAX_STACK=1048576','-DPEACOCK_STEP_LIMIT=2000000000','-lm')
        $seedStage = Join-Path $dir 'seed-stage.exe'
        $runtime = Join-Path $PSScriptRoot '../peacock/native/runtime.c'
        & $Cc @stageFlags (Join-Path $PSScriptRoot 'seed.c') $runtime '-o' $seedStage
        if ($LASTEXITCODE -ne 0) { throw "stage seed build failed ($LASTEXITCODE)" }
        $stagePeacockcC = Join-Path $dir 'stage-peacockc.c'
        $seedInput = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'compiler.सूत्र')
        Set-Content -Encoding ascii $stagePeacockcC (& $seedStage <<< $seedInput)
        $stagePeacockc = Join-Path $dir 'stage-peacockc.exe'
        & $Cc @stageFlags $stagePeacockcC $runtime '-o' $stagePeacockc
        if ($LASTEXITCODE -ne 0) { throw "stage peacockc build failed ($LASTEXITCODE)" }
        $stage0Modules = @('पदविभाग','विस्तारः','विन्यास','अर्थ','दशमलवरूपम्','सङ्केतक','उत्पादक','निष्पाद्यम्','सङ्कलनम्','पुस्तकालयः','बीज')
        $root = Join-Path $PSScriptRoot '..'
        $stage0Parts = @('प्रकरण बीज')
        foreach ($module in $stage0Modules) {
            $stage0Parts += (Get-Content -Encoding UTF8 (Join-Path $root "सङ्कलक/$module.सूत्र") | Where-Object { $_ -notmatch '^(प्रकरण|उपयोग) ' })
        }
        $stage0Source = Join-Path $dir 'stage0.सूत्र'
        Set-Content -Encoding UTF8 $stage0Source ($stage0Parts -join "`n")
        $stage0C = Join-Path $dir 'stage0.c'
        Set-Content -Encoding ascii $stage0C (& $stagePeacockc <<< (Get-Content -Raw -Encoding UTF8 $stage0Source))
        $stage0 = Join-Path $dir 'stage0.exe'
        & $Cc @stageFlags $stage0C $runtime '-o' $stage0
        if ($LASTEXITCODE -ne 0) { throw "stage0 build failed ($LASTEXITCODE)" }
        $bundleModules = @('आदेशः','चालकः','पदविभाग','विस्तारः','विन्यास','अर्थ','दशमलवरूपम्','सङ्केतक','उत्पादक','निष्पाद्यम्','सङ्कलनम्','पुस्तकालयः','आधारमूलम्','आधारस्मृतिः','आधारपाठः','आधारसूची','आधाररूपम्','आधारयन्त्रम्','आधारगणितम्','आधारवर्गः')
        $bundleParts = @()
        foreach ($module in $bundleModules) {
            $bundleParts += "@@@ $module"
            $bundleParts += (Get-Content -Raw -Encoding UTF8 (Join-Path $root "सङ्कलक/$module.सूत्र"))
        }
        $bundleFile = Join-Path $dir 'bundle'
        Set-Content -Encoding UTF8 $bundleFile ($bundleParts -join "`n")
        # The stage0 compiler emits a hex dump; decode it to the sankalak binary.
        $stageSankalak = Join-Path $dir 'sankalak.exe'
        $hex = ''
        & $stage0 <<< (Get-Content -Raw -Encoding UTF8 $bundleFile) | ForEach-Object { $hex += $_ }
        $hex = ($hex -replace '\s', '')
        $bytes = [byte[]]::new($hex.Length / 2)
        for ($i = 0; $i -lt $bytes.Length; $i++) { $bytes[$i] = [Convert]::ToByte($hex.Substring($i * 2, 2), 16) }
        [System.IO.File]::WriteAllBytes($stageSankalak, $bytes)
        $packer = Join-Path $dir 'assistant-pack.exe'
        & $stageSankalak (Join-Path $root 'tools/assistant-pack.सूत्र') '-o' $packer
        if ($LASTEXITCODE -ne 0) { throw "assistant-pack build failed ($LASTEXITCODE)" }
        $dataInc = Join-Path $dir 'assistant-data.inc'
        & $packer $dataInc (Join-Path $assistant 'weights.inc') (Join-Path $assistant 'head.inc') (Join-Path $assistant 'model.tsv')
        if ($LASTEXITCODE -ne 0) { throw "assistant data pack failed ($LASTEXITCODE)" }
        & $stageSankalak '--library' $dataInc '--library' (Join-Path $PSScriptRoot 'library.inc') '--library' (Join-Path $PSScriptRoot 'grammar.inc') (Join-Path $root 'सङ्कलक/सहायक.सूत्र') '-o' (Join-Path $dir 'peacock-sahayak.exe')
        if ($LASTEXITCODE -ne 0) { throw "peacock-sahayak build failed ($LASTEXITCODE)" }
        & $stageSankalak '--library' (Join-Path $PSScriptRoot 'library.inc') (Join-Path $root 'tools/peacock.सूत्र') '-o' (Join-Path $dir 'peacock.exe')
        if ($LASTEXITCODE -ne 0) { throw "peacock CLI build failed ($LASTEXITCODE)" }
        Write-Host 'peacock-sahayak built from the native bootstrap route'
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
