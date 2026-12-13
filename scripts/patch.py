"""Patch only the typed user message renderer, failing closed on layout changes."""
from pathlib import Path
import hashlib
import sys

path = Path(sys.argv[1]) / "tui/src/history_cell/messages.rs"
original = path.read_bytes()
text = original.decode("utf8")
if text.count("impl HistoryCell for UserHistoryCell") != 1 or "// Codex Amber:" in text:
    raise SystemExit("Missing, ambiguous or previously patched user renderer")
anchor = '                    "\u203a ".bold().dim()'
needle = "        crate::terminal_hyperlinks::bidi::prepare_message(&mut lines);"
start = text.index("impl HistoryCell for UserHistoryCell")
end = text.index("    fn raw_lines(",start)
body = text[start:end]
if (body.count(anchor) != 1 or body.count(needle) != 1
        or body.count("lines.extend(wrapped_message);") != 1
        or body.index(needle) < body.index("lines.extend(wrapped_message);")):
    raise SystemExit("Unexpected prompt implementation.")
body = body.replace(anchor, '                    "\u276f ".bold()')
# The prefix remains one cell wide. Keep raw text, link offsets, speech,
# image placeholders and all non-user history classes intact.
body = body.replace(needle, """        // Codex Amber: paint the displayed prompt only, after wrapping.
        if matches!(self.presentation.kind, UserMessageKind::Typed) {
            let amber = Style::default()
                .fg(Color::Rgb(255, 179, 71))
                .bg(Color::Rgb(48, 37, 24))
                .bold()
                .remove_modifier(Modifier::DIM);
            for row in &mut lines {
                row.line.style = row.line.style.patch(amber);
                for span in &mut row.line.spans {
                    span.style = span.style.patch(amber);
                }
            }
        }
""" + needle)
new = text[:start] + body + text[end:]
assert new[new.index("    fn raw_lines(",start):] == text[end:]
path.write_bytes(new.encode("utf8"))
print("Patched", path, hashlib.sha256(path.read_bytes()).hexdigest())
