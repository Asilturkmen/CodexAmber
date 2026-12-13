[CmdletBinding()]
param([switch]$MakeDefault, [switch]$Remove, [switch]$Preview)
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$bin = Join-Path $base 'bin'
$commands = Join-Path $base 'commands'
if (!$Remove -and !(Test-Path -LiteralPath "$bin\codex.exe")) { throw 'Install Amber before configuring the launcher.' }
if ($base.Contains(';')) { throw 'The user directory cannot contain a semicolon.' }
if (!$Remove -and !$Preview) {
    New-Item -ItemType Directory -Force -Path $commands | Out-Null
    $launcher = Join-Path $commands 'codex-amber.cmd'
    $line = '@"%~dp0..\bin\codex.exe" %*'
    if ((Test-Path $launcher) -and [IO.File]::ReadAllText($launcher).Trim() -ne $line) {
        throw 'Existing custom launcher found. Leaving it unchanged.'
    }
    [IO.File]::WriteAllText($launcher, $line + [Environment]::NewLine, [Text.Encoding]::ASCII)
}

# Preserve the registry type and unexpanded variables such as %USERPROFILE%.
$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', !$Preview)
try {
    $opts = [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames
    $old = $key.GetValue('Path', $null, $opts)
    $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
    if ($null -ne $old) { $kind = $key.GetValueKind('Path') }
    $parts = @()
    if ($old) {
        $parts = @($old.Split(';') | Where-Object {
            $_ -ne $commands -and (!( $Remove -or $MakeDefault ) -or $_ -ne $bin)
        })
    }
    if (!$Remove) {
        $parts += $commands
        if ($MakeDefault) { $parts = @($bin) + $parts }
    }
    $new = $parts -join ';'
    if ($Preview) {
        return [pscustomobject]@{Default=($parts[0] -eq $bin); Launcher=($parts -contains $commands); Changed=($old -cne $new)}
    }
    if ($old -cne $new) {
        if ($key.GetValue('Path', $null, $opts) -cne $old) { throw 'User PATH changed. Retry.' }
        $key.SetValue('Path', $new, $kind)
        if ($key.GetValue('Path', $null, $opts) -cne $new) { throw 'Could not verify user PATH.' }
    }
} finally { $key.Close() }

if ($old -cne $new) {
    if (!('Amber.EnvironmentNotice' -as [type])) {
        Add-Type -Namespace Amber -Name EnvironmentNotice -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode)] public static extern System.IntPtr SendMessageTimeout(System.IntPtr h,uint msg,System.UIntPtr w,string text,uint flags,uint ms,out System.UIntPtr result);'
    }
    $result = [UIntPtr]::Zero
    [void][Amber.EnvironmentNotice]::SendMessageTimeout([IntPtr]65535,26,[UIntPtr]::Zero,'Environment',2,1500,[ref]$result)
}
if ($Remove) {
    Write-Host 'Removed Amber paths for this user. Reopen your terminal.'
    return
}
$original = $env:Path
try {
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
    $resolved = (Get-Command codex-amber -ErrorAction Stop).Source
    if ($resolved -ne $launcher) { throw 'Another launcher is taking precedence over codex-amber.' }
    if ($MakeDefault -and (Get-Command codex -ErrorAction Stop).Source -ne "$bin\codex.exe") {
        Write-Warning 'Another codex command takes precedence. Use codex-amber or the exact executable path.'
    }
    & $launcher --version
    if ($LASTEXITCODE) { throw 'The launcher test failed.' }
} finally { $env:Path = $original }
