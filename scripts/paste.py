"""Batch queued Windows text only after the normal composer starts a paste burst."""
from pathlib import Path
import hashlib
import json
import os
import re
import sys
import tarfile
import tomllib
import urllib.request


def patch_reader(source):
    """Use the existing Win32 batch reader for normal input in record mode too."""
    single = "    fn read_available(&mut self) -> std::io::Result<()> {"
    delegate = single + """
        self.read_batch(false)
    }

    fn read_batch(&mut self, batch_native: bool) -> std::io::Result<()> {"""
    edits = [
        (single, delegate),
        ("if !vt {\n            self.push_record(self.console.read_single_input_event()?, false);",
         "if !vt && !batch_native {\n            self.push_record(self.console.read_single_input_event()?, false);"),
        ("self.push_record(InputRecord::from(*record), true);",
         "self.push_record(InputRecord::from(*record), vt);"),
        ("self.read_available()?;\n            } else {\n                self.input.flush_escape();",
         "self.read_batch(true)?;\n            } else {\n                self.input.flush_escape();"),
    ]
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError("Unexpected Windows input reader")
        source = source.replace(old, new)
    return source


def prepare_reader(root):
    # Patch a private copy of the exact locked fork, never the shared Cargo cache.
    packages = tomllib.loads((root / "Cargo.lock").read_text("utf8"))["package"]
    package, = (p for p in packages if p["name"] == "crossterm")
    repo = "https://github.com/openai-oss-forks/crossterm"
    match = re.fullmatch(r"git\+" + re.escape(repo) + r"\?rev=([a-f0-9]{40})#\1", package["source"])
    if not match:
        raise ValueError("Unexpected crossterm source")
    rev = match[1]
    vendor = Path(os.environ["AMBER_VENDOR"]).parent / "terminal-vendor"
    crate = vendor / "crossterm"
    crate.mkdir(parents=True)
    url = "https://codeload.github.com/openai-oss-forks/crossterm/tar.gz/" + rev
    files = {}
    with urllib.request.urlopen(url, timeout=180) as response, tarfile.open(fileobj=response, mode="r|gz") as tar:
        for item in tar:
            if not item.isfile():
                continue
            rel = item.name.split("/", 1)[1]
            if "\\" in rel or ":" in rel or ".." in rel.split("/") or rel.startswith("/"):
                raise ValueError(rel)
            data = tar.extractfile(item).read()
            if rel == "src/event/source/windows.rs":
                data = patch_reader(data.decode("utf8")).encode("utf8")
            target = crate / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            files[rel] = hashlib.sha256(data).hexdigest()
    if ("src/event/source/windows.rs" not in files or
            tomllib.loads((crate / "Cargo.toml").read_text("utf8"))["package"]["version"] != package["version"]):
        raise ValueError("Unexpected crossterm package")
    (crate / ".cargo-checksum.json").write_text(json.dumps(dict(files=files, package=None)), encoding="utf8")
    with (Path(os.environ["CARGO_HOME"]) / "config.toml").open("a", encoding="utf8") as config:
        config.write(f'''
[source.amber-crossterm]
git = "{repo}"
rev = "{rev}"
replace-with = "amber-terminal"
[source.amber-terminal]
directory = {json.dumps(vendor.as_posix(), ensure_ascii=False)}
''')


