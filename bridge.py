import http.client
import json
import os
import sys

tools = []
for name, desc, key in [
    ("symbols", "Find symbols by identifier in the current project graph", "name"),
    ("references", "Find exact code references in indexed source", "name"),
    ("source", "Verified source for a function by identifier", "name"),
    ("calls", "One-hop callers and callees by function name", "name"),
    (
        "terminal",
        "Run one command in this scratch copy with explicit user approval",
        "command",
    ),
]:
    tools.append(
        dict(
            name=name,
            description=desc,
            inputSchema=dict(
                type="object",
                properties={key: dict(type="string")},
                required=[key],
                additionalProperties=False,
            ),
        )
    )
for line in sys.stdin:
    q = json.loads(line)
    if "id" not in q:
        continue
    m = q["method"]
    p = q.get("params", {})
    try:
        if m == "initialize":
            r = dict(
                protocolVersion=p["protocolVersion"],
                capabilities={"tools": {}},
                serverInfo=dict(name="local-tools", version="1"),
            )
        elif m == "tools/list":
            r = dict(tools=tools)
        elif m == "tools/call":
            c = http.client.HTTPConnection("127.0.0.1", 19371, timeout=170)
            c.request(
                "POST",
                "/local",
                json.dumps(p).encode(),
                {"Authorization": "Bearer " + os.environ["LOCAL_DUMMY"]},
            )
            response = c.getresponse()
            r = dict(
                content=[dict(type="text", text=response.read().decode())],
                isError=response.status != 200,
            )
        elif m == "ping":
            r = {}
        else:
            raise ValueError("unsupported method")
        out = dict(result=r)
    except Exception as e:
        out = dict(error=dict(code=-32603, message=str(e)))
    print(json.dumps(dict(jsonrpc="2.0", id=q["id"], **out)), flush=True)
