import http.client
import json
import sys
import time

from runtime import alive, health, stats


def test(target=0, tool=False, *, process=None, logfile="logs/measure.jsonl"):
    assert health() and (alive() if process is None else process.poll() is None)
    c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=300)
    question = (
        "Return only the sum of 23 and 19."
        if not tool
        else "Call the function check with number 42."
    )
    if target:
        question = (
            "Remember the code ZK7826. "
            + (" blue" * (target - 100))
            + " Return only the remembered code."
        )
    body = dict(
        messages=[dict(role="user", content=question)],
        stream=True,
        temperature=0,
        max_tokens=128,
        cache_prompt=False,
        chat_template_kwargs={"enable_thinking": False},
        stream_options={"include_usage": True},
    )
    if tool:
        body.update(
            tools=[
                dict(
                    type="function",
                    function=dict(
                        name="check",
                        description="Check a number",
                        parameters=dict(
                            type="object",
                            properties=dict(number={"type": "integer"}),
                            required=["number"],
                        ),
                    ),
                )
            ]
        )
    pressure, swap = stats()
    assert pressure == 1
    t = time.monotonic()
    c.request(
        "POST",
        "/v1/chat/completions",
        json.dumps(body),
        {"Content-Type": "application/json"},
    )
    r = c.getresponse()
    if r.status != 200:
        raise RuntimeError(r.read()[:200])
    text = name = args = ""
    first = None
    usage = {}
    timings = {}
    reason = ""
    for line in r:
        if not line.startswith(b"data: ") or b"[DONE]" in line:
            continue
        d = json.loads(line[6:])
        usage = d.get("usage") or usage
        timings = d.get("timings") or timings
        for item in d.get("choices", []):
            delta = item.get("delta", {})
            if any(
                delta.get(k) for k in ["content", "reasoning_content", "tool_calls"]
            ):
                first = first or time.monotonic() - t
            text += delta.get("content") or ""
            reason += delta.get("reasoning_content") or ""
            for tc in delta.get("tool_calls", []):
                fn = tc.get("function", {})
                name += fn.get("name", "")
                args += fn.get("arguments", "")
    elapsed = time.monotonic() - t
    ok = text.strip().strip(".") == ("ZK7826" if target else "42")
    if tool:
        ok = name == "check" and json.loads(args or "{}") == {"number": 42}
    record = dict(
        time=time.time(),
        model=d.get("model"),
        target=target,
        tool=tool,
        ok=ok,
        seconds=round(elapsed, 3),
        ttft=first,
        usage=usage,
        reasoning_chars=len(reason),
        tps=timings.get("predicted_per_second"),
        prompt_tps=timings.get("prompt_per_second"),
        swap_delta=stats()[1] - swap,
    )
    with open(logfile, "a") as f:
        print(json.dumps(record), file=f)
    print(record, flush=True)
    return ok


if __name__ == "__main__":
    import fcntl

    lock = open("data/agent.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if test() and test() and "plain" not in sys.argv and test(tool=True):
        test(8192)
