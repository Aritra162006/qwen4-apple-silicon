"""Two independent synthetic conversations with a controlled prior reasoning field."""

import fcntl
import json
import time

from live import request
from runtime import alive, health, stats

lock = open("data/agent.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
assert alive() and health()
start = stats()[1]
for keep in [True, False]:
    assert stats()[0] == 1 and stats()[1] - start < 384
    payload = dict(
        model="qwen4",
        messages=[
            dict(
                role="user", content="The tick rate is 24 frames per second. Confirm."
            ),
            dict(
                role="assistant",
                reasoning_content="SYNTHETIC_PAD" + " blue" * 256,
                content="Confirmed.",
            ),
            dict(
                role="user",
                content="How many frames in two seconds? Return the integer only.",
            ),
        ],
        chat_template_kwargs={"enable_thinking": False, "preserve_thinking": keep},
        temperature=0,
        max_tokens=12,
        cache_prompt=False,
        stream=True,
        stream_options={"include_usage": True},
    )
    t = time.monotonic()
    first = None
    answer = ""
    for line in request(payload):
        if not line.startswith(b"data: ") or b"[DONE]" in line:
            continue
        d = json.loads(line[6:])
        if "error" in d:
            raise ValueError(d["error"])
        if d.get("usage"):
            usage = d["usage"]
        for c in d["choices"]:
            piece = c["delta"].get("content") or ""
            if piece and first is None:
                first = time.monotonic() - t
            answer += piece
    print(
        json.dumps(
            dict(
                preserve=keep,
                ttft=round(first, 3) if first else None,
                seconds=round(time.monotonic() - t, 3),
                exact=answer.strip() == "48",
                usage=usage,
                pressure=stats()[0],
                swap_delta=stats()[1] - start,
            )
        ),
        flush=True,
    )
