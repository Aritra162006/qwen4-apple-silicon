import json
import os
import subprocess
import tempfile


def call(method, **kw):
    p.stdin.write(
        json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=kw)) + "\n"
    )
    p.stdin.flush()
    d = json.loads(p.stdout.readline())
    return d["result"]


def tool(name, **args):
    r = call("tools/call", name=name, arguments=args)
    assert not r.get("isError"), r
    return r["content"][0]["text"]


with tempfile.TemporaryDirectory(dir=os.path.abspath("work")) as tmp:
    os.environ["ENGRAM_DATA_DIR"] = tmp

    def cli(*args):
        return subprocess.check_output(["engram", *args], text=True)

    cli("save", "FrameRate", "Sample FPS 30", "--project", "sample")
    cli("save", "Other", "other FPS 24", "--project", "other")
    assert "30" in cli(
        "search", "FPS", "--project", "sample"
    ) and "Sample FPS" not in cli("search", "FPS", "--project", "other")
    p = subprocess.Popen(
        ["engram", "mcp", "--project", "sample"], stdin=-1, stdout=-1, text=True
    )
    call(
        "initialize",
        protocolVersion="2024-11-05",
        capabilities={},
        clientInfo=dict(name="test", version="1"),
    )
    print([x["name"] for x in call("tools/list")["tools"]])
    print(
        tool(
            "mem_update",
            expected_project="sample",
            id=1,
            content="Sample FPS 30 verified",
        )
    )
    p.stdin.close()
    p.wait(timeout=5)
    assert "verified" in cli("search", "FPS", "--project", "sample")
    cli("export", tmp + "/backup.json", "--project", "sample")
    assert "verified" in open(tmp + "/backup.json").read()
    cli("delete", "1", "--hard")
    assert "verified" not in cli("search", "FPS", "--project", "sample")
    print("PASS")
