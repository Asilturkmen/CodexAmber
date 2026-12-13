# Maintenance and verification

The [one-prompt installation guide](../INSTALL.md) is the entry point for users and local coding agents. These checks are for an existing Windows x64 setup. Run commands from the repository root.

## Preview the editor

Use Python 3.14 x64 on Windows and run these commands from the checkout.

```powershell
py -3.14 -m venv build\dev
& .\build\dev\Scripts\python.exe -I -m pip install --only-binary=:all: --require-hashes -r scripts\requirements.txt
& .\build\dev\Scripts\python.exe -m unittest discover -s tests -v
.\preview.cmd
```

The preview saves to `build\preview-settings.json` inside the checkout. It works offline after setup. It uses sample text and leaves the installed CLI, your account and your real settings alone. The installed editor uses `%LOCALAPPDATA%\CodexAmber\settings.json`. To recover from a damaged or unsupported settings file, back it up, move it aside and reopen the editor. Press **R** to reload after a conflicting save.

## Check a build

```powershell
$base = Join-Path $env:LOCALAPPDATA 'CodexAmber'
$python = Join-Path $base 'build\tools\Scripts\python.exe'
& $python -m unittest discover -s tests -v
& $python -I scripts/update.py --check
.\scripts\verify.ps1 -RequireDefault -RequireUpdates
```

Omit the require flags for a side-by-side installation. When the installed version matches the latest stable release, `& $python -I scripts/update.py --verify` also downloads the source, applies the patch, resolves the pinned Rust toolchain and checks workspace metadata. It skips compilation and activation.

The [terminal probe](../tests/probe.py) launches a temporary profile with an HTTP server bound to loopback. To compare two builds, pass `--baseline` when running the official executable.

```powershell
& $python -I tests/probe.py "$env:LOCALAPPDATA\Programs\OpenAI\Codex\bin\codex.exe" --baseline
& $python -I tests/probe.py "$base\bin\codex.exe" --wrap
& $python -I tests/probe.py "$base\bin\codex.exe" --paste --multi --unicode
& $python -I tests/probe.py "$base\bin\codex.exe" --paste --large
& $python -I tests/probe.py "$base\bin\codex.exe" --paste --edit
& $python -I tests/probe.py "$base\bin\codex.exe" --image
& $python -I tests/probe.py "$base\bin\codex.exe" --ambertheme --wrap
& $python -I tests/menu_probe.py $base
foreach ($style in 'Amber','Ocean','Matrix','Sakura','Dracula','custom','broken','future','wrongtype','oversize','escape') {
    & $python -I tests/probe.py "$base\bin\codex.exe" --wrap --style $style
    if ($LASTEXITCODE) { throw "Failed style check for $style" }
}
& $python -I tests/probe.py "$base\bin\codex.exe" --wrap --narrow --style custom
```

The image check uses a temporary copy of the repository’s coffee button to simulate Orca pasting a quoted PNG path. It checks for `[Image #1]`, removes the temporary file and verifies that the local provider receives the image on Enter. The system clipboard stays untouched.

The first path assumes the official standalone installation. Adjust it to match your install. The diagrams in the README use the measured prompt and reply styles from a local session on Codex CLI 0.177.4. A theme may use other default foreground or background colors. Keep machine-specific paths, profiles and logs out of commits.

## How a release is selected

1. Query the latest public OpenAI Codex release. Reject draft, prerelease and nonnumeric versions. Avoid downgrades.
2. Check the four official Windows helpers against the release asset digests and the expected Authenticode publisher. A matching local copy from the official standalone release can be reused.
3. Resolve the tag to a source commit. Check its workspace version, fill in missing local package versions in the lockfile and patch the typed message renderer. Read the V8 metadata and the OpenAI crossterm fork at their locked revisions. The [paste patch](../scripts/paste.py) modifies a private copy of the Windows input reader and batches queued text in the Codex composer. The console still decodes each record in its original input mode.
4. Use a temporary directory close to the Windows profile root to keep Cargo checkout paths short. Build with `--locked` and a private toolchain. Dependencies and build scripts execute as the user. Neither a source commit ID nor local compilation gives the resulting CLI an OpenAI signature.
5. Run the terminal probe. If Amber is busy, keep the tested candidate in `pending-<version>-r<revision>`. Check it again before activation. On a successful upgrade move the old directory to `previous`. A failed rename restores the previous install. An interrupted swap with no live directory is recovered on the next check.

The executable, helpers and `bin\amber-build.json` metadata move together. Increase `PATCH_REVISION` in `scripts/update.py` when a code change needs a rebuild on the same upstream version. Unmarked installations count as revision 0. The old `amber-revision` file identifies revision 2. Preserve the sibling `settings.json` file on all upgrades. The menu and launcher live in `settings` and `commands`.

To check the Rust appearance module independently, use a Visual Studio Developer shell with the matching Rust toolchain and cached Cargo dependencies. Run `& $python -I tests/style_probe.py C:\path\to\clean\codex-rs`. The test patches a temporary copy of the renderer, exercises the shared fixtures, then starts the same test executable with each palette. A full CLI build and terminal probe are still required for release.

## Task controls

```powershell
Get-ScheduledTaskInfo -TaskName CodexAmber-Update
Disable-ScheduledTask -TaskName CodexAmber-Update
Enable-ScheduledTask -TaskName CodexAmber-Update
Start-ScheduledTask -TaskName CodexAmber-Update
```

Use one command at a time. The task is limited to the interactive user. Windows may defer it on battery power. To remove the schedule entirely, use `Unregister-ScheduledTask -TaskName CodexAmber-Update`. The task uses a snapshot of the updater. Review any script changes before running `.\scripts\enable-updates.ps1` to refresh that snapshot.

## When a new version fails

Read `update.log` and `build.log` under the installation directory. Check the release tag and the first compiler or verification error. If the user message renderer changed, compare the upstream implementation with [patch.py](../scripts/patch.py) before adapting the anchors. Keep the integrity and rendering checks in place. Use the official CLI while Amber is behind on a required fix.
