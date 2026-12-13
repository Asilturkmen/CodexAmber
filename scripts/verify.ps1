# Check the command paths a new terminal will see, without restarting the user's session.
[CmdletBinding()]
param([switch]$RequireDefault, [switch]$RequireUpdates, [switch]$NoPath)
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$exe = Join-Path $base 'bin\codex.exe'
$tools = Join-Path $base 'build\tools\Scripts'
if (!(Test-Path -LiteralPath $exe)) { throw 'CodexAmber has not been installed.' }
& $exe --version
if ($LASTEXITCODE) { throw 'Cannot start the Amber CLI.' }
& "$tools\python.exe" -I "$PSScriptRoot\..\tests\probe.py" $exe --wrap
if ($LASTEXITCODE) { throw 'The offline terminal check failed.' }
if (Test-Path -LiteralPath "$base\bin\amber-build.json") {
    $build = Get-Content -Raw -Encoding UTF8 "$base\bin\amber-build.json" | ConvertFrom-Json
    if ($build.revision -ge 3) {
        & "$tools\python.exe" -I "$PSScriptRoot\..\tests\probe.py" $exe --wrap --style custom
        if ($LASTEXITCODE) { throw 'The isolated custom appearance check failed.' }
    }
}
if (!$NoPath) {
    $original = $env:Path
    try {
        $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
        $launcher = (Get-Command codex-amber -ErrorAction Stop).Source
        if ($launcher -ne "$base\commands\codex-amber.exe") { throw "Unexpected codex-amber command at $launcher" }
        Write-Host "Launcher $launcher"
        & $launcher --version
        if ($LASTEXITCODE) { throw 'Cannot launch codex-amber.' }
        if ($RequireDefault) {
            $default = (Get-Command codex -ErrorAction Stop).Source
            if ($default -ne $exe) { throw "codex resolves to $default. Use codex-amber and check command precedence." }
            Write-Host "Default $default"
        }
    } finally { $env:Path = $original }
}
if ($RequireUpdates) {
    $task = Get-ScheduledTask -TaskName 'CodexAmber-Update' -ErrorAction Stop
    if ($task.State -eq 'Disabled' -or $task.Principal.RunLevel -ne 'Limited' -or
        $task.Actions.Execute -ne "$tools\pythonw.exe" -or
        $task.Actions.Arguments -ne ('-I "' + $base + '\updater\scripts\update.py" --update')) {
        throw 'Update task is disabled or has unexpected settings.'
    }
    Write-Host "Update task $($task.State)"
}
Write-Host 'CodexAmber checks passed.'
