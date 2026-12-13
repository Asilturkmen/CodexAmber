# CodexAmber · Prompt highlighting for Codex CLI on Windows

CodexAmber highlights **your sent prompts in OpenAI Codex CLI** with bold amber text, a dark background and a ❯ marker. When you scroll past a long reply or build log, you can spot your last question. Assistant replies keep their usual colors.

<p>
  <a href="https://asilturkmen.com/"><img src="docs/asilturkmen.svg" height="40" alt="Asil Türkmen’s projects at asilturkmen.com"></a>
  &nbsp;
  <a href="https://buymeacoffee.com/turkmenasil"><img src="docs/buy-me-a-coffee.png" height="40" alt="Buy Asil a coffee"></a>
</p>

[**Türkçe kurulum**](docs/README.tr.md) · [Before and after](#codex-cli-before-and-after) · [How it works](#how-it-works)

## Install CodexAmber with one prompt

**Windows x64 only.** Copy the entire box into **your local Codex chat** on the PC you want to set up. Press Enter once.

```text
Install CodexAmber on this Windows x64 PC from https://github.com/Asilturkmen/CodexAmber.
Read INSTALL.md, review the scripts and run the full setup for me.
Install missing prerequisites, keep the official CLI, make Amber my default codex,
enable automatic updates and verify the terminal colors, commands and task.
Wait for the build to finish and tell me what to reopen.
```

![Paste the prompt into Codex, approve setup, then reopen the terminal and run codex](docs/setup.svg)

The [agent instructions](INSTALL.md) cover the whole installation. Review any permission or license requests. Allow **30 GiB of free space** for the build, plus room for missing development tools. The first build can take tens of minutes or longer. You can keep using the official CLI while it runs.

**What you are approving** — A local, unsigned build of [OpenAI Codex](https://github.com/openai/codex), missing Windows build tools, user PATH changes and a scheduled update task. Amber keeps the official executable in place. It runs with the same access to your projects and Codex profile as the CLI you normally use.

## Codex CLI before and after

![The same sent message and reply in Codex and Amber. Only the sent message gains bold amber lettering and a darker background.](docs/comparison.svg)

*Illustration based on the styles recorded by the [offline terminal test](tests/probe.py) with both CLIs on Windows. Your font and terminal palette may differ.*

1. Fully reopen the terminal app after setup. For an IDE, restart the host app too.
2. Run `codex` or `codex-amber`. Send a short message. Look at the sent message in the conversation history.
3. Expect a gold **❯**, bold text and a dark brown background. The typing area and the reply keep their normal style.

This affects the terminal CLI. The browser, native chat views and IDE chat panels have their own renderers. If a terminal host such as Orca has a fixed Codex command, use the full path printed by setup. To print it again in PowerShell, run `Join-Path $env:LOCALAPPDATA 'CodexAmber\bin\codex.exe'`.

## Choose your installation

The prompt above uses **full setup**. To keep the original `codex` command as your default, use the manual option below. Both options build from source.

| | Full setup | Side by side |
| --- | --- | --- |
| Start Amber | `codex` or `codex-amber` | `codex-amber` |
| Original executable | Preserved | Preserved |
| Automatic updates | On | Off on a fresh install |
| Missing tools | WinGet when available | WinGet when available |

<details>
<summary><strong>Manual installation in PowerShell</strong></summary>

Use native 64-bit Windows PowerShell with a working internet connection. If you need Git first, run `winget install --id Git.Git --exact --source winget` and reopen PowerShell.

```powershell
git clone https://github.com/Asilturkmen/CodexAmber.git
cd CodexAmber
```

For **side by side**, run these commands from the checkout.

```powershell
.\scripts\install.ps1 -InstallPrerequisites
.\scripts\verify.ps1
```

For **full setup**, run these instead.

```powershell
.\scripts\install.ps1 -InstallPrerequisites -MakeDefault -AutoUpdate
.\scripts\verify.ps1 -RequireDefault -RequireUpdates
```

You should see `CodexAmber checks passed.` The test uses a temporary profile and a loopback server. It does not need an API key. Start a new terminal and sign in through Codex normally if required.

On an existing installation, omitting a flag preserves its previous setting. Use `-NoPath` for a direct-path install. Omit `-InstallPrerequisites` to check for missing system tools without installing them.

</details>

## How it works

- **Build.** The installer checks Git, Python 3.14 x64, the Visual Studio C++ desktop tools and Windows SDK. It uses a private Python environment and Rust toolchain under `%LOCALAPPDATA%\CodexAmber\build`. [WinGet](https://learn.microsoft.com/windows/package-manager/winget/install) can install missing prerequisites. Some installers require administrator approval.
- **Patch.** The updater resolves the [latest stable Codex tag](https://github.com/openai/codex/releases/latest) to a commit and changes the [typed-message renderer](scripts/patch.py). It checks four official helpers against GitHub SHA-256 digests and OpenAI signatures. The main CLI is compiled locally. Building runs upstream code and dependencies under your account.
- **Paste.** Some Windows terminals deliver a paste as individual keystrokes. Once Codex detects a burst in the chat composer, [Amber groups queued text](scripts/paste.py) to avoid drawing each character separately. It leaves the clipboard alone.
- **Test.** A local provider checks the prompt marker, wrapped lines and reply color. A second test pastes multiline text with Unicode characters, checks that it stays in the composer until Enter and compares the submitted text with the original. A failed check blocks activation.
- **Update.** With full setup, the limited Windows task `CodexAmber-Update` checks at sign-in and daily at **10:00 local time**. If Amber is open, a tested build waits for a later check. The prior build stays in `previous`. A change in upstream source can prevent an update. Check the logs if you depend on a recent fix.

The task runs a private copy of the updater. It does not pull this repository. To refresh the updater itself, review a new checkout and rerun full setup.

## Frequently asked questions

### Can I change my message color with the Codex CLI theme picker?

The [`/theme` command](https://developers.openai.com/codex/cli/slash-commands/) controls syntax highlighting. CodexAmber changes how the terminal draws **sent user messages**. This release uses a fixed amber color (`#FFB347`) on dark brown (`#302518`).

### Does highlighting change the prompt sent to the model?

The marker and colors are added when drawing conversation history. The [offline test](tests/probe.py) checks that a local server receives the original text, including when a prompt wraps across lines.

### Can I try Amber without changing my default Codex command?

Yes. Choose [side-by-side installation](#choose-your-installation) and launch `codex-amber` from PowerShell or Command Prompt. Your existing `codex` command stays in place.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| No color after setup | Reopen the whole terminal app, try `codex-amber` and send a message. Check `Get-Command codex -All` for an alias or another executable. Use a true-color terminal. |
| No WinGet or missing C++ tools | Install [App Installer](https://learn.microsoft.com/windows/package-manager/winget/), [Git](https://git-scm.com/download/win), [Python 3.14 x64](https://www.python.org/downloads/windows/) and [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) with **Desktop development with C++** and the Windows SDK as needed. Rerun setup. |
| Script execution blocked | Follow your organization's PowerShell policy. Review the scripts and ask an administrator if required. |
| Setup seems quiet | Compilation can take a while. Check the logs below before starting another installation. |
| Update pending | Close all Amber terminals. From a separate PowerShell window run `Start-ScheduledTask -TaskName CodexAmber-Update`. |

```powershell
$base = "$env:LOCALAPPDATA\CodexAmber"
Get-Content "$base\update.log" -Tail 8
Get-Content "$base\build.log" -Tail 12
Get-ScheduledTaskInfo -TaskName CodexAmber-Update
```

## Switch back

From a checkout of this repository, run the following in PowerShell to remove Amber's user PATH entries and disable its task if present.

```powershell
.\scripts\restore.ps1
```

Reopen your terminal and check `Get-Command codex`. If you set an explicit executable in an IDE, restore that setting too. The restore script keeps the local files, the official CLI and your Codex profile. It leaves shared development tools installed.

## Contributing

If you find a rendering problem, [open a GitHub issue](https://github.com/Asilturkmen/CodexAmber/issues/new) with your terminal name, Windows version and `codex-amber --version` output. Use a short example with no private code or credentials.

Run `python -m unittest discover -s tests -v` with Python 3.14 on Windows. For a real terminal check, run `.\scripts\verify.ps1` after a side-by-side install. See [the maintenance guide](docs/maintenance.md) for release checks and testing.

---

Built by [Asil Türkmen](https://asilturkmen.com/) · [More projects](https://asilturkmen.com/projects)

Independent project, unaffiliated with OpenAI. Distributed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE).
