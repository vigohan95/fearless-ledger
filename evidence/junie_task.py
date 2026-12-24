#!/usr/bin/env python3
"""Drive one Junie evidence task in the Fearless Ledger project.

Adapted from ~/workspace/proactivity/junie-account-login-probe/drive3.py
(account login verified 2026-12-19; credentials persist in ~/.junie, so
later starts skip auth). Spawns Junie CLI interactively (nice +15),
waits for the main UI, sends the task prompt, waits for the run's
done-check plus an idle prompt, then quits. Session screens and raw
output are saved under evidence/junie-run-0N/.

Usage: nice -n 15 python3 evidence/junie_task.py [1|2|3]
Chain: evidence/run_all_junie.sh runs 1 -> 2 -> 3 in sequence.
"""
import os, pty, sys, time, re, fcntl, termios, struct, select, signal

ROOT = "/home/hatch/workspace/cloud9-jetbrains/fearless-ledger"
RUN = int(sys.argv[1]) if len(sys.argv) > 1 else 1
EVID = os.path.join(ROOT, "evidence", f"junie-run-0{RUN}")


def done_check():
    if RUN == 1:
        t = os.path.join(ROOT, "data", "validate_aggregates.py")
        return os.path.exists(t) and os.path.getsize(t) > 500
    if RUN == 2:
        app = open(os.path.join(ROOT, "web", "app.js")).read()
        tpl = open(os.path.join(ROOT, "web", "build_web.py")).read()
        return "aria-pressed" in app and "aria-label" in tpl
    if RUN == 3:
        src = open(os.path.join(ROOT, "engine", "test_engine.py")).read()
        return src.count("check(") > 39
    if RUN == 4:
        import subprocess
        r = subprocess.run(
            ["python3", os.path.join(ROOT, "data",
                                     "validate_aggregates.py")],
            capture_output=True, text=True, timeout=60)
        return r.returncode == 0 and "VALIDATION OK" in r.stdout
    return False


PROMPTS = {
    1: ("Read evidence/junie-run-01/TASK.md and complete the task it "
        "specifies: implement data/validate_aggregates.py, run it with "
        "nice -n 15 python3 data/validate_aggregates.py, and fix it until "
        "it prints VALIDATION OK. Do not modify any other file."),
    2: ("Read evidence/junie-run-02/TASK.md and complete the task it "
        "specifies: fix the accessibility findings in the web UI, "
        "extend web/smoke_test.js, rebuild, and make the smoke test "
        "and parity test pass. Do not modify engine or data files."),
    3: ("Read evidence/junie-run-03/TASK.md and complete the task it "
        "specifies: extend engine/test_engine.py with the listed "
        "edge-case tests and make the suite pass. Do not modify "
        "engine/engine.py, engine/engine.js, or data files."),
    4: ("Read evidence/junie-run-04/TASK.md and complete the task it "
        "specifies: fix data/validate_aggregates.py so it prints "
        "VALIDATION OK. Only modify that one file."),
}
PROMPT = PROMPTS[RUN]

ROWS, COLS = 40, 120
master, slave = pty.openpty()
fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
pid = os.fork()
if pid == 0:
    os.setsid()
    os.dup2(slave, 0); os.dup2(slave, 1); os.dup2(slave, 2)
    os.chdir(ROOT)
    os.environ["TERM"] = "xterm-256color"
    # Junie resolves user.home from passwd (/root), which is ephemeral
    # across VM restarts; force the persistent home so the account
    # login survives. HOME stays /home/hatch for the wrapper script.
    os.environ["HOME"] = "/home/hatch"
    # VM egress proxy: Java needs the proxy CA in its truststore plus
    # explicit proxy system properties (CA rotates on VM restarts).
    import subprocess, shutil
    ts = "/home/hatch/workspace/tools/java-truststore/cacerts"
    kt = "/home/hatch/workspace/tools/idea/idea-IU-263.9005.84/jbr/bin/keytool"
    cacerts = "/home/hatch/workspace/tools/idea/idea-IU-263.9005.84/jbr/lib/security/cacerts"
    ca = "/usr/local/share/ca-certificates/hatch-egress-ca.crt"
    try:
        os.makedirs(os.path.dirname(ts), exist_ok=True)
        shutil.copyfile(cacerts, ts)
        subprocess.run([kt, "-importcert", "-noprompt", "-alias",
                        "hatch-egress-ca", "-file", ca, "-keystore", ts,
                        "-storepass", "changeit"],
                       capture_output=True, timeout=60)
    except Exception:
        pass
    from urllib.parse import urlparse
    opts = [f"-Djavax.net.ssl.trustStore={ts}",
            "-Djavax.net.ssl.trustStorePassword=changeit",
            "-Duser.home=/home/hatch",
            "-Djdk.http.auth.tunneling.disabledSchemes=",
            "-Djava.net.preferIPv6Addresses=true"]
    pu = urlparse(os.environ.get("https_proxy", ""))
    if pu.hostname:
        for scheme in ("https", "http"):
            opts.append(f"-D{scheme}.proxyHost={pu.hostname}")
            opts.append(f"-D{scheme}.proxyPort={pu.port or 3128}")
            if pu.username:
                opts.append(f"-D{scheme}.proxyUser={pu.username}")
            if pu.password:
                opts.append(f"-D{scheme}.proxyPassword={pu.password}")
    os.environ["JAVA_TOOL_OPTIONS"] = " ".join(opts)
    os.execvp("nice", ["nice", "-n", "15",
                       "/home/hatch/workspace/tools/junie",
                       "--skip-update-check"])
