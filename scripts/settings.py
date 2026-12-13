"""Interactive, offline appearance editor for CodexAmber on Windows."""
from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import sys

# Python -I excludes the working directory, including the script directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import appearance as a
from wcwidth import iter_graphemes, wcswidth

ROWS = ("Theme", "Text", "Background", "Bold", "Italic", "Marker",
        "Save", "Reset to Amber", "Cancel")
RESET = "\033[0m"


def cycle(options, current, delta):
    options = list(options)
    if current not in options:
        return options[0 if delta > 0 else -1]
    return options[(options.index(current) + delta) % len(options)]


def sample_sgr(style):
    def rgb(prefix, value):
        return [prefix, 2, *bytes.fromhex(value[1:])]
    codes = [0, *rgb(38, style.foreground)]
    if style.background:
        codes.extend(rgb(48, style.background))
    if style.bold:
        codes.append(1)
    if style.italic:
        codes.append(3)
    return "\033[" + ";".join(map(str, codes)) + "m"


def clip(text, limit):
    result = ""
    for part in iter_graphemes(text):
        if (limit := limit - wcswidth(part)) < 0:
            break
        result += part
    return result


class Editor:
    def __init__(self, path, preview=False):
        self.path = path
        self.preview = preview
        self.row = 0
        self.entry = None
        self.confirm = False
        self.reloading = False
        self.done = ""
        self.reload()

    def reload(self):
        self.original = a.load(self.path)
        self.draft = self.original.style
        self.message = self.original.error

    def change(self, delta):
        s = self.draft
        presets = a.PALETTES.values()
        match self.row:
            case 0:
                self.draft = a.PALETTES[cycle(a.PALETTES, a.name(s), delta)]
            case 1:
                self.draft = replace(s, foreground=cycle((p.foreground for p in presets), s.foreground, delta))
            case 2:
                values = [p.background for p in presets] + [None]
                self.draft = replace(s, background=cycle(values, s.background, delta))
            case 3:
                self.draft = replace(s, bold=not s.bold)
            case 4:
                self.draft = replace(s, italic=not s.italic)
            case 5:
                self.draft = replace(s, marker=cycle(a.MARKERS, s.marker, delta))

    def candidate(self):
        if self.entry is None:
            return self.draft
        if self.row == 5:
            a.marker_width(self.entry)
            return replace(self.draft, marker=self.entry)
        if self.row == 2 and self.entry.lower() in ("none", "default"):
            return replace(self.draft, background=None)
        field = "foreground" if self.row == 1 else "background"
        return replace(self.draft, **{field: a.color(self.entry)})

    def key(self, key):
        self.message = ""
        if key == "CTRL_C":
            self.done = "Cancelled."
        elif self.confirm:
            if key in ("y", "Y"):
                if self.reloading:
                    self.reload()
                else:
                    self.done = "Cancelled."
            self.confirm = False
            self.reloading = False
        elif self.entry is not None:
            if key == "ESC":
                self.entry = None
            elif key == "BACK":
                self.entry = self.entry[:-1]
            elif key == "ENTER":
                try:
                    self.draft = self.candidate()
                    self.entry = None
                except ValueError as error:
                    self.message = str(error)
            elif len(key) == 1 and len(self.entry) < 64:
                if self.row == 5 or key in "#0123456789abcdefABCDEFnonultNONULT":
                    self.entry += key
        elif key == "ESC" or (key == "ENTER" and self.row == 8):
            if self.draft == self.original.style:
                self.done = "Cancelled."
            else:
                self.confirm = True
        elif key in ("UP", "DOWN"):
            self.row = (self.row + (1 if key == "DOWN" else -1)) % len(ROWS)
        elif key in ("LEFT", "RIGHT"):
            self.change(1 if key == "RIGHT" else -1)
        elif key == "ENTER":
            if self.row in (1, 2, 5):
                self.entry = ""
            elif self.row == 6:
                try:
                    a.save(self.path, self.original, self.draft)
                except OSError:
                    self.message = "Cannot write settings.json."
                except ValueError as error:
                    self.message = str(error)
                else:
                    self.done = ("Saved to the preview only." if self.preview else
                                 "Saved. Open a new Codex session to apply.")
            elif self.row == 7:
                self.draft = a.Style()
            else:
                self.change(1)
        elif key in ("r", "R"):
            if self.draft != self.original.style:
                self.confirm = self.reloading = True
            else:
                self.reload()

    def lines(self, width=80, height=24, ansi=True):
        width = max(1, width - 1)
        small = width < 48
        style = self.draft
        hint = "↑↓ Select   ←→ Adjust   Enter Edit   Esc Cancel"
        if small:
            hint = "↑↓ ←→  Enter  Esc  R reload"
        if self.entry is not None:
            hint = ("Type a symbol" if self.row == 5 else
                    "Type HEX" + (" or none" if self.row == 2 else ""))
            hint += "  Enter / Esc"
            try:
                style = self.candidate()
            except ValueError:
                pass
        warning = self.message or self.original.error
        if style.foreground == style.background:
            warning = "Choose two different colors."
        elif not warning and a.low_contrast(style):
            warning = "Low contrast"
        if self.confirm:
            hint = "Discard & reload? [y/N]" if self.reloading else "Discard changes? [y/N]"
            warning = ""
        def tint(text):
            return "\033[1;38;2;255;179;71m" + text + RESET if ansi else text

        def muted(text):
            return "\033[2m" + text + RESET if ansi else text

        roomy = not small and height >= 24
        panel = min(width, 54)
        changed = self.draft != self.original.style
        state = lambda v: "On" if v else "Off"
        values = [a.name(style), style.foreground, style.background or "Default",
                  state(style.bold), state(style.italic), style.marker, "", "", ""]
        if self.entry is not None:
            if self.row == 5:
                try:
                    a.marker_width(self.entry)
                    label = self.entry
                except ValueError:
                    label = "?" if self.entry else ""
            else:
                label = self.entry
            values[self.row] = label + "_"
        rows = []
        for i, (key, val) in enumerate(zip(ROWS, values)):
            if i < 6 and not small and self.entry is None:
                val = "‹ " + val + " ›"
            text = ("› " if i == self.row else "  ") + key.ljust(18 if not small else 11) + val
            text = clip(text.rstrip(), width)
            if ansi and i == self.row:
                text = "\033[1;38;2;255;179;71;48;2;48;37;24m" + text + " " * max(0, panel - wcswidth(text)) + RESET
            rows.append(text)
        indent = " " * (a.marker_width(style.marker) + 1)
        sample = [style.marker + (" Review this" if small else " Summarize this change"),
                  indent + ("change." if small else "in two lines, please.")]
        preview = [clip(s, width) for s in sample]
        if ansi:
            preview = [sample_sgr(style) + line + " " * max(0, panel - wcswidth(line)) + RESET
                       for line in preview]
        preview.append(clip("• Here is the summary.", width))
        title = "CodexAmber" if small else "CodexAmber   /   Appearance"
        if self.preview:
            title = "CodexAmber   /   Preview only"
        top = [tint(clip(title + ("  *" if changed else ""), width))] if height >= 16 else []
        bottom = [muted(clip(hint, width))]
        if warning:
            bottom.insert(0, tint(clip(warning, width)))
        elif not small:
            bottom.append(muted("R Reload" + ("    * Unsaved changes" if changed else "")))
        if roomy:
            top.append(muted("─" * panel))
            rows.insert(6, "")
            preview[:0] = ["", muted("PREVIEW " + "─" * (panel - 8))]
            preview.append("")
        room = max(1, height - len(top) - len(bottom) - len(preview) - 1)
        first = max(0, min(self.row - room // 2, len(rows) - room))
        return top + rows[first:first+room] + preview + bottom


@contextmanager
def screen():
    import ctypes
    import msvcrt
    kernel = ctypes.WinDLL("kernel32")
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdout.fileno()))
    mode = ctypes.c_ulong()
    if not kernel.GetConsoleMode(handle, ctypes.byref(mode)):
        raise OSError("A Windows console is required.")
    vt = bool(kernel.SetConsoleMode(handle, mode.value | 5))
    try:
        if vt:
            print("\033[?1049h\033[?25l", end="", flush=True)
        yield vt
    finally:
        if vt:
            try:
                print(RESET + "\033[?25h\033[?1049l", end="", flush=True)
            finally:
                kernel.SetConsoleMode(handle, mode.value)


