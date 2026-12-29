"""No model. Only generated synthetic data is used."""

import os
import signal
import socket
import subprocess as sp
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from agent import command, route, snapshot
from bench import graph
from budget import fit
from retrieval import candidates, healthy, refresh, trim_tools

root = Path.cwd()
os.environ["LOCAL_CHECK"] = "1"
name = "qa-" + uuid.uuid4().hex[:8]
base = root / "data/checks" / name
wd = base / "src"


def report(label, t):
    print("PASS", label, round(time.monotonic() - t, 2), "s", flush=True)


def check_graph():
    t = time.monotonic()
    sp.run(
        ["./mac", "init", name, "fixtures/sample"],
        check=True,
        stdout=sp.DEVNULL,
        timeout=60,
    )
    (wd / "clock.test.ts").write_text(
        'import {ticks} from "./clock.ts";\nexport function checkClock(){return ticks(2)===48;}'
    )
    pr = refresh(wd)
    c = candidates("ticks clock", wd, pr)
    assert "clock.ts 3-5" in c and "clock.test.ts" in c, c
    a = wd / "clock.ts"
    orig = a.read_text()
    a.write_text(orig + "\nexport function addedSymbol(){return 2;}\n")
    assert "clock.ts" in candidates("addedSymbol", wd, refresh(wd))
    a.write_text(orig)
    assert "addedSymbol" not in candidates("addedSymbol", wd, refresh(wd))
    report("ranked test discovery and edit/revert", t)
    # Seed an invalid database in an unused, synthetic cache, never a live index.
    t = time.monotonic()
    broken = base / ("index-" + uuid.uuid4().hex)
    broken.mkdir()
    fake = broken / (pr + ".db")
    fake.write_bytes(b"broken synthetic index")
    (base / "current-index").write_text(broken.name)
    pr = refresh(wd)
    assert fake.read_bytes() == b"broken synthetic index"
    assert healthy(Path(os.environ["CBM_CACHE_DIR"]))
    assert "content_verified: true" in graph(
        "get_code_snippet", project=pr, qualified_name="ticks"
    )
    assert "elapsed" in graph("trace_path", project=pr, function_name="ticks", depth=1)
    report("damaged index recovery with original retained", t)


def check_local():
    t = time.monotonic()
    for n, expected in [(100, 0), (30500, 60), (38000, 75), (44000, 85)]:
        msgs = [
            dict(role="user", content="keep requirements"),
            dict(role="tool", content="a" * n),
            dict(role="tool", content="repeat"),
            dict(role="tool", content="repeat"),
            dict(role="tool", content="error details"),
        ]
        assert (
            trim_tools(msgs) == expected
            and msgs[-1]["content"] == "error details"
            and msgs[0]["content"] == "keep requirements"
        )
        if expected:
            assert "duplicate" in msgs[2]["content"] and len(msgs[1]["content"]) <= 2500
    checkpoints = []
    for measured, target in [(14900, 1356), (16380, None)]:
        body = {
            "messages": [dict(role="user", content="Retain task")],
            "max_tokens": 3072,
        }
        try:
            row = fit(body, lambda: checkpoints.append(measured), lambda _: measured)
        except ValueError as err:
            assert target is None and "Insufficient output space" in str(err)
        else:
            assert row["output"] == target
        assert body["messages"][0]["content"] == "Retain task"
    assert checkpoints == [14900, 16380]
    for prompt, mode, expected in [
        ("Kotlin docs", "auto", ("T1", False)),
        ("physics engine", "auto", ("T1", True)),
        ("multi-file Kotlin", "auto", ("T2", True)),
        ("architecture", "auto", ("T3", True)),
        ("docs", "T3", ("T3", True)),
    ]:
        assert route(prompt, mode) == expected
    report("four context bands and routing overrides", t)
    t = time.monotonic()
    with tempfile.TemporaryDirectory(dir="/private/tmp") as folder:
        src = Path(folder)
        (src / "ok.ts").write_text("export const n=1")
        (src / "sensitive.ts").write_text('const pass' 'word="syntheticValueOnly";')
        (src / "token.json").write_text("{}")
        (src / "link.ts").symlink_to(src / "ok.ts")
        (src / "node_modules").mkdir()
        (src / "node_modules/skip.ts").write_text("not eligible")
        snapshot(src, base / "filtered")
        assert [p.name for p in (base / "filtered").iterdir()] == ["ok.ts"]
    report("snapshot exclusion of symlinks, sensitive markers and dependencies", t)
    t = time.monotonic()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        s.settimeout(0.1)
        port = s.getsockname()[1]
        r = command(f"curl --max-time 1 -fsS http://127.0.0.1:{port}/", wd)
        assert not r.startswith("exit 0\n")
        try:
            s.accept()
            raise AssertionError("Sandbox reached a live listener")
        except TimeoutError:
            pass
    assert "Operation not permitted" in command("cat ../../../../STATE.md", wd)
    assert "exit 0\n" in command("node --version", wd)
    try:
        command("sleep 15", wd, timeout=0.3)
        raise AssertionError("no timeout")
    except sp.TimeoutExpired:
        pass
    report("shell denial against live loopback and outside file, Node, timeout", t)


class Hang(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["content-length"]))
        self.server.event.set()
        self.server.release.wait(30)


def check_cancel():
    t = time.monotonic()
    with HTTPServer(("127.0.0.1", 19372), Hang) as server:
        server.event = threading.Event()
        server.release = threading.Event()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        p = sp.Popen(
            ["./mac", "ask", name, "Inspect ticks using only test data"],
            stdout=sp.DEVNULL,
            start_new_session=True,
        )
        try:
            assert server.event.wait(35), "did not reach mock"
            conflict = sp.run(
                ["./mac", "find", name, "ticks"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            assert conflict.returncode and "active" in conflict.stderr
            p.send_signal(signal.SIGINT)
            assert p.wait(10) != 0
            assert (base / "state-src/session").is_file()
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            server.release.set()
            server.shutdown()
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 19371))
    checkpoint = base / "state-src/session"
    session = checkpoint.read_text()
    from integration import Mock

    with HTTPServer(("127.0.0.1", 19372), Mock) as resumed:
        resumed.step = 20
        resumed.results = []
        threading.Thread(target=resumed.serve_forever, daemon=True).start()
        try:
            r = sp.run(
                ["./mac", "resume", name, "Continue after interrupted request"],
                text=True,
                capture_output=True,
                timeout=35,
            )
            assert (
                not r.returncode
                and "verified" in r.stdout
                and checkpoint.read_text() == session
            ), (r.stdout, r.stderr)
        finally:
            resumed.shutdown()
    report("one-request lock, cancellation and same-session restart", t)


if __name__ == "__main__":
    check_graph()
    check_local()
    check_cancel()
