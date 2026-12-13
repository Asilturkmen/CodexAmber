"""Offline smoke test. Only a local dummy provider and a fresh home are used."""
from pathlib import Path
import json, os, sys, re, threading, time, http.server, tempfile
import uuid
from winpty import PtyProcess
if not __debug__:
    raise RuntimeError("Smoke tests require Python assertions")
probe = Path(__file__).parent / "probe"
probe.mkdir(exist_ok=True)
profile = tempfile.TemporaryDirectory(prefix="profile-",dir=probe,ignore_cleanup_errors=True)
home = Path(profile.name)
project = home / "empty"
project.mkdir()
local = home / "local"
settings = local / "CodexAmber/settings.json"
settings.parent.mkdir(parents=True)
style = dict(schema_version=1, foreground="#FFB347", background="#302518",
             bold=True, italic=False, marker="\u276f")
if "--style" in sys.argv:
    selected = sys.argv[sys.argv.index("--style") + 1]
    if selected == "custom":
        style.update(foreground="#78D9FF", background=None, bold=False, italic=True, marker="\u26a1")
    elif selected in ("broken", "future", "escape", "oversize", "wrongtype"):
        invalid = {"broken": "{", "future": json.dumps(dict(style, schema_version=9)),
                   "escape": json.dumps(dict(style, marker="\x1b")),
                   "oversize": " " * 4097, "wrongtype": json.dumps(dict(style, bold=1))}
        settings.write_text(invalid[selected], encoding="utf8")
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import appearance
        from dataclasses import asdict
        style = asdict(appearance.PALETTES[selected])
    if not settings.exists():
        settings.write_text(json.dumps(style, ensure_ascii=False), encoding="utf8")
prompt = "Summarize this change." + (" Please explain what changed in the terminal, including the colors and wrapping." if "--wrap" in sys.argv else "")
if "--narrow" in sys.argv:
    prompt = "Summarize bu değişikliği özetle. Türkçe örnek ve devam satırında wrapping."
answer = "Highlighted prompts stand out."
reply_token = "Highlighted"
sent = []
image_inputs = []
class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        self.send_response(404)
        self.end_headers()
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length","0")))
        if not self.path.endswith("responses"):
            self.send_response(404)
            self.end_headers()
            return
        payload = json.loads(body)
        image_inputs.extend(c.get("image_url", "") for obj in payload.get("input", [])
                            if obj.get("role") == "user" for c in obj.get("content", [])
                            if isinstance(c, dict) and c.get("type") == "input_image")
        sent.extend(c.get("text") for obj in payload.get("input",[]) if obj.get("role")=="user" for c in obj.get("content",[]) if isinstance(c,dict) and c.get("type")=="input_text")
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        resp={"id":"resp_probe","object":"response","status":"in_progress","model":"gpt-5","output":[]}
        item={"id":"msg_probe","type":"message","role":"assistant","content":[],"status":"in_progress"}
        def event(evt,**kw):
            self.wfile.write(('data: '+json.dumps(dict(type='response.'+evt,**kw))+'\n\n').encode())
            self.wfile.flush()
        event('created',response=resp)
        event('output_item.added',output_index=0,item=item)
        event('output_text.delta',output_index=0,content_index=0,item_id="msg_probe",delta=answer)
        item.update(content=[{"type":"output_text","text":answer,"annotations":[]}],status="completed")
        event('output_item.done',output_index=0,item=item)
        resp.update(output=[item],status="completed")
        event('completed',response=resp)
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),Server)
threading.Thread(target=srv.serve_forever,daemon=True).start()
(home/"config.toml").write_text(f"""model = "gpt-5"
model_provider = "probe"
approval_policy = "never"
sandbox_mode = "read-only"
check_for_update_on_startup = false
[analytics]
enabled = false
[tui]
screen_reader_detection_done = true
animations = false
[windows]
sandbox = "unelevated"
[projects.'{project}']
trust_level = "trusted"
[model_providers.probe]
name = "Local smoke test"
base_url = "http://127.0.0.1:{srv.server_port}/v1"
wire_api = "responses"
""", encoding="utf8")
env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("ORCA_","CODEX","OPENAI","NO_COLOR","RUST","CARGO","CLAUDE","GITHUB_"))}
env.update(CODEX_DISABLE_UPDATE_CHECK="1",CODEX_HOME=str(home),TERM="xterm-256color",COLORTERM="truecolor",NO_PROXY="localhost,127.0.0.1")
binary=str(Path(sys.argv[1]).resolve())
env["LOCALAPPDATA"] = str(local)
image_test = "--image" in sys.argv
picker_test = "--ambertheme" in sys.argv
paste = "--paste" in sys.argv or image_test
args=[binary,"--no-daemon"]+(["--no-alt-screen"] if "--native" in sys.argv else [])
if not paste and not picker_test:
    args.append(prompt)
