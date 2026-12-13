[CmdletBinding()]
param([switch]$InstallPrerequisites, [switch]$MakeDefault, [switch]$AutoUpdate, [switch]$NoPath)
if ($MakeDefault -and $NoPath) { throw 'Choose either -MakeDefault or -NoPath.' }
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$work = Join-Path $base 'build'
$python = Join-Path $work 'tools\Scripts\python.exe'
$rust = Join-Path $work 'cargo\bin\rustup.exe'

if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Use 64-bit PowerShell on x64 Windows.' }
if (!(Test-Path "$base\bin\codex.exe") -and (Get-PSDrive -Name $base.Substring(0,1)).Free -lt 30GB) {
    throw 'Free at least 30 GiB on the installation drive.'
}
$interpreter = & "$PSScriptRoot\prerequisites.ps1" -Install:$InstallPrerequisites
Write-Host '[1/4] Preparing private Python tools'
New-Item -ItemType Directory -Path $work -Force | Out-Null
if (!(Test-Path $python)) {
    & $interpreter -I -m venv "$work\tools"
    if ($LASTEXITCODE) { throw 'Could not create a Python 3.14 environment.' }
}
& $python -I -c "import sys,struct;sys.exit(0 if sys.version_info[:2]==(3,14) and struct.calcsize('P')==8 else 1)"
if ($LASTEXITCODE) { throw 'Python 3.14 x64 required.' }
& $python -I -c "import importlib.metadata as m,sys;d={p.name.lower().replace('_','-'):p.version for p in m.distributions()};sys.exit(any(d.get(n)!=v for n,v in (('pywinpty','3.1.2'),('cmake','3.31.10'),('ninja','1.13.2'),('protoc-wheel-0','30.2'),('wcwidth','0.9.6'))))"
if ($LASTEXITCODE) {
    & $python -I -m pip --isolated install --only-binary=:all: --require-hashes -r "$PSScriptRoot\requirements.txt"
    if ($LASTEXITCODE) { throw 'Could not install verified Windows Python wheels.' }
}
Write-Host '[2/4] Preparing isolated Rust tools'
if (!(Test-Path $rust)) {
    $url = 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe'
    $dir = Join-Path $work ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $dir | Out-Null
    $installer = Join-Path $dir 'rustup-init.exe'
    $hash = ((Invoke-RestMethod "$url.sha256").ToString().Trim() -split '\s+')[0]
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $installer
    if ($hash -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash $installer).Hash -ne $hash) {
        throw 'Rust installer checksum mismatch.'
    }
    $oldCargo = $env:CARGO_HOME
    $oldRust = $env:RUSTUP_HOME
    try {
        $env:CARGO_HOME = "$work\cargo"
        $env:RUSTUP_HOME = "$work\rustup"
        & $installer -y --no-modify-path --profile minimal --default-toolchain none
        if ($LASTEXITCODE) { throw 'Rust setup failed.' }
    } finally {
        $env:CARGO_HOME = $oldCargo
        $env:RUSTUP_HOME = $oldRust
    }
}
Write-Host '[3/4] Building or checking CodexAmber'
& $python -I "$PSScriptRoot\update.py" --install
if ($LASTEXITCODE -or !(Test-Path "$base\bin\codex.exe")) { throw "Check $base\update.log and $base\build.log" }
Write-Host '[4/4] Preparing the launcher'
& "$PSScriptRoot\install-settings.ps1" -NoPath:$NoPath
if (!$NoPath) { & "$PSScriptRoot\launcher.ps1" -MakeDefault:$MakeDefault }
if ($AutoUpdate) { & "$PSScriptRoot\enable-updates.ps1" }
Write-Host "Ready. Start with $base\bin\codex.exe"
if (!$NoPath) { Write-Host 'Restart your terminal and run codex-amber.' }
if (!(Test-Path "$base\bin\amber-build.json")) {
    Write-Warning 'Appearance is pending. Close all Amber sessions, then run CodexAmber-Update or rerun install.ps1.'
}
