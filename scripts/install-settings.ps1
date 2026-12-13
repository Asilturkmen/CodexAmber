[CmdletBinding()]
param([switch]$NoPath)
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$settings = Join-Path $base 'settings'
$commands = Join-Path $base 'commands'
$python = "$base\build\tools\Scripts\python.exe"
if (!(Test-Path -LiteralPath "$base\bin\codex.exe" -PathType Leaf)) { throw 'Missing Amber CLI.' }
& $python -I -c "from wcwidth import iter_graphemes, wcswidth"
if ($LASTEXITCODE) { throw 'Missing Unicode support. Run install.ps1.' }
$old = "$commands\codex-amber.cmd"
$exe = "$commands\codex-amber.exe"
$hash = "$settings\launcher.sha256"
$legacy = '@"%~dp0..\bin\codex.exe" %*'
if (!$NoPath) {
    if ((Test-Path -LiteralPath $old) -and [IO.File]::ReadAllText($old).Trim() -cne $legacy) {
        throw 'Custom codex-amber.cmd found. Leaving it unchanged.'
    }
    if ((Test-Path -LiteralPath $exe) -and (!(Test-Path -LiteralPath $hash) -or
        (Get-FileHash -LiteralPath $exe).Hash -ne [IO.File]::ReadAllText($hash))) {
        throw 'Custom codex-amber.exe found. Leaving it unchanged.'
    }
}
New-Item -ItemType Directory -Path $settings -Force | Out-Null
foreach ($file in 'settings.py','appearance.py') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $settings -Force
}
if ($NoPath) { return }

# Keep VS environment changes inside the child process.
$stamp = "$settings\launcher-source.sha256"
$fingerprint = (Get-FileHash -LiteralPath "$PSScriptRoot\launcher.rs").Hash
if (!(Test-Path -LiteralPath $exe) -or !(Test-Path -LiteralPath $stamp) -or
    [IO.File]::ReadAllText($stamp) -ne $fingerprint) {
    New-Item -ItemType Directory -Path $commands -Force | Out-Null
    $candidate = Join-Path $settings ('launcher-' + [guid]::NewGuid() + '.exe')
    & powershell.exe -NoProfile -NonInteractive -File "$PSScriptRoot\build.ps1" -LauncherOutput $candidate
    if ($LASTEXITCODE) { throw 'Failed to build the Amber launcher.' }
    if (Test-Path -LiteralPath $exe) {
        [IO.File]::Replace($candidate, $exe, "$settings\launcher.previous")
    } else {
        [IO.File]::Move($candidate, $exe)
    }
    [IO.File]::WriteAllText($hash, (Get-FileHash -LiteralPath $exe).Hash)
    [IO.File]::WriteAllText($stamp, $fingerprint)
}
if (Test-Path -LiteralPath $old) {
    if ([IO.File]::ReadAllText($old).Trim() -cne $legacy) { throw 'Legacy launcher changed.' }
    Move-Item -LiteralPath $old -Destination "$settings\legacy-$([guid]::NewGuid()).cmd.bak"
}
