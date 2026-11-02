param(
    [string]$Dusklight = "$env:USERPROFILE\Documents\Dusklight\dusklight.exe",
    [ValidateRange(0,3)][int]$LoadSave = 1,
    [switch]$PrepareOnly,
    [switch]$Smoke
)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name dusklight -ErrorAction SilentlyContinue) { throw 'Close Dusklight before the isolated Midna test.' }
$project = Split-Path $PSScriptRoot -Parent
$bundle = Join-Path $project 'packages\tp-midna-majora-mask.dusk'
if (-not (Test-Path -LiteralPath $bundle)) { throw 'Run python scripts/package_mods.py first.' }
$normal = Join-Path $env:APPDATA 'TwilitRealm\Dusklight'
$config = Get-Content -LiteralPath (Join-Path $normal 'config.json') -Raw | ConvertFrom-Json
$profile = Join-Path $project 'work\test-midna-mask\profile'
$mods = Join-Path $project 'work\test-midna-mask\mods'
$logs = Join-Path $project 'reports\runtime-midna-mask'
New-Item -ItemType Directory -Force -Path $profile,$mods,$logs | Out-Null
Copy-Item -LiteralPath $bundle -Destination (Join-Path $mods 'tp-midna-majora-mask.dusk') -Force
$id = 'local.mitch.tp_midna_majora_mask'.Replace('_','__').Replace('.','_')
$settings = @{
    'backend.isoPath' = $config.'backend.isoPath'
    'backend.wasPresetChosen' = $true
    'game.autoSave' = $false
    'game.lastSelectedGameModeId' = 'vanilla'
}
foreach ($builtin in @('dev.twilitrealm.luau')) {
    $escaped = $builtin.Replace('_','__').Replace('.','_')
    $settings["mod.$escaped.enabled"] = $false
}
$settings["mod.$id.enabled"] = $true
$settings | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $profile 'config.json') -Encoding utf8
# Reuse an existing local practice save only on first setup. Never overwrite saves.
$save = 'USA\Card A\01-GZ2E-gczelda2.gci'
$dest = Join-Path $profile $save
if (-not (Test-Path -LiteralPath $dest)) {
    $candidates = @(
        (Join-Path $project "work\test-hw-animation\profile\$save"),
        (Join-Path $project "work\test-roundtrip\profile\$save"),
        (Join-Path $normal $save)
    )
    foreach ($source in $candidates) {
        if (Test-Path -LiteralPath $source) {
            New-Item -ItemType Directory -Force -Path (Split-Path $dest -Parent) | Out-Null
            Copy-Item -LiteralPath $source -Destination $dest
            break
        }
    }
}
if ($LoadSave -ne 0 -and -not (Test-Path -LiteralPath $dest)) {
    throw 'No existing practice save found. Use -LoadSave 0 for the title screen.'
}
if ($PrepareOnly) { Write-Output "Prepared standalone mask profile: $profile"; return }
$launchArgs = @('--user-dir',$profile,'--mods',$mods,'--log-dir',$logs,
    '--log-level','debug','--load-save',"$LoadSave",$config.'backend.isoPath')
if ($Smoke) {
    $quoted = ($launchArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $process = Start-Process -FilePath $Dusklight -ArgumentList $quoted -WindowStyle Hidden `
        -WorkingDirectory (Split-Path $Dusklight -Parent) -PassThru `
        -RedirectStandardOutput (Join-Path $logs 'stdout.log') `
        -RedirectStandardError (Join-Path $logs 'stderr.log')
    if (-not $process.WaitForExit(20000)) {
        Stop-Process -Id $process.Id
        if (-not $process.WaitForExit(5000)) { throw "Test process did not finish stopping: $($process.Id)" }
    }
    elseif ($process.ExitCode -ne 0) { throw "Dusklight exited: $($process.ExitCode). Inspect $logs" }
    Write-Output "Startup check finished. Inspect $logs; appearance still requires a visual check."
} else {
    & $Dusklight @launchArgs
}