proc=PtyProcess.spawn(args,cwd=str(project),env=env,dimensions=(30,44 if "--narrow" in sys.argv else 76))
events=[]
def read():
    try:
        while True:
            chunk=proc.read(16384)
            events.append(chunk)
            if "\x1b[6n" in chunk: proc.write("\x1b[1;1R")
            if "\x1b]11;?" in chunk: proc.write("\x1b]11;rgb:1212/1414/1818\x1b\\")
            if "\x1b]10;?" in chunk: proc.write("\x1b]10;rgb:eeee/eeee/eeee\x1b\\")
            if "\x1b[c" in chunk: proc.write("\x1b[?1;2c")
    except (EOFError,RuntimeError,OSError): pass
threading.Thread(target=read,daemon=True).start()
if picker_test:
    # Type the command rather than pasting it as literal text.
    def open_picker():
        start = len(events)
        for ch in "/ambertheme":
            proc.write(ch)
            time.sleep(.09)
        time.sleep(.25)
        proc.write("\r")
        for _ in range(200):
            if "Dracula" in "".join(events[start:]):
                return
            time.sleep(.025)
        raise AssertionError("The Amber theme picker did not open")

    try:
        for _ in range(300):
            if "shortcuts" in "".join(events):
                break
            time.sleep(.05)
        time.sleep(1)
        open_picker()
        proc.write("\x1b[B")
        time.sleep(.25)
        proc.write("\x1b")
        time.sleep(.5)
        assert not settings.exists(), "Cancel modified appearance settings"
        open_picker()
        proc.write("\x1b[B")
        time.sleep(.25)
        proc.write("\r")
        for _ in range(120):
            if settings.exists():
                break
            time.sleep(.025)
        style.update(foreground="#78D9FF", background="#102934")
        assert json.loads(settings.read_bytes()) == style
        assert not sent and not image_inputs, "Local command reached the provider"
        time.sleep(.4)
        proc.write(prompt)
        time.sleep(.5)
        proc.write("\r")
    except BaseException:
        proc.close(force=True)
        srv.shutdown()
        raise
if paste:
    # Exercise a terminal sending individual key records, without touching
    # the clipboard. Simulate Orca's Alt+Enter encoding for a line break.
    count = 400 if "--large" in sys.argv else 68
    prompt = "StartTEST " + "".join(f"K{i:03}abcdef " for i in range(count)) + "EndTEST"
    if "--multi" in sys.argv:
        prompt = prompt.replace(" K012", "\nK012")
    if "--unicode" in sys.argv:
        prompt = prompt.replace("K031abcdef", "İstanbulış")

    def wait_for(token, timeout):
        end = time.monotonic() + timeout
        while token not in "".join(events):
            if not proc.isalive() or time.monotonic() >= end:
                raise AssertionError(f"Missing terminal output {token!r}")
            time.sleep(.01)

    try:
        wait_for("shortcuts", 16)
        if image_test:
            # Reproduce Orca's quoted temporary PNG path without using the clipboard.
            # Wait for the startup draft to hand off to the conversation composer.
            time.sleep(3)
            proc.write("Describe this ")
            time.sleep(.6)
            with tempfile.TemporaryDirectory(prefix="Amber image ") as folder:
                fixture = Path(__file__).resolve().parents[1] / "docs/buy-me-a-coffee.png"
                path = Path(folder) / f"orca-paste-{int(time.time()*1000)}-{uuid.uuid4()}.png"
                path.write_bytes(fixture.read_bytes())
                proc.write(f'"{path}" ')
                wait_for("[Image #1]", 6)
                assert not sent and not image_inputs, "Paste submitted without Enter"
            # The attachment must survive the temporary source file disappearing.
            time.sleep(.4)
            proc.write("\r")
            wait_for(reply_token, 12)
            assert len(image_inputs) == 1 and image_inputs[0].startswith("data:image/")
            assert any("Describe this" in text for text in sent)
            assert all(path.name not in text for text in sent)
            print("PASS: quoted Orca path became [Image #1] and an actual image input.")
            sys.exit(0)
        time.sleep(.5)
        start = time.monotonic()
        data = prompt.replace("\n", "\x1b\r")
        if "--edit" in sys.argv:
            data = data.removesuffix("EndTEST") + "x\x7fEndTEST"
        proc.write(data)
        marker = f"[Pasted Content {len(prompt)} chars]" if "--large" in sys.argv else "EndTEST"
        wait_for(marker, 18)
        elapsed = time.monotonic() - start
        print(f"{len(prompt)} characters visible in {elapsed:.3f}s", flush=True)
        time.sleep(.4)
        assert not sent, "Unexpected submission during paste"
        # Only the explicit Enter should send the text to the local provider.
        proc.write("\r")
        wait_for(reply_token, 12)
        assert sent.count(prompt) == 1, ("Unexpected submitted text", ascii(str(sent)[-900:]))
        assert elapsed < 3, "Long input rendered too slowly"
        print("PASS: paste preserved and submitted once on explicit Enter.")
    finally:
        if image_test and proc.isalive():
            proc.write("\x03")
            time.sleep(.3)
        proc.close(force=True)
        srv.shutdown()
    sys.exit(0)

