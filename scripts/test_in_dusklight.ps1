param(
    [ValidateSet('stock','marker','roundtrip','hw','hw-animation')][string]$Variant = 'marker',
    [string]$Dusklight = "$env:USERPROFILE\Documents\Dusklight\dusklight.exe",
    [switch]$CopySaves,
    [ValidateRange(0,3)][int]$LoadSave = 0,
    [switch]$OriginalColors,
    [switch]$OriginalTextures,
    [switch]$PreviousTextures,
    [switch]$LighterTextures,
    [switch]$OneKTextures,
    [switch]$NoAttachment,
    [switch]$NoRuntimeAudit,
    [switch]$Smoke,
    [switch]$PrepareOnly,
    [ValidateRange(5,60)][int]$SmokeSeconds = 20
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$bundle = Join-Path $project "dist\tp-link-$Variant.dusk"
if ($OriginalColors) {
    if ($Variant -ne 'hw') { throw '-OriginalColors applies only to -Variant hw.' }
    $bundle = Join-Path $project 'dist\tp-link-hw-before-colors.dusk'
}
if ($OriginalTextures) {
    if ($Variant -ne 'hw-animation') { throw '-OriginalTextures applies only to -Variant hw-animation.' }
    $bundle = Join-Path $project 'dist\tp-link-hw-animation-before-textures.dusk'
}
if (@($OriginalTextures,$PreviousTextures,$LighterTextures,$OneKTextures).Where({ $_.IsPresent }).Count -gt 1) { throw 'Choose only one texture comparison flag.' }
if ($PreviousTextures) {
    if ($Variant -ne 'hw-animation') { throw '-PreviousTextures applies only to -Variant hw-animation.' }
    $bundle = Join-Path $project 'dist\tp-link-hw-animation-before-botw-textures.dusk'
}
if ($LighterTextures) {
    if ($Variant -ne 'hw-animation') { throw '-LighterTextures applies only to -Variant hw-animation.' }
    $bundle = Join-Path $project 'dist\tp-link-hw-animation-before-dark-textures.dusk'
}
if ($OneKTextures) {
    if ($Variant -ne 'hw-animation') { throw '-OneKTextures applies only to -Variant hw-animation.' }
    $bundle = Join-Path $project 'dist\tp-link-hw-animation-1k.dusk'
}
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
    $attachment = Join-Path $project 'dist\tp-link-hw-attachment.dusk'
    if (-not $NoAttachment) {
        if (-not (Test-Path -LiteralPath $attachment)) { throw 'Build missing attachment companion: scripts/build_attachment.ps1' }
        Copy-Item -LiteralPath $attachment -Destination (Join-Path $mods 'tp-link-hw-attachment.dusk') -Force
    }
    $attachmentId = 'local.mitch.tp_link_hw_attachment'.Replace('_','__').Replace('.','_')
    $settings["mod.$attachmentId.enabled"] = -not $NoAttachment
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
if ($Variant -eq 'hw-animation') {
    $hairMotion = Join-Path $project 'dist\tp-link-hw-hair-motion.dusk'
    if (-not (Test-Path -LiteralPath $hairMotion)) { throw 'Build missing cosmetic hair companion: scripts/build_hair_motion.ps1' }
    Copy-Item -LiteralPath $hairMotion -Destination (Join-Path $mods 'tp-link-hw-hair-motion.dusk') -Force
    $hairMotionId = 'local.mitch.tp_link_hw_hair_motion'.Replace('_','__').Replace('.','_')
    $settings["mod.$hairMotionId.enabled"] = $true
    $audit = Join-Path $project 'dist\tp-link-hw-runtime-probe.dusk'
    if (-not $NoRuntimeAudit) {
        if (-not (Test-Path -LiteralPath $audit)) { throw 'Build missing read-only audit companion: scripts/build_runtime_probe.ps1' }
        Copy-Item -LiteralPath $audit -Destination (Join-Path $mods 'tp-link-hw-runtime-probe.dusk') -Force
    }
    $auditId = 'local.mitch.tp_link_hw_runtime_probe'.Replace('_','__').Replace('.','_')
    $settings["mod.$auditId.enabled"] = -not $NoRuntimeAudit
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

if ($PrepareOnly) { Write-Output "Prepared isolated $Variant test profile and bundles."; return }

$launchArgs = @('--user-dir',$profile,'--mods',$mods,'--log-dir',$logs,
    '--log-level','debug','--load-save',"$LoadSave",$normalConfig.'backend.isoPath')
if ($Smoke) {
    # Use the regular graphics backend: --backend null stopped before mod activation on this build.
    # This checks startup only; visual/animation validation still requires a person.
    $quoted = ($launchArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $process = Start-Process -FilePath $Dusklight -ArgumentList $quoted `
        -WorkingDirectory (Split-Path $Dusklight -Parent) -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs 'smoke-stdout.log') `
        -RedirectStandardError (Join-Path $logs 'smoke-stderr.log') -PassThru
    if (-not $process.WaitForExit($SmokeSeconds * 1000)) {
        Stop-Process -Id $process.Id
        Write-Output "$SmokeSeconds-second smoke interval completed; test process stopped."
    } else {
        if ($process.ExitCode -ne 0) { throw "Startup test exited: $($process.ExitCode). Inspect $logs" }
        Write-Output "Test process exited: $($process.ExitCode)"
    }
    Write-Output "Inspect logs: $logs"
} else {
    Write-Output "Starting isolated $Variant test. Normal profile: $normalProfile. Test profile: $profile."
    & $Dusklight @launchArgs
}
