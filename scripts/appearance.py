"""User-wide CodexAmber settings. No terminal or network access."""
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata

from wcwidth import iter_graphemes, wcswidth

LIMIT = 4096
MARKERS = ("❯", "➜", "◆", "⚡")


@dataclass(frozen=True)
class Style:
    foreground: str = "#FFB347"
    background: str | None = "#302518"
    bold: bool = True
    italic: bool = False
    marker: str = MARKERS[0]
    schema_version: int = 1


PALETTES = {
    "Amber": Style(),
    "Ocean": Style("#78D9FF", "#102934"),
    "Matrix": Style("#76F7A2", "#10291D"),
    "Sakura": Style("#FFB4D2", "#351F2D"),
    "Dracula": Style("#BD93F9", "#282A36"),
}


def name(style):
    return next((n for n, s in PALETTES.items() if s == style), "Custom")


def color(value):
    if not isinstance(value, str) or not re.fullmatch("#?[a-fA-F0-9]{6}", value):
        raise ValueError("Use six hex digits, e.g. #78D9FF.")
    return "#" + value[-6:].upper()


def marker_width(value):
    if (not isinstance(value, str) or not value or len(value.encode()) > 64
            or list(iter_graphemes(value)) != [value]
            or value[0] == "\u200d" or value.endswith("\u200d")
            or any(ch.isspace() or (unicodedata.category(ch) in ("Cc", "Cf", "Cs")
                                   and ch != "\u200d") for ch in value)
            or not any(unicodedata.category(ch)[0] in "LNPS" for ch in value)
            or wcswidth(value) not in (1, 2)):
        raise ValueError("Use one visible symbol, 1 or 2 cells wide.")
    return wcswidth(value)


def validate(style):
    if type(style.schema_version) is not int or style.schema_version != 1:
        raise ValueError("Unsupported settings version.")
    if type(style.bold) is not bool or type(style.italic) is not bool:
        raise ValueError("Bold and italic must be booleans.")
    for c in (style.foreground,) if style.background is None else (style.foreground, style.background):
        if color(c) != c.upper():
            raise ValueError("Expected #RRGGBB.")
    if style.background and style.foreground.upper() == style.background.upper():
        raise ValueError("Choose two different colors.")
    marker_width(style.marker)


def low_contrast(style):
    def luminance(rgb):
        def linear(v):
            return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        return sum(weight * linear(int(rgb[i:i+2], 16) / 255)
                   for i, weight in zip((1, 3, 5), (.2126, .7152, .0722)))
    if style.background is None:
        return False
    a, b = sorted(map(luminance, (style.foreground, style.background)))
    return (b + .05) / (a + .05) < 4.5


def decode(raw):
    if len(raw) > LIMIT:
        raise ValueError("Settings exceed 4 KiB.")

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate field.")
        return result

    try:
        obj = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("Invalid UTF-8 JSON.") from None
    if not isinstance(obj, dict) or obj.keys() != Style.__dataclass_fields__.keys():
        raise ValueError("Missing or unknown field.")
    style = Style(**obj)
    validate(style)
    return Style(**{**obj, "foreground": color(style.foreground),
                    "background": style.background and color(style.background)})


@dataclass(frozen=True)
class Snapshot:
    style: Style = Style()
    raw: bytes | None = None
    error: str = ""


def load(path: Path):
    try:
        with path.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
        return Snapshot(decode(raw), raw)
    except FileNotFoundError:
        return Snapshot()
    except OSError:
        return Snapshot(error="Cannot read settings.json.")
    except UnicodeError:
        return Snapshot(error="Invalid Unicode symbol.")
    except ValueError as error:
        return Snapshot(error=str(error))


class Conflict(ValueError):
    pass


def save(path, original, style):
    if original.error:
        raise ValueError("Back up or repair settings.json first.")
    validate(style)
    data = (json.dumps(asdict(style), indent=2, ensure_ascii=False) + "\n").encode()
    decode(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    # The Windows kernel also removes the lock if the process is interrupted.
    lock = path.with_suffix(".lock")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_TEMPORARY", 0)
    try:
        fd = os.open(lock, flags, 0o600)
    except FileExistsError:
        raise Conflict("Another save is in progress. Reload.") from None
    tmp = None
    try:
        if load(path) != original:
            raise Conflict("Settings changed. Reload before saving.")
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if decode(tmp.read_bytes()) != decode(data):
            raise ValueError("Temporary file verification failed.")
        if load(path) != original:
            raise Conflict("Settings changed. Reload before saving.")
        os.replace(tmp, path)
    finally:
        os.close(fd)
        if not hasattr(os, "O_TEMPORARY"):
            lock.unlink(missing_ok=True)
        if tmp is not None:
            tmp.unlink(missing_ok=True)
