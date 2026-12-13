[CmdletBinding(SupportsShouldProcess)]
param()
$ErrorActionPreference = 'Stop'
$task = Get-ScheduledTask -TaskName 'CodexAmber-Update' -ErrorAction SilentlyContinue
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
if ($task) {
    if ($task.Actions.Execute -ne "$base\build\tools\Scripts\pythonw.exe" -or
        $task.Actions.Arguments -ne ('-I "' + $base + '\updater\scripts\update.py" --update')) {
        throw 'The existing task is not managed by this installer. Review it before continuing.'
    }
    if ($PSCmdlet.ShouldProcess($task.TaskName, 'Disable automatic updates')) {
        Disable-ScheduledTask -InputObject $task | Out-Null
        if ($task.State -eq 'Running') { Write-Warning 'A running build may finish. New checks are disabled.' }
    }
}
if ($PSCmdlet.ShouldProcess('Current user PATH', 'Remove CodexAmber entries')) {
    & "$PSScriptRoot\launcher.ps1" -Remove
}
