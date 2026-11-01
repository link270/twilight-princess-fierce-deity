param(
    [ValidateSet('stock','marker','roundtrip')][string]$Variant = 'roundtrip'
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$save = Join-Path $project "work\test-$Variant\profile\USA\Card A\01-GZ2E-gczelda2.gci"
if (-not (Test-Path -LiteralPath $save)) {
    throw 'Practice save is missing. Run scripts/install_test_save.py first.'
}
& (Join-Path $PSScriptRoot 'test_in_dusklight.ps1') -Variant $Variant -LoadSave 2
