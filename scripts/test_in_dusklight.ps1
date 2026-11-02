param(
    [ValidateSet('stock','marker','roundtrip','hw','hw-animation')][string]$Variant = 'marker',
    [string]$Dusklight = "$env:USERPROFILE\Documents\Dusklight\dusklight.exe",
    [switch]$CopySaves,
    [ValidateRange(0,3)][int]$LoadSave = 0,
    [switch]$Smoke
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$bundle = Join-Path $project "dist\tp-link-$Variant.dusk"
if (-not (Test-Path -LiteralPath $bundle)) { throw "Build missing bundle: $bundle" }
$normalProfile = Join-Path $env:APPDATA 'TwilitRealm\Dusklight'
$normalConfig = Get-Content -LiteralPath (Join-Path $normalProfile 'config.json') -Raw | ConvertFrom-Json
$profile = Join-Path $project "work\test-$Variant\profile"
$mods = Join-Path $project "work\test-$Variant\mods"
$logs = Join-Path $project "reports\runtime-$Variant"
New-Item -ItemType Directory -Path $profile,$mods,$logs -Force | Out-Null
Copy-Item -LiteralPath $bundle -Destination (Join-Path $mods "tp-link-$Variant.dusk") -Force

# Game settings/saves are separate. Dusklight 2.0.3 still uses shared Aurora graphics caches.
# Do not copy config, credentials, achievements or other mods. Saves are opt-in copies.
$settings = @{
    'backend.isoPath' = $normalConfig.'backend.isoPath'
    'backend.wasPresetChosen' = $true
    'game.autoSave' = $false
    'game.lastSelectedGameModeId' = 'vanilla'
}
$modId = if ($Variant -eq 'hw-animation') { 'local.mitch.tp_link_hw_animation' } else { "local.mitch.tp_link_$Variant" }
$escapedId = $modId.Replace('_','__').Replace('.','_')
$settings["mod.$escapedId.enabled"] = $true
if ($Variant -in @('hw','hw-animation')) {
    $swords = Join-Path $project 'dist\tp-fd-swords.dusk'
    if (-not (Test-Path -LiteralPath $swords)) { throw 'Build missing sword option: .venv/Scripts/python.exe scripts/build_swords.py' }
    $luau = Join-Path (Split-Path $Dusklight -Parent) 'mods\luau_runtime.dusk'
    if (-not (Test-Path -LiteralPath $luau)) { throw 'Dusklight Luau Support is required for the sword option.' }
    Copy-Item -LiteralPath $swords -Destination (Join-Path $mods 'tp-fd-swords.dusk') -Force
    Copy-Item -LiteralPath $luau -Destination (Join-Path $mods 'luau_runtime.dusk') -Force
    $luauId = 'dev.twilitrealm.luau'.Replace('_','__').Replace('.','_')
    $swordsId = 'local.mitch.tp_fd_swords'.Replace('_','__').Replace('.','_')
    $settings["mod.$luauId.enabled"] = $true
    $settings["mod.$swordsId.enabled"] = $true
    # Preserve the menu choice across launcher runs, including a saved false value.
    $swordSetting = "mod.$swordsId.replaceSwords"
    $settings[$swordSetting] = $true
    $previousConfig = Join-Path $profile 'config.json'
    if (Test-Path -LiteralPath $previousConfig) {
        $previousSettings = Get-Content -LiteralPath $previousConfig -Raw | ConvertFrom-Json
        if ($previousSettings.PSObject.Properties.Name -contains $swordSetting) {
            $settings[$swordSetting] = [bool]$previousSettings.$swordSetting
        }
    }
}
$settings | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $profile 'config.json') -Encoding utf8
if ($CopySaves) {
    $region = Join-Path $normalProfile 'USA'
    if (Test-Path -LiteralPath $region) {
        if (Test-Path -LiteralPath (Join-Path $profile 'USA')) {
            throw 'Test profile already has USA save data. Retained; omit -CopySaves to reuse it.'
        }
        Copy-Item -LiteralPath $region -Destination $profile -Recurse
    }
}
if ($LoadSave -ne 0 -and -not (Test-Path -LiteralPath (Join-Path $profile 'USA'))) {
    throw 'No test save copy exists. Use -CopySaves, or load a save manually in the test profile.'
}

$launchArgs = @('--user-dir',$profile,'--mods',$mods,'--log-dir',$logs,
    '--log-level','debug','--load-save',"$LoadSave",$normalConfig.'backend.isoPath')
if ($Smoke) {
    # This proves startup/registration only. It cannot prove visual or animation correctness.
    $launchArgs = @('--backend','null') + $launchArgs
    $quoted = ($launchArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $process = Start-Process -FilePath $Dusklight -ArgumentList $quoted `
        -WorkingDirectory (Split-Path $Dusklight -Parent) -WindowStyle Hidden -PassThru
    if (-not $process.WaitForExit(20000)) {
        Stop-Process -Id $process.Id
        Write-Output '20-second smoke interval completed; test process stopped.'
    } else {
        Write-Output "Test process exited: $($process.ExitCode)"
    }
    Write-Output "Inspect logs: $logs"
} else {
    Write-Output "Starting isolated $Variant test. Normal profile: $normalProfile. Test profile: $profile."
    & $Dusklight @launchArgs
}
