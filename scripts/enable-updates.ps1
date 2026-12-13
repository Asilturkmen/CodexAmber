# Install a private snapshot. Changes in the Git working tree do not run automatically.
$ErrorActionPreference = 'Stop'
$name = 'CodexAmber-Update'
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$python = Join-Path $base 'build\tools\Scripts\pythonw.exe'
$dest = Join-Path $base 'updater'
$account = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$existing = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($existing -and ($existing.State -eq 'Running' -or $existing.Actions.Execute -ne $python)) {
    throw 'Check the existing task before replacing it'
}
foreach ($item in $python,"$base\bin\codex.exe","$base\build\cargo\bin\rustup.exe") {
    if (!(Test-Path -LiteralPath $item -PathType Leaf)) { throw "Missing $item" }
}
New-Item -ItemType Directory -Force -Path "$dest\scripts","$dest\tests" | Out-Null
foreach ($file in 'patch.py','paste.py','v8-crate.py','update.py','build.ps1') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination "$dest\scripts" -Force
}
Copy-Item -LiteralPath "$PSScriptRoot\..\tests\probe.py" -Destination "$dest\tests" -Force
$action = New-ScheduledTaskAction -Execute $python -Argument ('-I "' + $dest + '\scripts\update.py" --update') -WorkingDirectory $dest
$triggers = @(
    New-ScheduledTaskTrigger -Daily -At '10:00'
    New-ScheduledTaskTrigger -AtLogOn -User $account
)
$principal = New-ScheduledTaskPrincipal -UserId $account -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Principal $principal -Settings $settings -Description 'Check official OpenAI Codex releases and rebuild the local Amber UI patch. Logs under LocalAppData\CodexAmber.' -Force | Select-Object TaskName,State
