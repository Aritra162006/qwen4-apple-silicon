import json
import os
import pathlib
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

os.environ["LOCAL_CHECK"] = "1"


class Mock(BaseHTTPRequestHandler):
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert d["stream"] and d["model"] == "qwen4"
        assert "mcp__graph__symbols" in [x["function"]["name"] for x in d["tools"]]
        if hasattr(self.server, "cache_flags"):
            self.server.cache_flags.append(d["cache_prompt"])
        n = self.server.step
        self.server.step += 1
        if n:
            msg = str(d["messages"][-1])
            print(n, msg[:220], flush=True)
            self.server.results.append(msg)
        calls = [
            ("mcp__graph__symbols", dict(name="ticks")),
            ("read", dict(file_path="clock.ts", limit=2)),
            ("write", dict(file_path="demo.ts", content="export const fps = 30;")),
            ("edit", dict(file_path="demo.ts", old_string="30", new_string="31")),
            (
                "edit",
                dict(
                    file_path="clock.ts",
                    old_string="export const RATE = 24;",
                    new_string="export const HZ = 24;",
                ),
            ),
            (
                "edit",
                dict(
                    file_path="main.ts",
                    old_string="ticks, RATE",
                    new_string="ticks, HZ as RATE",
                ),
            ),
            ("bad_tool", {}),
            ("mcp__graph__source", dict(name="ticks")),
            ("mcp__graph__calls", dict(name="ticks")),
        ]
        if n >= len(calls):
            delta = {"content": "verified"}
            end = "stop"
        else:
            name, args = calls[n]
            delta = {
                "tool_calls": [
                    dict(
                        index=0,
                        id="call_" + str(n),
                        type="function",
                        function=dict(name=name, arguments=json.dumps(args)),
                    )
                ]
            }
            end = "tool_calls"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for content, finish in [
            ({"role": "assistant"}, None),
            (delta, None),
            ({}, end),
        ]:
            self.wfile.write(
                (
                    "data: "
                    + json.dumps(
                        dict(
                            id="chatcmpl-local",
                            created=1,
                            object="chat.completion.chunk",
                            model="qwen4",
                            choices=[
                                dict(index=0, delta=content, finish_reason=finish)
                            ],
                        )
                    )
                    + "\n\n"
                ).encode()
            )
        self.wfile.write(b"data: [DONE]\n\n")


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 19372), Mock) as server:
        server.step = 0
        server.cache_flags = []
        os.environ["LOCAL_PREFIX"] = "1"
        server.results = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        import uuid

        name = "test" + uuid.uuid4().hex[:6]

        def run(action, prompt):
            subprocess.run(
                [sys.executable, "agent.py", action, name, prompt],
                timeout=100,
                check=True,
            )

        run("init", "fixtures/sample")
        run("ask", "inspect ticks and edit demo.ts")
        run("resume", "report test")
        assert server.cache_flags == [False] + [True] * 9 + [False], server.cache_flags
        assert b"session-" in subprocess.check_output(
            [sys.executable, "agent.py", "sessions", name, "inspect ticks"]
        )
        assert (
            "clock.ts" in server.results[0]
            and "generated test clock" in server.results[1]
            and "unknown tool" in server.results[6]
        )
        assert "Math.round" in server.results[7] and "elapsed" in server.results[8]
        assert "31" in pathlib.Path("data/checks", name, "src/demo.ts").read_text()
        wd = pathlib.Path("data/checks", name, "src").resolve()
        from checkpoints import git, review

        assert "HZ as RATE" in (wd / "main.ts").read_text()
        from agent import command

        assert command(
            "node --input-type=module -e \"import { HZ } from './clock.ts'; if(HZ!==24)throw Error();\"",
            wd,
        ).startswith("exit 0")
        rev = git(wd, "rev-parse", "HEAD~1").strip()
        review(wd, "recover", [rev])
        assert (
            wd.parent / ("recovered-" + rev) / "clock.ts"
        ).read_bytes() == pathlib.Path("fixtures/sample/clock.ts").read_bytes()
        print("PASS")
