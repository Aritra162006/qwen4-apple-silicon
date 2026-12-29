"""Exercise genuine Harness compaction using synthetic usage and a mock summarizer."""

import json
import os
import secrets
import subprocess as sp
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from runtime import alive, health


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        history = json.dumps(body["messages"])
        summary = "CONTEXT CHECKPOINT COMPACTION" in history
        marker = "handoff-" + key
        seen = marker in history
        if summary:
            assert "Historical task excerpts for the handoff." in history, [
                (m["role"], len(str(m.get("content")))) for m in body["messages"]
            ]
            events.append(("compact", key in history))
            response = "Keep frame rate 24. Pending verification. " + marker
        else:
            events.append(("normal", seen))
            response = "continued" if seen else "initial response"
        print(events[-1], len(history), flush=True)
        n = 13000 if len(events) == 1 else 2000
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for piece, reason in [
            ({"role": "assistant", "content": response}, None),
            ({}, "stop"),
        ]:
            obj = dict(
                id="test",
                created=1,
                object="chat.completion.chunk",
                model="qwen4",
                choices=[dict(index=0, delta=piece, finish_reason=reason)],
            )
            if reason:
                obj.update(
                    usage=dict(
                        prompt_tokens=n, completion_tokens=20, total_tokens=n + 20
                    )
                )
            self.wfile.write(("data: " + json.dumps(obj) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


if __name__ == "__main__":
    if alive() or health():
        raise SystemExit("Stop inference first")
    key = secrets.token_hex(5)
    events = []
    name = "compact-" + key
    env = {
        **os.environ,
        "LOCAL_CHECK": "1",
        "LOCAL_BUDGET": "0",
        "LOCAL_TOOLS": "",
        "LOCAL_TRACE": "0",
    }
    checkpoint = Path("data/checks", name, "state-src/session")
    with HTTPServer(("127.0.0.1", 19372), Endpoint) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:

            def call(action, text):
                result = sp.run(
                    ["./mac", action, name, text],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=60,
                )
                if result.returncode:
                    raise RuntimeError(result.stderr[-350:])
                return result.stdout

            call("init", "fixtures/sample")
            call("ask", "Record frame rate 24. Reference " + key)
            session = checkpoint.read_text()
            call("resume", "Continue verification.")
            final = call("resume", "Confirm the handoff.")
            assert (
                ("compact", True) in events
                and events[-1] == ("normal", True)
                and "continued" in final
                and session == checkpoint.read_text()
            ), events
            print("PASS compaction and restored handoff")
        finally:
            server.shutdown()