def patch(root):
    sources = {}

    def insert(filename, anchor, addition):
        path = root / "tui/src" / filename
        source = path.read_text(encoding="utf8")
        if source.count(anchor) != 1 or "amber_queued_text" in source:
            raise ValueError(f"Unexpected paste implementation in {filename}")
        sources[path] = source.replace(anchor, addition + anchor)

    insert("tui/event_stream.rs", "    /// Poll the shared crossterm stream", """
    // Only consume already queued input. The broker retains the first boundary
    // for normal dispatch, even if a different screen starts reading next.
    #[cfg(windows)]
    pub(crate) fn amber_queued_text(&mut self, cx: &mut Context<'_>) -> String {
        use crossterm::event::{KeyCode, KeyEventKind, KeyModifiers};
        let mut text = String::new();
        let mut state = self.broker.state.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        if state.drain_failed || !state.pending_focus.is_empty() {
            return text;
        }
        let Some((events, lookahead)) = state.active() else { return text };
        let mut release = None;
        // Bound each batch so a large paste cannot starve the backend.
        for _ in 0..2048 {
            let next = match std::mem::replace(lookahead, Poll::Pending) {
                Poll::Ready(next) => Poll::Ready(next),
                Poll::Pending => Pin::new(&mut *events).poll_queued(cx),
            };
            if let Poll::Ready(Some(Ok(Event::Key(key)))) = &next {
                if Some(*key) == release.take() {
                    continue;
                }
                if let KeyCode::Char(ch) = key.code
                    && !ch.is_control()
                    && key.kind == KeyEventKind::Press
                    && (key.modifiers - KeyModifiers::SHIFT).is_empty()
                {
                    text.push(ch);
                    release = Some(crossterm::event::KeyEvent {
                        kind: KeyEventKind::Release, ..*key
                    });
                    continue;
                }
            }
            *lookahead = next;
            break;
        }
        text
    }

""")
    stream = root / "tui/src/tui/event_stream.rs"
    for anchor, method in [
        ("pub trait EventSource: Send + 'static {", """
    #[cfg(windows)]
    fn poll_queued(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<EventResult>> {
        self.poll_next(cx)
    }
"""),
        ("impl EventSource for CrosstermEventSource {", """
    // The ordinary poll already checked console mode. Avoid a Win32 mode
    // round trip per queued record. Reassert it when the reader goes idle.
    #[cfg(windows)]
    fn poll_queued(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<EventResult>> {
        let result = Pin::new(&mut self.get_mut().events).poll_next(cx);
        if result.is_pending() {
            let _ = super::windows_console::ensure_input_mode();
        }
        result
    }
""")]:
        if sources[stream].count(anchor) != 1:
            raise ValueError("Unexpected event source")
        sources[stream] = sources[stream].replace(anchor, anchor + method)
    insert("bottom_pane/chat_composer.rs", "    /// Returns whether the composer is currently in any paste-burst", """
    #[cfg(windows)]
    pub(super) fn amber_queued_text(&mut self, read: impl FnOnce() -> String) {
        if self.draft.disable_paste_burst || !self.input_enabled() || self.is_vim_enabled()
            || self.history_search_active() || !self.is_in_paste_burst()
        {
            return;
        }
        let text = read();
        if text.is_empty() {
            return;
        }
        self.draft.skill_completion_space = None;
        self.draft.preview_started = None;
        let now = tokio::time::Instant::now().into_std();
        for ch in text.chars() {
            // Promote a held first character once, keeping the standard flush
            // timer, large-paste placeholder and Enter suppression semantics.
            self.draft.paste_burst.append_control_char_if_active(ch, now);
        }
        self.begin_promoted_paste_edit();
    }

""")
    insert("bottom_pane/mod.rs", "    pub(crate) fn is_in_paste_burst(&self) -> bool {", """
    #[cfg(windows)]
    pub(crate) fn amber_queued_text(&mut self, read: impl FnOnce() -> String) {
        if self.no_modal_or_popup_active() && !self.other_editor_in_paste_burst() {
            self.composer.amber_queued_text(read);
        }
    }

""")
    insert("chatwidget/interaction.rs", "    pub(crate) fn is_in_paste_burst(&self) -> bool {", """
    #[cfg(windows)]
    pub(crate) fn amber_queued_text(&mut self, read: impl FnOnce() -> String) {
        if self.external_editor_state == ExternalEditorState::Closed {
            self.bottom_pane.amber_queued_text(read);
        }
    }

""")
    dispatch = "                            match app.handle_tui_event(tui, backends.session_at_mut(displayed_session), event).await {"
    insert("app/startup.rs", dispatch, """
                            #[cfg(windows)]
                            let amber_char = matches!(&event, TuiEvent::Key(key)
                                if matches!(key.code, KeyCode::Char(ch) if !ch.is_control())
                                    && (key.modifiers - KeyModifiers::SHIFT).is_empty());
""")
    startup = root / "tui/src/app/startup.rs"
    original = dispatch + "\n                                Ok(control) => control,"
    if sources[startup].count(original) != 1:
        raise ValueError("Unexpected dispatch result")
    sources[startup] = sources[startup].replace(original, dispatch + """
                                Ok(control) => {
                                    #[cfg(windows)]
                                    if amber_char && matches!(control, AppRunControl::Continue)
                                        && !app.reconnect.offline && app.overlay.is_none()
                                        && !app.key_chord_matcher.is_pending()
                                        && !app.transcript_view.has_active_interaction()
                                        && !app.agents_overview_has_focus()
                                        && !app.focused_sidebar_chooser(tui)
                                        && !app.startup_pending_protected_request
                                        && !app.chat_widget.has_pending_protected_request()
                                        && app.chat_widget.is_in_paste_burst()
                                    {
                                        // Poll with the actual task waker, including on Pending.
                                        std::future::poll_fn(|cx| {
                                            app.chat_widget.amber_queued_text(|| tui_events.amber_queued_text(cx));
                                            std::task::Poll::Ready(())
                                        }).await;
                                    }
                                    control
                                },""")
    for path, source in sources.items():
        path.write_bytes(source.encode("utf8"))


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
    if "--reader" in sys.argv:
        prepare_reader(Path(sys.argv[1]))
