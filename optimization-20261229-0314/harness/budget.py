"""Measure a templated request on the supervised server. Leave durable sessions intact."""

import http.client
import json

from retrieval import trim_tools

WINDOW = 16384


def post(endpoint, body):
    c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=30)
    try:
        c.request(
            "POST", endpoint, json.dumps(body), {"Content-Type": "application/json"}
        )
        r = c.getresponse()
        if r.status != 200:
            raise ValueError(f"Context measurement failed at {endpoint} ({r.status})")
        return json.loads(r.read())
    finally:
        c.close()


def count(body):
    template = {
        k: body[k]
        for k in (
            "model",
            "messages",
            "tools",
            "chat_template_kwargs",
            "parallel_tool_calls",
        )
        if k in body
    }
    prompt = post("/apply-template", template)["prompt"]
    return len(
        post("/tokenize", dict(content=prompt, add_special=True, parse_special=True))[
            "tokens"
        ]
    )


def fit(body, checkpoint, measure=count, *, window=WINDOW):
    if not 512 <= window <= WINDOW:
        raise ValueError("Invalid window")
    msgs = body["messages"]
    before = measure(body)
    previous = [m.get("content") for m in msgs if m.get("role") == "tool"]
    band = trim_tools(msgs, window, measured=before)
    if band == 85:
        checkpoint()
    used = (
        measure(body)
        if previous != [m.get("content") for m in msgs if m.get("role") == "tool"]
        else before
    )
    # Only elide older tool responses. Retain the role and call ID for the chat template.
    if used + body["max_tokens"] > window - 128:
        old = [m for m in msgs if m.get("role") == "tool"][:-2]
        changed = False
        for m in old:
            content = m.get("content")
            if isinstance(content, str) and len(content) > 150:
                m["content"] = content[:48] + "\n[see session]\n" + content[-72:]
                changed = True
        if changed:
            used = measure(body)
    room = window - used - 128
    if room < min(256, body["max_tokens"]):
        if band != 85:
            checkpoint()
        raise ValueError(
            "Insufficient output space. Saved checkpoint. Start a focused ask."
        )
    body["max_tokens"] = min(body["max_tokens"], room)
    return dict(before=before, after=used, band=band, output=body["max_tokens"])

def active_window():
    c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=5)
    try:
        c.request("GET", "/props")
        r = c.getresponse()
        if r.status != 200:
            raise ValueError("Server context unavailable")
        return capacity(json.loads(r.read()))
    finally:
        c.close()


def capacity(props):
    # b13759 publishes meta.slot_n_ctx here, already divided by slot count.
    n = props["default_generation_settings"]["n_ctx"]
    if type(n) is not int or n < 4096:
        raise ValueError("Invalid slot")
    return min(n, WINDOW)


def configure(root, n):
    config = (root / "local.yml").read_text()
    config = config.replace("contextWindow: 16384", f"contextWindow: {n}")
    config = config.replace("headroomTokens: 4096", f"headroomTokens: {min(n//2,4096)}")
    (root / "active.yml").write_text(config)
