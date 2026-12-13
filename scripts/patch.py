"""Patch the typed history renderer and register the local /ambertheme picker."""
from pathlib import Path
import hashlib
import sys

scripts = Path(__file__).resolve().parent
root = Path(sys.argv[1]) / "tui/src"
path = root / "history_cell/messages.rs"
text = path.read_text("utf8")
anchor = "impl HistoryCell for UserHistoryCell"
if text.count(anchor) != 1 or "amber_style" in text:
    raise SystemExit("Missing, ambiguous or previously patched user renderer")
start = text.index(anchor)
end = text.index("    fn raw_lines(", start)
body = text[start:end]


def once(source, old, new):
    if source.count(old) != 1:
        raise SystemExit(f"Unexpected prompt implementation near {old!r}")
    return source.replace(old, new)


body = once(body, "        let wrap_width = width", """        let amber = matches!(self.presentation.kind, UserMessageKind::Typed)
            .then(amber_style::current);
        let (prefix, columns) = amber.as_ref().map(|s| s.prefix(width))
            .unwrap_or_else(|| (String::new(), LIVE_PREFIX_COLS));
        let indent = " ".repeat(usize::from(columns));
        let wrap_width = width""")
body = once(body, "LIVE_PREFIX_COLS + 1,", "columns + 1,")
body = once(body, "        let style = history_prompt_style();", """        let mut style = history_prompt_style();
        if let Some(appearance) = &amber {
            style = style.patch(appearance.paint);
        }""")
body = once(body, '                } else {\n                    "\u203a ".bold().dim()',
            '''                } else if amber.is_some() {
                    Span::styled(prefix, style)
                } else {
                    "› ".bold().dim()''')
body = once(body, 'prefix_hyperlink_lines(body, marker, "  ".into())',
            'prefix_hyperlink_lines(body, marker, indent.clone().into())')
body = once(body, '                "  ".into(),\n                "  ".into(),',
            '                indent.clone().into(),\n                indent.into(),')
needle = "        crate::terminal_hyperlinks::bidi::prepare_message(&mut lines);"
if body.index(needle) < body.index("lines.extend(wrapped_message);"):
    raise SystemExit("Unexpected line ordering")
body = once(body, needle, """        // Apply after Markdown has resolved its own styles. Preserve link metadata.
        if let Some(appearance) = amber {
            for row in &mut lines {
                appearance.apply(&mut row.line);
            }
        }
""" + needle)
imports = "use super::markdown_render_cache::MarkdownRenderCache;"
head = once(text[:start], imports, 'use super::amber_style;\n' + imports)
sources = {path: head + body + text[end:]}


def edit(name, old, new):
    target = root / name
    if target not in sources:
        sources[target] = target.read_text("utf8")
    sources[target] = once(sources[target], old, new)


# Keep the built-in syntax picker and mirror its handling of busy sessions,
# command queues, and the scroll position when opening a settings popup.
edit("history_cell/mod.rs", "mod messages;", "pub(crate) mod amber_style;\nmod messages;")
edit("slash_command.rs", "    Theme,\n", '    Theme,\n    #[strum(serialize = "ambertheme")]\n    AmberTheme,\n')
edit("slash_command.rs", '            SlashCommand::Theme =>',
     '            SlashCommand::AmberTheme => "choose a CodexAmber message theme",\n'
     '            SlashCommand::Theme =>')
edit("slash_command.rs", "| SlashCommand::Theme |", "| SlashCommand::Theme | SlashCommand::AmberTheme |")
for name in ("bottom_pane/chat_composer.rs", "chatwidget/input_flow.rs", "chatwidget/slash_dispatch.rs"):
    edit(name, "| SlashCommand::Theme", "| SlashCommand::AmberTheme\n                | SlashCommand::Theme")
edit("chatwidget/slash_dispatch.rs", "            SlashCommand::Theme => {",
     "            SlashCommand::AmberTheme => self.open_amber_theme_picker(),\n"
     "            SlashCommand::Theme => {")
edit("chatwidget/settings_popups.rs", "use super::*;", 'use super::*;\n\ninclude!("amber_picker.rs");')

extras = {
    root / "history_cell/amber_style.rs": scripts / "amber_style.rs",
    root / "history_cell/amber-examples.json": scripts.parent / "tests/fixtures/appearance.json",
    root / "chatwidget/amber_picker.rs": scripts / "amber_picker.rs",
}
if any(target.exists() for target in extras):
    raise SystemExit("Amber files already exist")
payloads = {target: file.read_bytes() for target, file in extras.items()}
for target, data in payloads.items():
    with target.open("xb") as output:
        output.write(data)
for target, source in sources.items():
    target.write_bytes(source.encode("utf8"))
print("Patched", path, hashlib.sha256(path.read_bytes()).hexdigest())
