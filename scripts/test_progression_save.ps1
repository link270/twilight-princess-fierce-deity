param(
    [ValidateSet('stock','marker','roundtrip','hw','hw-animation')][string]$Variant = 'roundtrip',
    [switch]$OriginalColors,
    [switch]$OriginalTextures,
    [switch]$PreviousTextures,
    [switch]$LighterTextures,
    [switch]$OneKTextures,
    [switch]$NoAttachment,
    [switch]$NoRuntimeAudit
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$save = Join-Path $project "work\test-$Variant\profile\USA\Card A\01-GZ2E-gczelda2.gci"
if (-not (Test-Path -LiteralPath $save)) {
    throw 'Practice save is missing. Run scripts/install_test_save.py first.'
}
& (Join-Path $PSScriptRoot 'test_in_dusklight.ps1') -Variant $Variant -LoadSave 2 -OriginalColors:$OriginalColors -OriginalTextures:$OriginalTextures -PreviousTextures:$PreviousTextures -LighterTextures:$LighterTextures -OneKTextures:$OneKTextures -NoAttachment:$NoAttachment -NoRuntimeAudit:$NoRuntimeAudit
