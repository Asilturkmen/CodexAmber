"""Prepare the exact V8 metadata required by the release's Cargo.lock."""
import hashlib
import json
import os
from pathlib import Path
import re
import tarfile
import tomllib
import urllib.request

home = Path(os.environ["CARGO_HOME"])
vendor = Path(os.environ["AMBER_VENDOR"])
packages = tomllib.loads(Path("Cargo.lock").read_text("utf8"))["package"]
v8 = [p for p in packages if p["name"] == "v8" and "rusty_v8.git" in p.get("source", "")]
if not v8:
    raise SystemExit(0)
package, = v8
source = package["source"]
rev = re.fullmatch(r"git\+https://github\.com/openai-oss-forks/rusty_v8\.git\?rev=([a-f0-9]{40})#\1", source)
if not rev or not re.fullmatch(r"\d+\.\d+\.\d+", package["version"]):
    raise ValueError("Unknown V8 dependency")
rev = rev[1]
crate = vendor / ("v8-" + package["version"])
crate.mkdir(parents=True)
files = {}
url = "https://codeload.github.com/openai-oss-forks/rusty_v8/tar.gz/" + rev
with urllib.request.urlopen(url, timeout=180) as response, tarfile.open(fileobj=response, mode="r|gz") as tar:
    for item in tar:
        if not item.isfile():
            continue
        rel = item.name.split("/", 1)[1]
        if "\\" in rel or ":" in rel or ".." in rel.split("/") or rel.startswith("/"):
            raise ValueError(rel)
        target = crate / rel
        buf = tar.extractfile(item).read()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(buf)
        files[rel] = hashlib.sha256(buf).hexdigest()
if tomllib.loads((crate / "Cargo.toml").read_text("utf8"))["package"]["version"] != package["version"]:
    raise ValueError("Wrong V8 revision")
(crate / ".cargo-checksum.json").write_text(json.dumps(dict(files=files, package=None)), encoding="utf8")
(home / "config.toml").write_text(f'''[source.codex-v8]
git = "https://github.com/openai-oss-forks/rusty_v8.git"
rev = "{rev}"
replace-with = "v8-crate-only"
[source.v8-crate-only]
directory = {json.dumps(vendor.as_posix(), ensure_ascii=False)}
''', encoding="utf8")
print("Prepared V8 metadata", rev)
