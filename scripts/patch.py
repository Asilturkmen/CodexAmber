"""Apply the Codex Amber UI patch to a clean 0.177.4 source tree."""
from pathlib import Path
import hashlib
import sys

path = Path(sys.argv[1]) / "tui/src/history_cell/messages.rs"
original = path.read_bytes()
if hashlib.sha256(original).hexdigest() != "3f1beb03144d5f3cb6bd9f1ba6fb3a167a35ee8976d97140881ded5fd004fb4b":
    raise SystemExit("Source already modified or unknown version. Use the original rust-v0.177.4 tarball.")
text = original.decode("utf8")
anchor = '                    "\u203a ".bold().dim()'
needle = "        crate::terminal_hyperlinks::bidi::prepare_message(&mut lines);"
start = text.index("impl HistoryCell for UserHistoryCell")
end = text.index("    fn raw_lines(",start)
body = text[start:end]
if body.count(anchor) != 1 or body.count(needle)!=1:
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
