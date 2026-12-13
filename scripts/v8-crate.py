"""Use only the pinned Rust crate for dependency resolution.
The CLI loads the separate, stock code-mode host. It does not compile V8.
"""
import hashlib, io, json, os, subprocess, sys, tarfile, urllib.request
from pathlib import Path
home = Path(os.environ["CARGO_HOME"])
vendor = home / "rusty-v8-metadata"
crate = vendor / "v8-152.2.0"
rev = "90a65f887a0c0f048f3784afbcb320b373c8a2e0"
if len(sys.argv)>1:
    repo = sys.argv[1]
    assert subprocess.check_output(["git","-C",repo,"rev-parse","HEAD"],text=True).strip()==rev
    data = subprocess.check_output(["git","-C",repo,"archive","--format=tar","--prefix=v8/",rev])
else:
    with urllib.request.urlopen("https://codeload.github.com/openai-oss-forks/rusty_v8/tar.gz/"+rev,timeout=180) as resp:
        data = resp.read()
files = {}
with tarfile.open(fileobj=io.BytesIO(data)) as tar:
    for item in tar:
        if not item.isfile():
            continue
        rel = item.name.split("/",1)[1]
        target = (crate / rel).resolve()
        if not target.is_relative_to(crate.resolve()):
            raise ValueError(rel)
        buf = tar.extractfile(item).read()
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(buf)
        files[rel] = hashlib.sha256(buf).hexdigest()
(crate/".cargo-checksum.json").write_text(json.dumps(dict(files=files,package=None)))
(home/"config.toml").write_text(f'''[source.codex-v8]
git = "https://github.com/openai-oss-forks/rusty_v8.git"
rev = "{rev}"
replace-with = "v8-crate-only"
[source.v8-crate-only]
directory = "{vendor.as_posix()}"
''', encoding="utf8")
print("Prepared V8 crate", len(files))
