# CodexAmber

**Windows x64** · [Türkçe](docs/README.tr.md)

CodexAmber highlights your messages in **bold amber** so you can spot them in long **Codex CLI** chats. Replies keep their usual colors. Pasting long text with Ctrl+V is faster, too.

![The same conversation in Codex CLI and CodexAmber. Amber highlights the sent prompt and leaves the reply unchanged.](docs/comparison.svg)

## Install with one prompt

Send this to **Codex on your Windows PC**. The first build needs at least **30 GiB** of free space and can take tens of minutes.

```text
Install https://github.com/Asilturkmen/CodexAmber on this PC.
Review the scripts and follow INSTALL.md for the full setup.
Install missing tools and keep the official CLI.
Make Amber the default for codex and enable automatic updates.
Wait for the build and verify the colors, commands and update task.
```

![Paste the prompt into Codex, review permissions, then reopen your terminal and run codex.](docs/setup.svg)

Once setup finishes, reopen your terminal and run `codex`.

[Setup](INSTALL.md) builds an unsigned CLI locally, changes your user PATH and schedules update checks. CodexAmber is an independent project.

<details>
<summary><strong>Theme preview · In development</strong></summary>

![The same prompt in warm Amber and light blue Ocean.](docs/themes.svg)

The public installer doesn’t include `/ambertheme` yet. [Try the preview](docs/maintenance.md#preview-the-editor) to explore five themes, custom colors and markers without changing your chats.

</details>

<details>
<summary><strong>Switch back to the official CLI</strong></summary>

Run `.\scripts\restore.ps1` in PowerShell from the repository folder, then reopen your terminal. Your Codex profile stays in place.

</details>

---

[Asil Türkmen](https://asilturkmen.com/) · [Report an issue](https://github.com/Asilturkmen/CodexAmber/issues/new) · [Maintenance](docs/maintenance.md) · [Apache 2.0](LICENSE) · [Notices](NOTICE)

<p>
  <a href="https://asilturkmen.com/"><img src="docs/asilturkmen.svg" height="40" alt="Asil Türkmen’s projects"></a>
  &nbsp;
  <a href="https://buymeacoffee.com/turkmenasil"><img src="docs/buy-me-a-coffee.png" height="40" alt="Buy Asil a coffee"></a>
</p>
