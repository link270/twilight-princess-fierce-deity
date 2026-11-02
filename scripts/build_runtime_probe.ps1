param(
    [string]$DusklightDir = "$env:USERPROFILE\Documents\Dusklight",
    [string]$ClangCl = ''
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$pin = '40457c6adb381928e4b5fef6ed459ed291edd5e2'
$auroraPin = '3227d76c60e1e782ca576610bce61c9e7744d8be'
$sdk = Join-Path $project 'vendor\dusklight-sdk-2.0.3'
$build = Join-Path $project 'work\runtime-probe-clang-build'
$reports = Join-Path $project 'reports'
New-Item -ItemType Directory -Path $reports -Force | Out-Null
if (-not (Test-Path -LiteralPath $sdk)) {
    New-Item -ItemType Directory -Path $sdk | Out-Null
    & git -C $sdk init --quiet
    if ($LASTEXITCODE) { throw 'SDK git init failed' }
    & git -C $sdk fetch --depth 1 https://github.com/TwilitRealm/dusklight.git $pin
    if ($LASTEXITCODE) { throw 'SDK fetch failed' }
    & git -C $sdk -c advice.detachedHead=false checkout FETCH_HEAD
    if ($LASTEXITCODE) { throw 'SDK checkout failed' }
}
$head = & git -C $sdk rev-parse HEAD
if ($LASTEXITCODE -or $head -ne $pin) { throw "SDK revision differs from required $pin; existing checkout retained." }
if (-not (Test-Path -LiteralPath (Join-Path $sdk 'extern\aurora\include\dolphin'))) {
    & git -C $sdk submodule update --init --depth 1 extern/aurora
    if ($LASTEXITCODE) { throw 'Aurora header fetch failed' }
}
$auroraHead = & git -C (Join-Path $sdk 'extern\aurora') rev-parse HEAD
if ($LASTEXITCODE -or $auroraHead -ne $auroraPin) { throw 'Unexpected Aurora SDK revision' }
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw 'Visual Studio C++ x64 build tools are required.' }
Import-Module (Join-Path $vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
if (-not $ClangCl) {
    $compiler = Get-Command clang-cl.exe -ErrorAction SilentlyContinue
    if ($compiler) { $ClangCl = $compiler.Source }
}
if (-not (Test-Path -LiteralPath $ClangCl)) { throw 'Clang-cl is required; pass -ClangCl with its installed path.' }
# Clang preserves SDK metadata marked used. The MSVC cl release build omitted
# the metadata header/import records and was rejected by Dusklight at startup.
& (Join-Path $project '.venv\Scripts\python.exe') (Join-Path $project 'scripts\refine_hw_face.py') --runtime-manifest
if ($LASTEXITCODE) { throw 'Facial audit fingerprint generation failed' }
$implib = Join-Path $DusklightDir 'sdk\windows-amd64.lib'
if (-not (Test-Path -LiteralPath $implib)) { throw 'Dusklight 2.0.3 Windows x64 SDK import library is missing.' }
& cmake -S (Join-Path $project 'native\runtime-probe') -B $build -G Ninja "-DCMAKE_CXX_COMPILER=$ClangCl" -DCMAKE_BUILD_TYPE=Release "-DDUSK_GAME_EXE=$implib" *> (Join-Path $reports 'runtime-probe-clang-configure.log')
if ($LASTEXITCODE) { throw 'Configure failed; see reports/runtime-probe-clang-configure.log' }
& cmake --build $build --parallel 2 *> (Join-Path $reports 'runtime-probe-clang-build.log')
if ($LASTEXITCODE) { throw 'Build failed; see reports/runtime-probe-clang-build.log' }
$bundle = Join-Path $project 'dist\tp-link-hw-runtime-probe.dusk'
Copy-Item -LiteralPath (Join-Path $build 'mods\tp_fd_runtime_probe.dusk') -Destination $bundle -Force
@{
    sdk_commit = $pin
    aurora_commit = $auroraPin
    compiler = $ClangCl
    platform = 'windows-amd64'
    bundle = $bundle
    sha256 = (Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash.ToLowerInvariant()
    behavior = 'Read-only indexed-resource and facial-consumer fingerprints'
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $reports 'runtime-probe-build.json') -Encoding utf8
Write-Output $bundle
