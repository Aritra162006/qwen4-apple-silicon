"""Local Engram global preferences written only by the human-facing CLI."""

import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

from agent import root, sensitive


def data():
    folder = (
        root
        / "data"
        / ("checks/preferences" if os.getenv("LOCAL_CHECK") == "1" else "preferences")
    )
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return {**os.environ, "ENGRAM_DATA_DIR": str(folder), "ENGRAM_NO_UPDATE_CHECK": "1"}


def lookup(words):
    env = data()
    if not words or not any(Path(env["ENGRAM_DATA_DIR"]).iterdir()):
        return ""
    r = sp.run(
        [
            "engram",
            "search",
            " ".join(words),
            "--project",
            "preferences",
            "--limit",
            "2",
            "--match",
            "any",
        ],
        env=env,
        timeout=8,
        text=True,
        capture_output=True,
    )
    return (
        r.stdout[:800]
        if r.returncode == 0 and not sensitive.search(r.stdout.encode())
        else ""
    )


def remember(topic, text):
    if (
        not re.fullmatch(r"[a-zA-Z][\w-]{1,63}", topic)
        or not 1 <= len(text) <= 700
        or sensitive.search(text.encode())
    ):
        raise SystemExit("Use a short topic and a non-sensitive preference.")
    p = sp.Popen(
        ["engram", "mcp", "--project", "preferences"],
        env=data(),
        text=True,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
    )
    requests = [
        dict(
            method="initialize",
            params=dict(
                protocolVersion="2024-11-05",
                capabilities={},
                clientInfo=dict(name="preferences", version="1"),
            ),
        ),
        dict(method="notifications/initialized", params={}),
        dict(
            method="tools/call",
            params=dict(
                name="mem_save",
                arguments=dict(
                    title=topic,
                    topic_key="preference/" + topic,
                    content=text,
                    type="preference",
                ),
            ),
        ),
    ]
    for i, r in enumerate(requests):
        if i != 1:
            r["id"] = i + 1
        r["jsonrpc"] = "2.0"
    try:
        out, _ = p.communicate(
            "".join(json.dumps(x) + "\n" for x in requests), timeout=12
        )
    except sp.TimeoutExpired:
        p.kill()
        p.wait()
        raise
    result = next(
        json.loads(x) for x in out.splitlines() if json.loads(x).get("id") == 3
    )
    if result.get("error") or result["result"].get("isError"):
        raise SystemExit("Engram rejected preference")
    print("Saved preference", topic)


if __name__ == "__main__":
    action, *rest = sys.argv[1:]
    if action == "set" and len(rest) >= 2:
        remember(rest[0], " ".join(rest[1:]))
    elif action == "search" and rest:
        print(lookup(rest))
    elif action == "delete" and len(rest) == 1 and rest[0].isdigit():
        sys.exit(sp.call(["engram", "delete", rest[0]], env=data()))
    elif action == "export" and len(rest) == 1 and not Path(rest[0]).exists():
        sys.exit(
            sp.call(
                ["engram", "export", rest[0], "--project", "preferences"], env=data()
            )
        )
    else:
        raise SystemExit(
            "Use prefs set TOPIC TEXT, search WORD, delete ID or export NEWFILE"
        )
