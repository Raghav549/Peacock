#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position=0)][string]$Source,
    [string]$VM = (Join-Path $PSScriptRoot '../build/native/peacockvm.exe')
)
$ErrorActionPreference = 'Stop'

# Discover only leading imports. The PEACOCK compiler checks the assembled graph.
function Get-PeacockImports([string]$Text) {
    $token = [regex]'\G(?:/\*|//[^\n]*|\s+|;|[_\u0900-\u097f]+)'
    $comment = [regex]'/\*|\*/'
    $pos = 0
    $expect = ''
    while ($pos -lt $Text.Length) {
        $part = $token.Match($Text, $pos)
        if (!$part.Success) { break }
        $pos += $part.Length
        $word = $part.Value
        if ($word -eq '/*') {
            $depth = 1
            while ($depth) {
                $mark = $comment.Match($Text, $pos)
                if (!$mark.Success) { throw 'Unterminated header comment' }
                if ($mark.Value -eq '/*') { $depth++ } else { $depth-- }
                $pos = $mark.Index + 2
            }
        } elseif ($word.StartsWith('//') -or !$word.Trim() -or $word -eq ';') {
            continue
        } elseif ($expect) {
            if ($expect -eq 'उपयोग' -and $word -notin @('सञ्चय','पाठ्य','प्रक्रिया','गति','अभिकर्तृ','गणनयन्त्र','गणित','तन्त्रजाल')) {
                Write-Output $word
            }
            $expect = ''
        } elseif ($word -in @('प्रकरण','उपयोग')) {
            $expect = $word
        } else { break }
    }
}

$root = Get-Item -LiteralPath $Source
if ($root.Extension -ne '.सूत्र') { throw 'Expected a .सूत्र source file' }
$queue = [Collections.Generic.Queue[IO.FileInfo]]::new()
$seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$queue.Enqueue($root)
$utf = [Text.UTF8Encoding]::new($false, $true)
$program = [Text.StringBuilder]::new()
$bytes = 0
while ($queue.Count) {
    $file = $queue.Dequeue()
    if (!$seen.Add($file.FullName)) { continue }
    $bytes += $file.Length
    if ($bytes -gt 262144) { throw 'Combined source exceeds 256 KiB' }
    $sourceText = [IO.File]::ReadAllText($file.FullName, $utf)
    [void]$program.AppendLine($sourceText)
    foreach ($name in (Get-PeacockImports $sourceText)) {
        $candidate = Join-Path $file.DirectoryName "$name.सूत्र"
        if (!(Test-Path -LiteralPath $candidate -PathType Leaf)) {
            $folder = Get-Item -LiteralPath (Join-Path $root.DirectoryName 'peacock_modules') -ErrorAction SilentlyContinue
            if (!$folder -or $folder.LinkType) { throw "Cannot resolve module $name" }
            $candidate = Join-Path $folder.FullName "$name.सूत्र"
        }
        $dependency = Get-Item -LiteralPath $candidate
        if ($dependency.LinkType -or $dependency.PSIsContainer) { throw "Expected regular module file $name" }
        $queue.Enqueue($dependency)
    }
}
$OutputEncoding = $utf
$program.ToString() | & $VM
if ($LASTEXITCODE) { throw "Native execution failed with code $LASTEXITCODE" }
