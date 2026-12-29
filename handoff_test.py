"""No inference. Verify isolated history selection, filtering and bounded replay."""

import json
import tempfile
from pathlib import Path

from compression import zstd

from agent import sensitive
from handoff import prior_tasks, restore, text_event

with tempfile.TemporaryDirectory(dir="work") as tmp:
    state = Path(tmp).resolve()

    def make(n, texts):
        session = f"session-00000000-0000-0000-0000-{n:012d}"
        folder = state / "dsh/sessions/project" / session
        folder.mkdir(parents=True)
        with zstd.open(folder / "session.v4.jsonl.zstd", "wt") as f:
            for kind, text in texts:
                print(
                    json.dumps(
                        dict(
                            type="user/message",
                            data=dict(
                                source=dict(kind=kind),
                                content=[
                                    dict(
                                        type="text",
                                        text="map and memory\nCurrent task: " + text,
                                    )
                                ],
                            ),
                        )
                    ),
                    file=f,
                )
        return session

    a = make(
        1,
        [
            ("user", "obsolete"),
            ("user", "first"),
            ("user", "second"),
            ("user", "keeper " + " filler" * 10000 + " tail"),
            ("user", "pass" "word=syntheticOnly1234"),
            ("checkpoint", "ignore me"),
        ],
    )
    b = make(2, [("user", "other")])
    history = prior_tasks(state, a, sensitive)
    assert len(history) < 750 and json.loads(history)[:2] == ["first", "second"]
    assert "keeper" in history and "tail" in history and "other" not in history
    assert json.loads(prior_tasks(state, b, sensitive)) == ["other"]
    messages = [dict(role="user", content="Ordinary request")]
    assert not restore(messages, history) and "keeper" not in str(messages)
    messages.append(
        dict(role="user", content="You are performing a CONTEXT CHECKPOINT COMPACTION.")
    )
    assert restore(messages, history) and "keeper" in str(messages)
    print("PASS bounded session excerpts and isolation")

assert b"hello" in text_event(b'data: {"choices":[{"delta":{"content":"hello"}}]}\n')
for key in ["tool_calls", "function_call"]:
    try:
        text_event(
            b"data: "
            + json.dumps({"choices": [{"delta": {key: [{"name": "edit"}]}}]}).encode()
        )
    except ValueError:
        pass
    else:
        raise AssertionError(key)
assert text_event(b"data: [DONE]\n") == b"data: [DONE]\n\n"
print("PASS tool-free stream checks")
