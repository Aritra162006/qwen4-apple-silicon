import os

os.environ["LOCAL_DUMMY"] = "mock-local"
import json
import pathlib
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class Mock(BaseHTTPRequestHandler):
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        print(
            self.path,
            len(str(d)),
            [x["function"]["name"] for x in d.get("tools", [])],
            flush=True,
        )
        assert d["stream"]
        if not d.get("tools") or any(m["role"] == "tool" for m in d["messages"]):
            print(str(d["messages"][-1])[:250], flush=True)
            delta = {"content": "verified"}
            end = "stop"
        else:
            print(
                [
                    x["function"]["parameters"]
                    for x in d["tools"]
                    if x["function"]["name"] == "read"
                ],
                flush=True,
            )
            delta = {
                "tool_calls": [
                    dict(
                        index=0,
                        id="call_123",
                        type="function",
                        function=dict(
                            name="read",
                            arguments=json.dumps(dict(file_path="demo.txt")),
                        ),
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


with (
    HTTPServer(("127.0.0.1", 19371), Mock) as server,
    tempfile.TemporaryDirectory(dir="work") as wd,
):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    pathlib.Path(wd, "demo.txt").write_text("offline-check-123")
    subprocess.run(["./run.sh", wd, "read demo.txt"], timeout=30, check=True)