os.close(slave)

buf = b""
def drain(seconds):
    global buf
    end = time.time() + seconds
    while time.time() < end:
        r, _, _ = select.select([master], [], [], 0.5)
        if master in r:
            try:
                data = os.read(master, 65536)
            except OSError:
                return False
            if not data:
                return False
            buf += data
    return True

def clean(b):
    s = b.decode("utf-8", "replace")
    s = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)", " ", s)
    s = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", " ", s)
    s = re.sub(r"\x1b[()][0-9A-Za-z]", " ", s)
    s = re.sub(r"[^\x20-\x7e\n]", " ", s)
    s = re.sub(r"[ ]{2,}", " ", s)
    lines = [l.strip() for l in s.splitlines()]
    return "\n".join([l for l in lines if len(l) > 2])

def snap(name):
    with open(os.path.join(EVID, name), "w") as f:
        f.write(clean(buf)[-8000:])

def set_status(s):
    with open(os.path.join(EVID, "status.txt"), "w") as f:
        f.write(s + "\n")
    print("STATUS:", s, flush=True)

set_status("starting")
# Startup: handle promo dialog, trust dialog, auth menu (if login lost).
deadline = time.time() + 420
ready = False
menu_entered = 0
while time.time() < deadline:
    if not drain(5):
        break
    snap("screen-startup.txt")
    low = clean(buf)[-3000:].lower()
    if "promo code" in low and "enter promo code" in low:
        os.write(master, b"\x1b")
        drain(3)
        continue
    if "trust the contents" in low:
        os.write(master, b"\r")
        drain(5)
        continue
    if "available commands" in low or "ask junie" in low \
            or "type your prompt" in low:
        ready = True
        break
    raw = buf.decode("utf-8", "replace")
    m = re.search(r"https://junie\.jetbrains\.com/cli-auth\?[^\s\"'<>\\]+",
                  raw)
    if m:
        with open(os.path.join(EVID, "auth-url.txt"), "w") as f:
            f.write(m.group(0) + "\n")
        set_status("waiting-for-auth")
        break
    if menu_entered < 3 and ("continue with jetbrains" in low
                             or "statistics" in low
                             or "welcome to junie" in low):
        os.write(master, b"\r")
        menu_entered += 1
        drain(8)
        continue

# If re-authentication is needed, wait for the browser round-trip:
# an external curl to the localhost callback, or a manual code in
# evidence/junie-run-01/code.txt (script presses 'm' and types it).
if not ready and os.path.exists(os.path.join(EVID, "auth-url.txt")):
    code_path = os.path.join(EVID, "code.txt")
    if os.path.exists(code_path):
        os.remove(code_path)
    deadline = time.time() + 14400
    code_sent = False
    while time.time() < deadline:
        if not drain(5):
            break
        snap("screen-auth-wait.txt")
        low = clean(buf)[-3000:].lower()
        if not code_sent and os.path.exists(code_path):
            code = open(code_path).read().strip()
            if code:
                os.write(master, b"m")
                drain(3)
                os.write(master, code.encode() + b"\r")
                code_sent = True
                set_status("code-entered")
        if "promo code" in low and "enter promo code" in low:
            os.write(master, b"\x1b")
            drain(3)
            low = clean(buf)[-3000:].lower()
        if "trust the contents" in low:
            os.write(master, b"\r")
            drain(5)
            continue
        if ("ask junie" in low or "han vigo" in low
                or "available commands" in low
                or "type your prompt" in low) and \
                "waiting for authorization" not in low[-800:]:
            ready = True
            set_status("logged-in")
            break
        if "login failed" in low or "authentication failed" in low:
            set_status("auth-failed")
            break

if not ready:
    snap("screen-final.txt")
    set_status("startup-failed")
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    raise SystemExit(1)

set_status("sending-task")
drain(3)
os.write(master, PROMPT.encode() + b"\r")
set_status("task-sent")

deadline = time.time() + 2400
done = False
idle_since = None
resends = 0
while time.time() < deadline:
    if not drain(10):
        break
    snap("screen-task.txt")
    low = clean(buf)[-3000:].lower()
    if "allow once" in low or "allow running this command" in low \
            or "allow editing" in low or "allow creating" in low \
            or "allow deleting" in low:
        os.write(master, b"\r")
        drain(5)
        continue
    if "trust the contents" in low:
        os.write(master, b"\r")
        drain(5)
        continue
    if "promo code" in low and "enter promo code" in low:
        os.write(master, b"\x1b")
        drain(3)
        continue
    file_ok = done_check()
    idle = ("type your prompt" in low or "ask junie" in low)
    if file_ok and idle:
        if idle_since is None:
            idle_since = time.time()
        elif time.time() - idle_since > 45:
            done = True
            break
    else:
        idle_since = None
    if idle and not file_ok and resends < 0:
        os.write(master, PROMPT.encode() + b"\r")
        resends += 1
        drain(5)

set_status("task-done" if done else "task-timeout")
snap("screen-final.txt")
with open(os.path.join(EVID, "raw-session.bin"), "wb") as f:
    f.write(buf)
try:
    os.write(master, b"/quit\r")
except OSError:
    pass
drain(10)
try:
    os.kill(pid, signal.SIGTERM)
except ProcessLookupError:
    pass
print("DONE" if done else "TIMEOUT")
