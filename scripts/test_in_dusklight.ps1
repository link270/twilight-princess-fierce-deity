param(
    [string]$Dusklight = "$env:USERPROFILE\Documents\Dusklight\dusklight.exe",
    [ValidateRange(0,3)][int]$LoadSave = 2,
    [switch]$StockSwords,
    [switch]$OneKTextures,
    [switch]$NoMidna,
    [switch]$PrepareOnly,
    [switch]$Smoke,
    [ValidateRange(5,60)][int]$SmokeSeconds = 20
)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name dusklight -ErrorAction SilentlyContinue) { throw 'Close Dusklight before preparing or running the isolated release test.' }
$project = Split-Path $PSScriptRoot -Parent
$normal = Join-Path $env:APPDATA 'TwilitRealm\Dusklight'
$normalConfig = Get-Content -LiteralPath (Join-Path $normal 'config.json') -Raw | ConvertFrom-Json
$profile = Join-Path $project 'work\test-release\profile'
$mods = Join-Path $project 'work\test-release\mods'
$logs = Join-Path $project 'reports\runtime-release'
New-Item -ItemType Directory -Path $profile,$mods,$logs -Force | Out-Null
foreach ($name in @('tp-fierce-deity.dusk','tp-midna-majora-mask.dusk')) {
    $source = Join-Path $project "packages\$name"
    if (-not (Test-Path -LiteralPath $source)) { throw 'Run python scripts/package_mods.py first.' }
    Copy-Item -LiteralPath $source -Destination (Join-Path $mods $name) -Force
}
$unexpected = Get-ChildItem -LiteralPath $mods -Filter *.dusk | Where-Object { $_.Name -notin @('tp-fierce-deity.dusk','tp-midna-majora-mask.dusk') }
if ($unexpected) { throw 'Unexpected mods in isolated release folder; retained for review.' }
$id = 'local.mitch.tp_link_hw_animation'.Replace('_','__').Replace('.','_')
$midnaId = 'local.mitch.tp_midna_majora_mask'.Replace('_','__').Replace('.','_')
$settings = @{
    'backend.isoPath' = $normalConfig.'backend.isoPath'
    'backend.wasPresetChosen' = $true
    'game.autoSave' = $false
    'game.lastSelectedGameModeId' = 'vanilla'
}
foreach ($builtin in @('dev.twilitrealm.luau')) {
    $escaped = $builtin.Replace('_','__').Replace('.','_')
    $settings["mod.$escaped.enabled"] = $false
}
$settings["mod.$id.enabled"] = $true
$settings["mod.$midnaId.enabled"] = -not $NoMidna
$settings["mod.$id.replaceSwords"] = $true
$settings["mod.$id.use2KTextures"] = $true
$previousPath = Join-Path $profile 'config.json'
if (Test-Path -LiteralPath $previousPath) {
    $previous = Get-Content -LiteralPath $previousPath -Raw | ConvertFrom-Json
    foreach ($name in @("mod.$id.replaceSwords","mod.$id.use2KTextures")) {
        if ($previous.PSObject.Properties.Name -contains $name) { $settings[$name] = [bool]$previous.$name }
    }
} else {
    # Carry the earlier isolated test's sword preference across on first setup only.
    $legacyPath = Join-Path $project 'work\test-hw-animation\profile\config.json'
    if (Test-Path -LiteralPath $legacyPath) {
        $legacy = Get-Content -LiteralPath $legacyPath -Raw | ConvertFrom-Json
        $oldId = 'local.mitch.tp_fd_swords'.Replace('_','__').Replace('.','_')
        $oldKey = "mod.$oldId.replaceSwords"
        if ($legacy.PSObject.Properties.Name -contains $oldKey) { $settings["mod.$id.replaceSwords"] = [bool]$legacy.$oldKey }
    }
}
if ($PSBoundParameters.ContainsKey('StockSwords')) { $settings["mod.$id.replaceSwords"] = -not $StockSwords }
if ($PSBoundParameters.ContainsKey('OneKTextures')) { $settings["mod.$id.use2KTextures"] = -not $OneKTextures }
$settings | ConvertTo-Json | Set-Content -LiteralPath $previousPath -Encoding utf8
$save = 'USA\Card A\01-GZ2E-gczelda2.gci'
$destination = Join-Path $profile $save
if (-not (Test-Path -LiteralPath $destination)) {
    foreach ($candidate in @('work\test-hw-animation\profile','work\test-roundtrip\profile')) {
        $source = Join-Path (Join-Path $project $candidate) $save
        if (Test-Path -LiteralPath $source) {
            New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
            Copy-Item -LiteralPath $source -Destination $destination
            break
        }
    }
}
if ($LoadSave -ne 0 -and -not (Test-Path -LiteralPath $destination)) { throw 'No prepared practice save. Use -LoadSave 0, or install a local test checkpoint first.' }
if ($PrepareOnly) { Write-Output "Prepared isolated release profile: $profile"; return }
$launchArgs = @('--user-dir',$profile,'--mods',$mods,'--log-dir',$logs,'--log-level','debug','--load-save',"$LoadSave",$normalConfig.'backend.isoPath')
if ($Smoke) {
    $quoted = ($launchArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $process = Start-Process -FilePath $Dusklight -ArgumentList $quoted -WindowStyle Hidden -PassThru `
        -WorkingDirectory (Split-Path $Dusklight -Parent) `
        -RedirectStandardOutput (Join-Path $logs 'stdout.log') -RedirectStandardError (Join-Path $logs 'stderr.log')
    if (-not $process.WaitForExit($SmokeSeconds * 1000)) {
        Stop-Process -Id $process.Id
        if (-not $process.WaitForExit(5000)) { throw "Test process did not finish stopping: $($process.Id)" }
    }
    elseif ($process.ExitCode -ne 0) { throw "Dusklight exited: $($process.ExitCode). Inspect $logs" }
    Write-Output "Release startup check complete. Inspect $logs; visual acceptance remains separate."
} else {
    & $Dusklight @launchArgs
}
