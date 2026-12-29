"""Validate real template accounting and high water marks without long inference."""

import fcntl
import json

from budget import count, fit
from runtime import alive, health

lock = open("data/agent.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
assert alive() and health()
for n, expected in [(100, 0), (10200, 60), (12500, 75), (14500, 85)]:
    msgs = [dict(role="user", content="Preserve this requirement.")]
    for i, text in enumerate([" blue" * n, "latest trace", "failure: expected 24"]):
        ident = f"call_{i}"
        msgs.extend(
            [
                dict(
                    role="assistant",
                    content="",
                    tool_calls=[
                        dict(
                            id=ident,
                            type="function",
                            function=dict(name="inspect", arguments="{}"),
                        )
                    ],
                ),
                dict(role="tool", tool_call_id=ident, content=text),
            ]
        )
    d = dict(
        messages=msgs,
        model="qwen4",
        tools=[
            dict(
                type="function",
                function=dict(
                    name="inspect", parameters={"type": "object", "properties": {}}
                ),
            )
        ],
        chat_template_kwargs=dict(enable_thinking=False),
        max_tokens=1536,
    )
    snapshots = []
    row = fit(d, lambda: snapshots.append(True))
    print(json.dumps(row), flush=True)
    assert row["band"] == expected and len(snapshots) == int(expected == 85)
    assert (
        msgs[0]["content"] == "Preserve this requirement."
        and msgs[-1]["content"] == "failure: expected 24"
    )
    assert count(d) + d["max_tokens"] <= 16384
    assert not expected or row["after"] < row["before"]
