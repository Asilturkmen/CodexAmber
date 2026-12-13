# CodexAmber

A small, unofficial UI patch for [OpenAI Codex CLI](https://github.com/openai/codex) on Windows. Your messages in terminal history get a bold amber prompt (❯), amber text (#ffb347) and a dark background. Assistant replies keep their usual colors.

## Current state

This repository contains the original patch and an offline terminal test for Codex CLI 0.177.4 on Windows x64. Automatic updates are still in development. No binaries or user profiles are included.

- **scripts/patch.py** checks the original source hash, then edits the user message renderer in a clean codex-rs directory. It refuses unknown source versions.
- **scripts/v8-crate.py** prepares the pinned V8 crate metadata for the original build. Use a dedicated, empty CARGO_HOME because this helper writes its own Cargo configuration there.
- **tests/probe.py** launches a supplied CLI against a temporary local provider. It checks wrapping, terminal colors and the exact prompt received over loopback.

## Test an existing build

Use a Python environment with pywinpty 3.1.2 installed. Run from the repository root in PowerShell.

```powershell
python tests/probe.py "$env:LOCALAPPDATA\CodexAmber\bin\codex.exe" --wrap
```

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). This independent project is unaffiliated with OpenAI.
