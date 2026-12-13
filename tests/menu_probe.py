"""Exercise the installed launcher and editor in a disposable Windows terminal."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from winpty import PtyProcess


def drive(args, env, steps):
    proc = PtyProcess.spawn(args, env=env, dimensions=(22, 54))
    frames = []

    def read():
        try:
            while True:
                frames.append(proc.read(8192))
        except (EOFError, OSError, RuntimeError):
            pass

    threading.Thread(target=read, daemon=True).start()
    try:
        for token, data in steps:
            end = time.monotonic() + 12
            while token not in "".join(frames):
                if time.monotonic() >= end:
                    raise AssertionError((token, ascii("".join(frames)[-400:])))
                time.sleep(.025)
            frames.clear()
            if data:
                proc.write(data)
        time.sleep(.35)
    finally:
        if proc.isalive():
            proc.close(force=True)


def check(root, local):
    dest = local / "CodexAmber"
    command = dest / "commands/codex-amber.exe"
    meta = dest / "bin/amber-build.json"
    config = dest / "settings.json"
    env = dict(os.environ, LOCALAPPDATA=str(local))
    command.parent.mkdir(parents=True)
    meta.parent.mkdir()
    shutil.copy2(root / "commands" / command.name, command)
    shutil.copytree(root / "settings", dest / "settings", ignore=shutil.ignore_patterns("*.pdb", "*.bak"))
    # Only copy the small Python redirector, venv metadata and the Unicode library.
    tools = dest / "build/tools"
    (tools / "Scripts").mkdir(parents=True)
    for file in ("pyvenv.cfg", "Scripts/python.exe"):
        shutil.copy2(root / "build/tools" / file, tools / file)
    package = "Lib/site-packages/wcwidth"
    shutil.copytree(root / "build/tools" / package, tools / package)
    launcher = [str(command), "settings"]
    result = subprocess.run(launcher, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    assert result.returncode == 2 and b"interactive" in result.stderr
    drive(launcher, env, [("Close all Amber", "")])
    assert not config.exists()
    meta.write_text(json.dumps({"upstream": "0.177.4", "revision": 3}))
    drive(launcher, env, [("Amber", "\x1b[C"), ("Ocean", "\x1b"), ("Discard", "y"), ("Cancelled", "")])
    assert not config.exists()
    drive(launcher, env, [("Amber", "\x1b[C"), ("Ocean", "\x1b[A" * 3 + "\r"), ("Saved.", "")])
    original = config.read_bytes()
    assert json.loads(original)["foreground"] == "#78D9FF"
    drive(launcher, env, [("Ocean", "\x1b[C"), ("Matrix", "\x03"), ("Cancelled", "")])
    assert config.read_bytes() == original
    # A Python stand-in records exactly what the executable received, including
    # empty arguments and strings that would be commands in a shell.
    shutil.copy2(tools / "Scripts/python.exe", meta.parent / "codex.exe")
    shutil.copy2(tools / "pyvenv.cfg", dest / "pyvenv.cfg")
    args = ["settings", "resume", "exec", "--version", "one two", 'quoted "text"', "",
            "a&b|c", "%PATH%", "trailing\\", "Türkçe"]
    result = subprocess.check_output([str(command), "-c",
        "import json,sys; print(json.dumps(sys.argv[1:]))", *args], env=env, timeout=10)
    assert json.loads(result) == args
    print("PASS: offline menu, cancellation, save, Ctrl+C and literal argument forwarding.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Amber menu ") as tmp:
        check(Path(sys.argv[1]), Path(tmp))
