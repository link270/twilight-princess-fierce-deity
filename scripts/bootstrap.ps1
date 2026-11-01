param(
    [string]$Python = "$env:LOCALAPPDATA\Programs\Thonny\python.exe"
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$project = Split-Path $PSScriptRoot -Parent
$vendor = Join-Path $project 'vendor'
New-Item -ItemType Directory -Path $vendor -Force | Out-Null

function Fetch-Checked($Url, $Filename, $Hash) {
    $file = Join-Path $vendor $Filename
    if (-not (Test-Path -LiteralPath $file)) { Invoke-WebRequest $Url -OutFile $file }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $Hash) {
        throw "Checksum mismatch: $Filename. File retained for inspection."
    }
    return $file
}

$helperCommit = '25014ae2fce7aa153893cde181d83d51f3b5d2d1'
$helpers = Join-Path $vendor 'tp-model-helpers'
if (-not (Test-Path -LiteralPath $helpers)) {
    & git clone 'https://github.com/skilarmbabcock/Twilight-Princess-Model-Helpers-Gamecube-Edition.git' $helpers
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
    & git -C $helpers checkout --detach $helperCommit
    if ($LASTEXITCODE -ne 0) { throw 'Pinned checkout failed' }
}
if ((& git -C $helpers rev-parse HEAD) -ne $helperCommit) { throw 'Unexpected helpers revision' }
# wwrando is committed as ordinary files in this pinned fork, despite its stale .gitmodules.

$superZip = Fetch-Checked `
    'https://github.com/RenolY2/SuperBMD/releases/download/v2.5.0/SuperBMD_2.5.0.zip' `
    'SuperBMD_2.5.0.zip' '6F5E7FF25B9DA61EDA0BA3F4C9B5CB53B3702CDC5CA515C9E41C839F9398ACD6'
$superDir = Join-Path $vendor 'superbmd-2.5.0'
if (-not (Test-Path -LiteralPath (Join-Path $superDir 'SuperBMD.exe'))) {
    Expand-Archive -LiteralPath $superZip -DestinationPath $superDir
}
$blenderZip = Fetch-Checked `
    'https://download.blender.org/release/Blender3.6/blender-3.6.23-windows-x64.zip' `
    'blender-3.6.23-windows-x64.zip' 'E3296EBA7EAB32C2E5182459EC7614AF32224EEE2BD32C9D0A08FFD751C54F3B'
if (-not (Test-Path -LiteralPath (Join-Path $vendor 'blender-3.6.23-windows-x64\blender.exe'))) {
    Expand-Archive -LiteralPath $blenderZip -DestinationPath $vendor
}

$venvPython = Join-Path $project '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $Python -m venv (Join-Path $project '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Python venv creation failed' }
}
& $venvPython -m pip install --disable-pip-version-check -r (Join-Path $project 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }

$docs = Join-Path $vendor 'dusklight-modding-2.0.3.md'
if (-not (Test-Path -LiteralPath $docs)) {
    Invoke-WebRequest 'https://raw.githubusercontent.com/TwilitRealm/dusklight/40457c6adb381928e4b5fef6ed459ed291edd5e2/docs/modding.md' -OutFile $docs
}
Write-Output 'Project tools ready. No system Blender or emulator configuration changed.'
