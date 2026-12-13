# Readiness checks have no side effects unless -Install is passed.
[CmdletBinding()]
param([switch]$Install)
$ErrorActionPreference = 'Stop'
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'

function Test-AmberCpp {
    if (!(Test-Path $vswhere)) { return $false }
    $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    $kits = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows Kits\Installed Roots' -ErrorAction SilentlyContinue).KitsRoot10
    if (!$kits) { $kits = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10' }
    return ($vs -and (Test-Path "$kits\Include\*\um\Windows.h") -and (Test-Path "$kits\Lib\*\um\x64\kernel32.lib"))
}

function Find-AmberPython {
    $candidates = @("$env:LOCALAPPDATA\Programs\Python\Python314\python.exe", "$env:ProgramFiles\Python314\python.exe")
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        $candidates += @(& py.exe -0p | ForEach-Object {
            if ($_ -match '([A-Za-z]:\\.+\\python\.exe)\s*$') { $Matches[1] }
        })
    }
    $candidates += @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if ($candidate -like '*\Microsoft\WindowsApps\python.exe' -or !(Test-Path -LiteralPath $candidate)) { continue }
        & $candidate -I -c "import struct,sys;sys.exit(0 if sys.version_info[:2]==(3,14) and struct.calcsize('P')==8 else 1)"
        if (!$LASTEXITCODE) { return $candidate }
    }
}

function Install-AmberPrerequisite([string]$Id, [string]$Options) {
    if (!$Install) { throw "Missing $Id. Rerun with -InstallPrerequisites or install it manually." }
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        throw "WinGet is unavailable. Install $Id manually or install Microsoft App Installer."
    }
    $arguments = @('install','--id',$Id,'--exact','--source','winget')
    if ($Id -eq 'Python.Python.3.14') { $arguments += @('--architecture','x64') }
    if ($Options) { $arguments += @('--override',$Options) }
    Write-Host "Installing $Id using WinGet. Review any license or Windows approval prompts."
    & winget.exe @arguments | Out-Host
    if ($LASTEXITCODE) { throw "WinGet could not install $Id. Check its message above before retrying." }
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ';' + $env:Path
}

if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Install-AmberPrerequisite 'Git.Git'
    if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Reopen PowerShell to pick up Git.' }
}
$python = Find-AmberPython
if (!$python) {
    Install-AmberPrerequisite 'Python.Python.3.14'
    $python = Find-AmberPython
    if (!$python) { throw 'Reopen PowerShell after installing Python 3.14 x64.' }
}
if (!(Test-AmberCpp)) {
    Install-AmberPrerequisite 'Microsoft.VisualStudio.2022.BuildTools' '--wait --passive --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended'
    if (!(Test-AmberCpp)) { throw 'Check the Desktop development with C++ workload and Windows SDK in Visual Studio Installer.' }
}
return $python