for n in range(200):
    time.sleep(0.1)
    if not proc.isalive() or reply_token in "".join(events):
        time.sleep(0.6)
        break
    if n==165 and not sent:
        break
raw="".join(events)
if proc.isalive():
    proc.write("\x03")
    time.sleep(0.2)
    if proc.isalive(): proc.write("\x03")
    time.sleep(0.35)
proc.close(force=True)
srv.shutdown()
if "--log" in sys.argv:
    Path(__file__).with_name("probe-last.log").write_text(raw,encoding="utf8")
print("Terminal",len(raw),"bytes. Unmodified user text reached loopback:",prompt in sent)
plain=re.sub(r"\x1b\[[0-9;?<>:]*[ -/]*[@-~]|\x1b\].*?(?:\x07|\x1b\\)", "",raw)
if reply_token not in raw:
    print(ascii(re.sub(r"\s+"," ",plain.replace("\u2500",""))[-650:]))
# Track the attributes actually in effect when Windows painted each string.
fg=bg=None
bold=dim=italic=False
states={}
sgr=re.compile(r'\x1b\[([0-9;]*)m')
matcher=re.compile(r'\x1b\[[0-9;]*m|\u276f|\u203a|\u26a1|Summarize|wrapping|Highlighted')
for m in matcher.finditer(raw):
    hit=m[0]
    sgrmatch=sgr.fullmatch(hit)
    if not sgrmatch:
        current=(fg,bg,bold,dim,italic)
        states.setdefault(hit,set()).add(current)
        continue
    codes=[int(x or "0") for x in sgrmatch[1].split(";")]
    while codes:
        x=codes.pop(0)
        if x==0: fg=bg=None; bold=dim=italic=False
        elif x==1: bold=True
        elif x==2: dim=True
        elif x==3: italic=True
        elif x==23: italic=False
        elif x==22: bold=dim=False
        elif x==39: fg=None
        elif x==49: bg=None
        elif x in [38,48] and codes:
            n=3 if codes.pop(0)==2 else 1
            color=tuple(codes[:n])
            codes=codes[n:]
            if x==38: fg=color
            if x==48: bg=color
        elif 30<=x<=37 or 90<=x<=97: fg=x
        elif 40<=x<=47 or 100<=x<=107: bg=x
print(ascii(states))
def rgb(value):
    return tuple(bytes.fromhex(value[1:])) if value else None

expected=(rgb(style["foreground"]),rgb(style["background"]),style["bold"],False,style["italic"])
assert prompt in sent
assert (None,None,False,False,False) in states[reply_token] and all(item[0]!=expected[0] for item in states[reply_token])
if "--baseline" not in sys.argv:
    for token in [style["marker"],"Summarize"]+(["wrapping"] if "--wrap" in sys.argv else []):
        assert expected in states[token], ("wrong styling",token,states[token])
    print("PASS: marker, prompt styling, original text and default reply.")
