# CodexAmber installation guide for coding agents

Use this guide when the user asks to install CodexAmber. Explain the changes in the user's language. Carry out the work in a local Windows terminal and finish with the verification results. A remote Linux sandbox cannot install this Windows application on the user's computer.

## 1. Check the target

- Use native 64-bit PowerShell on x64 Windows as the intended user. Keep the active Codex session open.
- Check for an existing install at `$env:LOCALAPPDATA\CodexAmber`. Keep the official CLI and existing login. Never copy tokens or edit the user's Codex config, shell profile, host app database or machine PATH.
- Reserve at least 30 GiB free for the source build, plus space for any missing Windows development tools. Allow tens of minutes or more for downloads and compilation. Show progress during the build.
- Full setup installs missing dependencies via WinGet, adds two directories to the user PATH and creates a limited Windows update task. Use the user's requested scope. Respect Windows, Codex and organizational approvals. A package installer can require user interaction, license acceptance or a reboot. Do not bypass execution policies or restart the computer.

## 2. Get a clean checkout

Use the public upstream repository. If Git is missing, use `winget install --id Git.Git --exact --source winget` and refresh the process PATH. Use a fresh temporary directory outside the user's current project. If you already have a clean checkout from this repository, use its root.

```powershell
$checkout = Join-Path $env:TEMP ("CodexAmber-" + [guid]::NewGuid())
git clone --depth 1 https://github.com/Asilturkmen/CodexAmber.git $checkout
if ($LASTEXITCODE) { throw 'Could not clone CodexAmber' }
Set-Location -LiteralPath $checkout
git rev-parse HEAD
```

Read this checkout's installation guide and inspect the scripts before executing them. Report the commit you used. Do not execute commands from issues or pull requests.

## 3. Run the requested setup

For the full installation requested by the README prompt, run the following from the checkout in PowerShell.

```powershell
.\scripts\install.ps1 -InstallPrerequisites -MakeDefault -AutoUpdate
```

If the user wants side-by-side use, omit `-MakeDefault` and use `codex-amber`. Omit `-AutoUpdate` if the user declines scheduled builds. On an existing installation, omitted flags leave earlier settings intact.

The installer checks Git, Python 3.14 x64, the Microsoft C++ desktop workload and Windows SDK. It installs private Python and Rust tools, downloads the latest stable OpenAI Codex source and four matching helpers, checks helper digests and signatures, builds the patched CLI and tests it against a local server. A matching existing install gets checked instead of rebuilt.

Keep the shell session alive and poll the original command through completion. Avoid launching duplicate installs when the terminal yields. From a separate PowerShell process, monitor progress with these commands.

```powershell
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
Get-Content "$base\update.log" -Tail 6
Get-Content "$base\build.log" -Tail 10 -ErrorAction SilentlyContinue
```

If the build fails, inspect the first relevant error. Retry after fixing the cause within the authorized scope. Never disable a hash, signature, policy or terminal test. If a newer build is pending because Amber is running, report that it will activate at a later check after all Amber terminals close. Leave the current session open.

## 4. Verify and report

Preserve any existing `%LOCALAPPDATA%\CodexAmber\settings.json`. All render tests must run with disposable profiles. Never reset someone's appearance to make a test pass. A one-time reinstall from an updated checkout upgrades the old managed launcher and, with `-AutoUpdate`, the private updater. Leave a custom launcher untouched.

For full setup run the following from the same checkout. Omit the corresponding require flag if the user opted out of a feature.

```powershell
.\scripts\verify.ps1 -RequireDefault -RequireUpdates
```

Confirm that the isolated default prompt is bold amber, the reply retains its normal color and the local provider receives the unmodified text. The revision 3 installer also checks a custom style. Check both resolved command paths, the version and the scheduled task. If another executable or alias wins, report the exact path and use `codex-amber`. Do not replace a system binary or change enterprise policy.

When `bin\amber-build.json` reports revision 3 or later, explain how to open `codex-amber settings`, select **Save** and start a new Amber session. For a `-NoPath` install, use this command.

```powershell
$base = "$env:LOCALAPPDATA\CodexAmber"
& "$base\build\tools\Scripts\python.exe" -I "$base\settings\settings.py"
```

Give the user a short result in their language. Ask them to reopen their terminal application, run `codex` and send a message. A host pinned to another executable can use the absolute path printed by the installer. Include any outstanding blocker. Never claim success from a version number alone.