def read_key():
    import msvcrt
    ch = msvcrt.getwch()
    if ch in ("\0", "\xe0"):
        return {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT"}.get(msvcrt.getwch(), "IGNORE")
    if 0xD800 <= ord(ch) <= 0xDBFF:
        ch = (ch + msvcrt.getwch()).encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    return {"\r": "ENTER", "\x1b": "ESC", "\b": "BACK", "\x03": "CTRL_C"}.get(ch, ch)


def main():
    if os.name != "nt" or not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Open codex-amber settings in an interactive Windows terminal.", file=sys.stderr)
        return 2
    if sys.argv[1:] == ["--preview"]:
        demo = Path(__file__).resolve().parents[1] / "build"
        return run(Editor(demo / "preview-settings.json", preview=True))
    root = Path(os.environ["LOCALAPPDATA"]) / "CodexAmber"
    try:
        meta = json.loads((root / "bin/amber-build.json").read_text("utf8"))
        if not isinstance(meta, dict) or type(meta.get("revision")) is not int or meta["revision"] < 3:
            raise ValueError
    except (OSError, ValueError):
        print("Close all Amber sessions, then run the CodexAmber-Update task or rerun install.ps1.",
              file=sys.stderr)
        return 1
    return run(Editor(root / "settings.json"))


def run(menu):
    try:
        with screen() as vt:
            while not menu.done:
                w, h = shutil.get_terminal_size()
                lines = menu.lines(w, h, vt)
                if vt:
                    rendered = "\033[H" + "\n".join(s + "\033[K" for s in lines) + "\033[J"
                else:
                    rendered = "\n" + "\n".join(lines) + "\n"
                print(rendered,
                      end="", flush=True)
                menu.key(read_key())
    except KeyboardInterrupt:
        print("Cancelled.")
        return 130
    except OSError:
        print("Unable to use this console.", file=sys.stderr)
        return 1
    print(menu.done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
