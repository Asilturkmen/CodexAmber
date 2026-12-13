"""Offline smoke test. Only a local dummy provider and a fresh home are used."""
from pathlib import Path
import json, os, sys, re, threading, time, http.server, tempfile
from winpty import PtyProcess
if not __debug__:
    raise RuntimeError("Smoke tests require Python assertions")
probe = Path(__file__).parent / "probe"
probe.mkdir(exist_ok=True)
profile = tempfile.TemporaryDirectory(prefix="profile-",dir=probe,ignore_cleanup_errors=True)
home = Path(profile.name)
project = home / "empty"
project.mkdir()
prompt = "Summarize this change." + (" Please explain what changed in the terminal, including the colors and wrapping." if "--wrap" in sys.argv else "")
answer = "Highlighted prompts stand out."
reply_token = "Highlighted"
sent = []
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
paste = "--paste" in sys.argv
args=[binary,"--no-daemon"]+(["--no-alt-screen"] if "--native" in sys.argv else [])
if not paste:
    args.append(prompt)
proc=PtyProcess.spawn(args,cwd=str(project),env=env,dimensions=(30,76))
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
bold=dim=False
states={}
sgr=re.compile(r'\x1b\[([0-9;]*)m')
matcher=re.compile(r'\x1b\[[0-9;]*m|\u276f|\u203a|Summarize|wrapping|Highlighted')
for m in matcher.finditer(raw):
    hit=m[0]
    sgrmatch=sgr.fullmatch(hit)
    if not sgrmatch:
        current=(fg,bg,bold,dim)
        states.setdefault(hit,set()).add(current)
        continue
    codes=[int(x or "0") for x in sgrmatch[1].split(";")]
    while codes:
        x=codes.pop(0)
        if x==0: fg=bg=None; bold=dim=False
        elif x==1: bold=True
        elif x==2: dim=True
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
expected=((255,179,71),(48,37,24),True,False)
assert prompt in sent
assert (None,None,False,False) in states[reply_token] and all(item[0]!=expected[0] for item in states[reply_token])
if "--baseline" not in sys.argv:
    for token in ["\u276f","Summarize"]+(["wrapping"] if "--wrap" in sys.argv else []):
        assert expected in states[token], ("wrong styling",token,states[token])
    print("PASS: bold amber prefix, prompt body and normal default reply. Original prompt preserved.")
