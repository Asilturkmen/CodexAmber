"""Exercise the actual Rust style module without building or launching a Codex session.

Run from a VS Developer shell with the pinned toolchain and its Cargo cache.
Pass a fresh upstream codex-rs directory as the sole argument.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / "scripts"))
import appearance as a

MANIFEST = """[package]
name = "amber-style-tests"
version = "0.1.0"
edition = "2024"

[dependencies]
ratatui = { package = "ratatui-core", version = "=0.1.2", default-features = false }
serde = { version = "1", features = ["derive"] }
serde_json = "=1.0.157"
unicode-segmentation = "=1.12.0"
unicode-width = "=0.2.1"
strum = "=0.27.2"
strum_macros = "=0.28.0"
"""
MAIN = r'''
#[path = "history_cell/amber_style.rs"]
mod amber_style;
#[cfg(not(test))]
#[allow(dead_code)]
mod slash_command;
use ratatui::style::{Color, Modifier};
use ratatui::text::Line;

fn hex(color: Option<Color>) -> Option<String> {
    match color {
        Some(Color::Rgb(r, g, b)) => Some(format!("#{r:02X}{g:02X}{b:02X}")),
        Some(Color::Reset) => None,
        _ => panic!("Expected RGB or terminal reset"),
    }
}

fn main() {
    #[cfg(not(test))]
    {
        use slash_command::{SlashCommand, built_in_slash_commands};
        assert_eq!("ambertheme".parse(), Ok(SlashCommand::AmberTheme));
        assert_eq!("theme".parse(), Ok(SlashCommand::Theme));
        assert!(built_in_slash_commands().contains(&("ambertheme", SlashCommand::AmberTheme)));
        assert!(!SlashCommand::AmberTheme.available_during_task());
    }
    let style = amber_style::current();
    if let Some(choice) = std::env::args().nth(1) {
        use amber_style::{Picker, PRESETS};
        if choice == "invalid" {
            assert!(Picker::open().is_err());
            return;
        }
        let picker = Picker::open().unwrap();
        if choice == "cancel" {
            drop(picker);
            assert!(std::sync::Arc::ptr_eq(&style, &amber_style::current()));
        } else if choice == "stale" {
            Picker::open().unwrap().select(PRESETS[2]).unwrap();
            assert!(picker.select(PRESETS[3]).is_err());
        } else if choice == "locked" {
            assert!(picker.select(PRESETS[1]).is_err());
            assert!(std::sync::Arc::ptr_eq(&style, &amber_style::current()));
        } else {
            let preset = PRESETS.into_iter().find(|p| p.0 == choice).unwrap();
            picker.select(preset).unwrap();
        }
    }
    let style = amber_style::current();
    let (prefix, cols) = style.prefix(42);
    let mut line = Line::from("Özet");
    style.apply(&mut line);
    let paint = line.spans[0].style;
    assert_eq!(paint, line.style);
    assert_eq!(prefix, style.prefix(42).0);
    assert!(std::sync::Arc::ptr_eq(&style, &amber_style::current()));
    println!("{}", serde_json::json!({
        "foreground": hex(paint.fg), "background": hex(paint.bg),
        "bold": paint.add_modifier.contains(Modifier::BOLD),
        "italic": paint.add_modifier.contains(Modifier::ITALIC),
        "marker": prefix.trim_end(), "columns": cols
    }));
}
'''


def check(base, upstream):
    dest = base / "tui/src/history_cell"
    dest.mkdir(parents=True)
    original = upstream / "tui/src/history_cell/messages.rs"
    for file in ("history_cell/messages.rs", "history_cell/mod.rs", "slash_command.rs",
                 "chatwidget/input_flow.rs", "chatwidget/settings_popups.rs",
                 "chatwidget/slash_dispatch.rs", "bottom_pane/chat_composer.rs"):
        target = dest.parent / file
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(upstream / "tui/src" / file, target)
    cmd = [sys.executable, "-I", repo / "scripts/patch.py", base]
    subprocess.run(cmd, check=True)
    edited = (dest / "messages.rs").read_text("utf8")
    assert "appearance.apply(&mut row.line)" in edited
    assert "SlashCommand::AmberTheme => self.open_amber_theme_picker()" in (
        dest.parent / "chatwidget/slash_dispatch.rs").read_text("utf8")
    assert edited.split("    fn raw_lines(", 1)[1] == original.read_text("utf8").split("    fn raw_lines(", 1)[1]
    assert subprocess.run(cmd, capture_output=True).returncode != 0
    crate = dest.parents[1]
    (crate / "Cargo.toml").write_text(MANIFEST, "utf8")
    (crate / "src/main.rs").write_text(MAIN, "utf8")
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=crate, check=True)
    subprocess.run(["cargo", "test", "--offline", "--locked"], cwd=crate, check=True)
    subprocess.run(["cargo", "build", "--offline", "--locked"], cwd=crate, check=True)
    target = Path(os.environ.get("CARGO_TARGET_DIR", crate / "target"))
    command = target / "debug" / ("amber-style-tests.exe" if os.name == "nt" else "amber-style-tests")
    stamp = command.stat().st_mtime_ns
    local = base / "test profile"
    path = local / "CodexAmber/settings.json"
    path.parent.mkdir(parents=True)

    env = {**os.environ, "LOCALAPPDATA": str(local)}

    def verify(style, *args):
        data = json.loads(subprocess.check_output([command, *args], env=env))
        assert data.pop("columns") == a.marker_width(style.marker) + 1
        assert a.Style(**data) == style, (data, style)
        assert command.stat().st_mtime_ns == stamp

    verify(a.Style())
    verify(a.Style(), "cancel")
    assert not path.exists()
    for name, style in a.PALETTES.items():
        verify(style, name)
        assert a.load(path).style == style
        verify(style)
    verify(a.PALETTES["Matrix"], "stale")
    lock = path.with_suffix(".lock")
    lock.touch()
    verify(a.PALETTES["Matrix"], "locked")
    assert lock.exists()
    lock.unlink()
    assert a.load(path).style == a.PALETTES["Matrix"]
    for style in list(a.PALETTES.values()) + [a.Style("#1C90EE", None, False, True, "⚡")]:
        a.save(path, a.load(path), style)
        verify(style)
    for case in json.loads((dest / "amber-examples.json").read_text("utf8")):
        path.write_text(case["raw"], "utf8")
        verify(a.load(path).style)
        if case["width"] is None:
            subprocess.run([command, "invalid"], check=True, env=env)
            assert path.read_text("utf8") == case["raw"]
    print("PASS: /ambertheme parsing, live selection, persistence, cancellation, conflicts and fallback.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), Path(sys.argv[1]).resolve())
