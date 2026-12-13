"""Update a Windows x64 CodexAmber installation from stable OpenAI releases."""
import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request

ROOT = Path(os.environ["LOCALAPPDATA"]) / "CodexAmber"
BUILD = ROOT / "build"
SCRIPTS = Path(__file__).resolve().parent
TOOLS = BUILD / "tools/Scripts"
API = "https://api.github.com/repos/openai/codex"
PS = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
HELPERS = ("codex-command-runner", "codex-windows-sandbox-setup",
           "codex-code-mode-host", "codex-exec-server")
VERSION = r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
# Independent of the upstream version. Revision 2 used a plain integer file.
PATCH_REVISION = 3


def write_build(directory, value):
    metadata = {"upstream": value, "revision": PATCH_REVISION}
    (directory / "amber-build.json").write_text(json.dumps(metadata), "utf8")


def revision(directory, expected=None):
    meta = directory / "amber-build.json"
    if meta.exists():
        data = json.loads(meta.read_bytes())
        if (not isinstance(data, dict) or type(data.get("revision")) is not int
                or data["revision"] < 1 or not isinstance(data.get("upstream"), str)
                or (expected is not None and data["upstream"] != expected)):
            raise ValueError("Invalid Amber build metadata")
        version(data["upstream"])
        return data["revision"]
    marker = directory / "amber-revision"
    return 2 if marker.is_file() and marker.read_text("ascii").strip() == "2" else 0


def version(value):
    if not re.fullmatch(VERSION, value):
        raise ValueError(f"Expected stable release, got {value!r}")
    return tuple(map(int, value.split(".")))


def current(directory):
    output = subprocess.check_output([directory / "codex.exe", "--version"], timeout=30, text=True)
    value = output.strip().removeprefix("codex-cli ")
    version(value)
    return value


