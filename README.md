# CodexAmber

A Windows x64 patch for [OpenAI Codex CLI](https://github.com/openai/codex). Your typed messages appear with a bold **❯** marker, amber text (`#ffb347`) and a dark background (`#302518`). Replies keep their usual colors. The patch changes how terminal history is drawn. An offline test checks that a local provider receives the exact prompt.

## Scope

This repository contains source tools for maintaining an **existing** CodexAmber installation. The first tested upstream version is `0.177.4`. No executable, user profile or account data is included. CodexAmber is an independent project unaffiliated with OpenAI. The locally built CLI is unsigned.

## Automatic updates

The task checks the [latest stable release](https://github.com/openai/codex/releases/latest) at Windows sign-in and daily at 10:00 local time. It runs as the signed-in user with limited privileges. Windows may defer the task on battery power. If the upstream version is unchanged or older, the check ends without compiling.

For a newer stable release the updater performs these steps.

1. Resolve the release tag to a commit in `openai/codex`. Fetch four Windows helpers, check each published SHA-256 digest and require a valid OpenAI publisher signature.
2. Download the source for that commit. Check its version, target the typed-message renderer and refuse an unexpected layout. Prepare the pinned V8 metadata and fill in workspace version placeholders in the lockfile.
3. Build the CLI with the upstream Rust toolchain and `cargo build --locked`. A fresh build can take tens of minutes and requires at least 30 GiB free. This executes upstream build scripts and dependencies as your user. Only enable it if you trust those sources.
4. Run the candidate with a temporary profile and a local test server. Verify the version, wrapped prompt, original text and normal assistant reply.
5. Keep the candidate pending while Amber is running. A subsequent check with all Amber terminals closed activates it, retaining the last installation in `previous`. If activation is interrupted, the next run restores a missing `bin` from the backup.

An upstream change can still prevent an update. Check `update.log` after new releases and use the official CLI if a security fix is needed before Amber is compatible. The task uses a private copy of the updater. It never pulls changes from this repository.

## Enable or refresh the task

Use PowerShell from the repository root. Required tools are Git for Windows, Visual Studio with desktop C++ tools, the Windows SDK, and the following existing layout under `%LOCALAPPDATA%\CodexAmber`.

| Path | Contents |
| --- | --- |
| `bin\` | Amber `codex.exe` and matching official `codex-code-mode-host`, `codex-exec-server`, `codex-command-runner` and `codex-windows-sandbox-setup` executables |
| `build\cargo\bin\` | Isolated rustup, cargo and rustc proxies |
| `build\rustup\` | Private Rust toolchains |
| `build\tools\Scripts\` | Python 3.14 virtual environment with pywinpty 3.1.2, cmake 3.31.10, ninja 1.13.2 and protoc-wheel-0 30.2 |

```powershell
$base = "$env:LOCALAPPDATA\CodexAmber"
$python = "$base\build\tools\Scripts\python.exe"
& $python -I scripts/update.py --check
& $python -m unittest discover -s tests -v
& $python -I tests/probe.py "$base\bin\codex.exe" --wrap
.\scripts\enable-updates.ps1
```

Run the enable script again after reviewing changes to the updater. The task copies only the scripts it needs under `updater\`. The official OpenAI installation stays separate.

## Check, troubleshoot or pause

```powershell
Get-ScheduledTaskInfo -TaskName CodexAmber-Update
Get-Content "$base\update.log" -Tail 20
Get-Content "$base\build.log" -Tail 20
Disable-ScheduledTask -TaskName CodexAmber-Update
Enable-ScheduledTask -TaskName CodexAmber-Update
```

To check immediately, use `Start-ScheduledTask -TaskName CodexAmber-Update`. If the log reports a pending build, close Amber and run the check from a separate PowerShell window. To remove the schedule, run `Unregister-ScheduledTask -TaskName CodexAmber-Update`.

When the installed version matches the latest release, `& $python -I scripts/update.py --verify` checks the installed helpers, terminal render, source patch and Rust workspace metadata. This diagnostic skips compilation and installation. To run the full update path manually use `--update`.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
