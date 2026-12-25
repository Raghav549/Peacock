[CmdletBinding()]
param(
    [string]$Source,
    [string]$OutDir
)

$ErrorActionPreference = 'Continue'
$sourceBytes = [System.IO.File]::ReadAllBytes($Source)
[System.IO.Directory]::CreateDirectory($OutDir) | Out-Null

function U16([byte[]]$b, [int]$o) { return [System.BitConverter]::ToUInt16($b, $o) }
function U32([byte[]]$b, [int]$o) { return [System.BitConverter]::ToUInt32($b, $o) }
function U64([byte[]]$b, [int]$o) { return [System.BitConverter]::ToUInt64($b, $o) }
function Put16([byte[]]$b, [int]$o, [uint16]$v) {
    $x = [System.BitConverter]::GetBytes($v)
    [System.Array]::Copy($x, 0, $b, $o, $x.Length)
}
function Put32([byte[]]$b, [int]$o, [uint32]$v) {
    $x = [System.BitConverter]::GetBytes($v)
    [System.Array]::Copy($x, 0, $b, $o, $x.Length)
}
function Put64([byte[]]$b, [int]$o, [uint64]$v) {
    $x = [System.BitConverter]::GetBytes($v)
    [System.Array]::Copy($x, 0, $b, $o, $x.Length)
}
function Section([byte[]]$b, [string]$wanted) {
    $pe = [int](U32 $b 0x3c)
    $opt = $pe + 24
    $count = [int](U16 $b ($pe + 6))
    $optionalSize = [int](U16 $b ($pe + 20))
    $table = $opt + $optionalSize
    for ($i = 0; $i -lt $count; $i++) {
        $h = $table + 40 * $i
        $name = [System.Text.Encoding]::ASCII.GetString($b, $h, 8).TrimEnd("`0")
        if ($name -eq $wanted) {
            return [pscustomobject]@{
                Header = $h
                VirtualSize = [int](U32 $b ($h + 8))
                Rva = [int](U32 $b ($h + 12))
                RawSize = [int](U32 $b ($h + 16))
                Raw = [int](U32 $b ($h + 20))
            }
        }
    }
    throw "section $wanted not found"
}

function Clone-Bytes([byte[]]$b) {
    $copy = [byte[]]$b.Clone()
    return ,$copy
}

function Add-Relocation([byte[]]$b) {
    $pe = [int](U32 $b 0x3c)
    $dd = $pe + 24 + 112
    $data = Section $b '.data'
    $reloc = Section $b '.reloc'
    $span = [Math]::Min($data.VirtualSize, $data.RawSize)
    $targetRva = $data.Rva + $span - 8
    $targetRva = $targetRva - ($targetRva % 8)
    $targetRaw = $data.Raw + ($targetRva - $data.Rva)
    $imageBase = U64 $b ($pe + 24 + 24)
    Put64 $b $targetRaw ([uint64]$imageBase + [uint64]$targetRva)
    $page = $targetRva - ($targetRva % 4096)
    Put32 $b $reloc.Raw $page
    Put32 $b ($reloc.Raw + 4) 12
    Put16 $b ($reloc.Raw + 8) ([uint16](0xa000 -bor ($targetRva - $page)))
    Put16 $b ($reloc.Raw + 10) 0
    Put32 $b ($reloc.Header + 8) 12
    Put32 $b ($dd + 5 * 8) $reloc.Rva
    Put32 $b ($dd + 5 * 8 + 4) 12
}

function Add-ExceptionTable([byte[]]$b) {
    $pe = [int](U32 $b 0x3c)
    $opt = $pe + 24
    $dd = $opt + 112
    $reloc = Section $b '.reloc'
    $entry = U32 $b ($opt + 16)
    $tableRva = $reloc.Rva + 0x100
    $tableRaw = $reloc.Raw + 0x100
    Put32 $b $tableRaw $entry
    # Packed ARM64 unwind data: flag 1 and a one-instruction function length.
    # This is a loader probe, not a claim that the whole entry stub is a leaf.
    Put32 $b ($tableRaw + 4) 5
    Put32 $b ($reloc.Header + 8) 0x108
    Put32 $b ($dd + 3 * 8) $tableRva
    Put32 $b ($dd + 3 * 8 + 4) 8
}

function Save-Variant([string]$name, [byte[]]$b) {
    $path = Join-Path $OutDir ($name + '.exe')
    [System.IO.File]::WriteAllBytes($path, $b)
    return $path
}

$original = Join-Path $OutDir 'original.exe'
[System.IO.File]::WriteAllBytes($original, $sourceBytes)

$reloc = Clone-Bytes $sourceBytes
Add-Relocation $reloc
$relocPath = Save-Variant 'relocation' $reloc

$exception = Clone-Bytes $sourceBytes
Add-ExceptionTable $exception
$exceptionPath = Save-Variant 'exception-table' $exception

$both = Clone-Bytes $sourceBytes
Add-Relocation $both
Add-ExceptionTable $both
$bothPath = Save-Variant 'both' $both

$entryZero = Clone-Bytes $sourceBytes
$pe = [int](U32 $entryZero 0x3c)
Put32 $entryZero ($pe + 24 + 16) 0
$entryZeroPath = Save-Variant 'entry-point-zero' $entryZero

function Set-HighBase([byte[]]$b) {
    $pe = [int](U32 $b 0x3c)
    Put64 $b ($pe + 24 + 24) ([uint64]0x140000000)
}

$highBase = Clone-Bytes $sourceBytes
Set-HighBase $highBase
$highBasePath = Save-Variant 'high-base' $highBase

$highReloc = Clone-Bytes $sourceBytes
Set-HighBase $highReloc
Add-Relocation $highReloc
$highRelocPath = Save-Variant 'high-base-relocation' $highReloc

$highException = Clone-Bytes $sourceBytes
Set-HighBase $highException
Add-ExceptionTable $highException
$highExceptionPath = Save-Variant 'high-base-exception-table' $highException

$highBoth = Clone-Bytes $sourceBytes
Set-HighBase $highBoth
Add-Relocation $highBoth
Add-ExceptionTable $highBoth
$highBothPath = Save-Variant 'high-base-both' $highBoth

$paths = @(
    [pscustomobject]@{ Name = 'original'; Path = $original },
    [pscustomobject]@{ Name = 'relocation'; Path = $relocPath },
    [pscustomobject]@{ Name = 'exception-table'; Path = $exceptionPath },
    [pscustomobject]@{ Name = 'both'; Path = $bothPath },
    [pscustomobject]@{ Name = 'entry-point-zero'; Path = $entryZeroPath },
    [pscustomobject]@{ Name = 'high-base'; Path = $highBasePath },
    [pscustomobject]@{ Name = 'high-base-relocation'; Path = $highRelocPath },
    [pscustomobject]@{ Name = 'high-base-exception-table'; Path = $highExceptionPath },
    [pscustomobject]@{ Name = 'high-base-both'; Path = $highBothPath }
)
foreach ($item in $paths) {
    try {
        & ($item.Path)
        $code = $LASTEXITCODE
        Write-Output "PROBE $($item.Name) exit=$code"
        Write-Output "::error::PROBE $($item.Name) exit=$code"
    } catch {
        Write-Output "PROBE $($item.Name) loader-error=$($_.Exception.Message)"
        Write-Output "::error::PROBE $($item.Name) loader-error=$($_.Exception.Message)"
    }
}