def api(route):
    request = urllib.request.Request(API + route, headers={"User-Agent": "CodexAmber-updater"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)


def latest():
    release = api("/releases/latest")
    if release["draft"] or release["prerelease"] or not release["tag_name"].startswith("rust-v"):
        raise ValueError("Not a stable Rust release")
    value = release["tag_name"][6:]
    version(value)
    return value, {a["name"]: a["digest"] for a in release["assets"]}


def download(url, destination):
    logging.info("Downloading %s", url)
    with urllib.request.urlopen(url, timeout=180) as response, destination.open("xb") as out:
        shutil.copyfileobj(response, out)


def digest(path):
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def helpers(directory, value, assets, *, fetch):
    for name in HELPERS:
        asset = name + "-x86_64-pc-windows-msvc.exe"
        output = directory / (name + ".exe")
        if fetch:
            # Reuse the official standalone package only on an exact upstream hash match.
            release = Path.home() / ".codex/packages/standalone/releases" / f"{value}-x86_64-pc-windows-msvc"
            for folder in ("bin", "codex-resources"):
                local = release / folder / output.name
                if local.is_file() and digest(local) == assets[asset]:
                    shutil.copyfile(local, output)
                    break
            else:
                download(f"https://github.com/openai/codex/releases/download/rust-v{value}/{asset}", output)
        if digest(output) != assets[asset]:
            raise ValueError(f"Digest mismatch for {asset}")
    subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", """
        $ErrorActionPreference = 'Stop'
        foreach ($name in $env:AMBER_HELPERS.Split(';')) {
            $sig = Get-AuthenticodeSignature -LiteralPath (Join-Path $env:AMBER_DIR ($name+'.exe'))
            if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'OpenAI OpCo, LLC') {
                throw "Invalid OpenAI signature on $name"
            }
        }"""], check=True, timeout=120, env={**os.environ, "AMBER_DIR": str(directory),
                                           "AMBER_HELPERS": ";".join(HELPERS)})


def prepare_lock(src, value):
    manifest = tomllib.loads((src / "Cargo.toml").read_text("utf8"))
    if manifest["workspace"]["package"]["version"] != value:
        raise ValueError("Release and source versions differ")
    lock = src / "Cargo.lock"
    # Release archives stamp Cargo.toml but may retain workspace placeholders.
    blocks = lock.read_text("utf8").split("[[package]]")
    for i, block in enumerate(blocks[1:], 1):
        if '\nsource = ' not in block:
            blocks[i] = block.replace('\nversion = "0.0.0"\n', f'\nversion = "{value}"\n')
    lock.write_bytes("[[package]]".join(blocks).encode("utf8"))


def build(work, value, check):
    # Cargo's libgit2 checkout can exceed MAX_PATH even with git core.longpaths.
    # Keep deep dependencies and the compiler output close to the profile root.
    with tempfile.TemporaryDirectory(prefix=".ca-", dir=Path.home()) as tmp:
        source = Path(tmp)
        result = compile_source(source, value, check)
        if not check:
            return shutil.copy2(result, work / "codex.exe")


def compile_source(work, value, check):
    ref = api(f"/git/ref/tags/rust-v{value}")["object"]
    if ref["type"] == "tag":
        ref = api("/git/tags/" + ref["sha"])["object"]
    sha = ref["sha"]
    if ref["type"] != "commit" or not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Unexpected tag target")
    logging.info("Source commit %s", sha)
    archive = work / "source.tar.gz"
    download("https://codeload.github.com/openai/codex/tar.gz/" + sha, archive)
    with tarfile.open(archive) as tar:
        for member in tar:
            if member.isfile():
                tar.extract(member, work, filter="data")
    src = (work / ("codex-" + sha)).rename(work / "src") / "codex-rs"
    prepare_lock(src, value)
    channel = tomllib.loads((src / "rust-toolchain.toml").read_text("utf8"))["toolchain"]["channel"]
    version(channel)
    cargo = work / "cargo"
    cargo.mkdir()
    # Isolate Cargo configuration from both the user's and the previous build's.
    env = {**os.environ, "CARGO_HOME": str(cargo), "AMBER_VENDOR": str(work / "vendor"),
           "RUSTUP_HOME": str(BUILD / "rustup"), "RUSTUP_TOOLCHAIN": channel,
           "AMBER_TOOLS": str(TOOLS), "AMBER_RUST_BIN": str(BUILD / "cargo/bin"),
           "CARGO_TARGET_DIR": str(work / "target")}
    with (ROOT / "build.log").open("w", encoding="utf8") as log:
        def run(args):
            subprocess.run(args, cwd=src, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
        run([sys.executable, "-I", SCRIPTS / "patch.py", src])
        run([sys.executable, "-I", SCRIPTS / "v8-crate.py"])
        run([sys.executable, "-I", SCRIPTS / "paste.py", src, "--reader"])
        run([PS, "-NoProfile", "-NonInteractive", "-File", SCRIPTS / "build.ps1"]
            + (["-CheckOnly"] if check else []))
    return work / "target/release/codex.exe"


def smoke(directory, value):
    if current(directory) != value:
        raise RuntimeError("Unexpected CLI version")
    checks = [("--wrap",)]
    rev = revision(directory, value)
    if rev >= 2:
        checks.append(("--paste", "--multi", "--unicode"))
    if rev >= 3:
        checks.append(("--wrap", "--style", "custom"))
    for args in checks:
        result = subprocess.run([sys.executable, "-I", SCRIPTS.parent / "tests/probe.py",
                                 directory / "codex.exe", *args], timeout=65, check=True,
                                capture_output=True, text=True, errors="replace")
        if "PASS:" not in result.stdout:
            raise RuntimeError(f"Offline terminal test did not complete: {args}")


def running(directory):
    result = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", """
        $ErrorActionPreference='Stop'
        $prefix = $env:AMBER_DIR + [IO.Path]::DirectorySeparatorChar
        foreach ($process in (Get-Process)) {
            if ($process.ProcessName -like 'codex*' -and $process.Path -and
                $process.Path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { exit 2 }
        }
        exit 0"""], env={**os.environ, "AMBER_DIR": str(directory)}, timeout=30)
    if result.returncode != 2:
        result.check_returncode()
    return result.returncode == 2


def activate(root, candidate):
    live = root / "bin"
    backup = root / "previous"
    if running(live):
        logging.info("Amber is open. Candidate kept for the next check.")
        return False
    if backup.exists():
        if running(backup):
            return False
        if backup.is_symlink() or backup.is_junction() or not (backup / "codex.exe").is_file():
            raise RuntimeError("Unexpected backup directory")
        shutil.rmtree(backup)
    live.rename(backup)
    try:
        candidate.rename(live)
    except BaseException:
        backup.rename(live)
        raise
    logging.info("Activated tested build. Previous installation is in %s", backup)
    return True


def update(mode):
    live = ROOT / "bin"
    backup = ROOT / "previous"
    if not live.exists() and (backup / "codex.exe").is_file():
        backup.rename(live)
        logging.warning("Restored interrupted installation")
        return
    first_install = mode == "install" and not live.exists()
    installed = None if first_install else current(live)
    value, assets = latest()
    logging.info("Installed %s, upstream %s", installed, value)
    if mode == "check":
        return
    if mode == "verify":
        if value != installed:
            raise RuntimeError("Use --verify with the current stable version")
        helpers(live, value, assets, fetch=False)
        smoke(live, value)
        with tempfile.TemporaryDirectory(dir=ROOT, prefix="verify-") as tmp:
            build(Path(tmp), value, True)
        logging.info("Verified source, toolchain, installed helpers and terminal")
        return
    if not first_install and (version(value) < version(installed) or
                              (value == installed and revision(live, installed) >= PATCH_REVISION)):
        if mode == "install":
            if installed == value:
                helpers(live, value, assets, fetch=False)
            smoke(live, installed)
            logging.info("Existing Amber installation passed its terminal test")
        logging.info("No newer stable release")
        return
    staged = ROOT / f"pending-{value}-r{PATCH_REVISION}"
    if not staged.exists():
        if shutil.disk_usage(ROOT).free < 30 * 1024**3:
            raise RuntimeError("At least 30 GiB free space required")
        with tempfile.TemporaryDirectory(dir=ROOT, prefix="build-") as tmp:
            work = Path(tmp)
            candidate = work / "bin"
            candidate.mkdir()
            helpers(candidate, value, assets, fetch=True)
            logging.info("Compiling locally. Follow %s for progress", ROOT / "build.log")
            binary = build(work, value, False)
            shutil.copy2(binary, candidate / "codex.exe")
            write_build(candidate, value)
            smoke(candidate, value)
            candidate.rename(staged)
    else:
        if revision(staged, value) != PATCH_REVISION:
            raise RuntimeError("Unexpected staged Amber patch revision")
        helpers(staged, value, assets, fetch=False)
        smoke(staged, value)
    if first_install:
        staged.rename(live)
        logging.info("Installed CodexAmber %s", value)
    else:
        activate(ROOT, staged)


def main():
    import msvcrt
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    for name in ("check", "verify", "update", "install"):
        modes.add_argument("--" + name, dest="mode", action="store_const", const=name)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(ROOT / "update.log", encoding="utf8"),
                                  logging.StreamHandler()])
    with (ROOT / "update.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            if args.mode == "install":
                raise RuntimeError("Another installation or update is running")
            logging.info("Update already running")
            return
        try:
            update(args.mode)
        except Exception:
            logging.exception("Update failed, see build.log for compiler output")
            raise


if __name__ == "__main__":
    main()
