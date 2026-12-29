"""Single writer under the agent lock. Journal stays outside Harness sandbox."""
import hashlib
import json
import os
import re
import tempfile
from handoff import text_event


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_file(root, op):
    if op["name"] not in ("edit", "write"):
        return None, None
    a = op["arguments"]
    p = (root / a["file_path"]).resolve()
    if not p.is_relative_to(root) or (p.exists() and (not p.is_file() or p.stat().st_size > 2**22)):
        raise ValueError("Unavailable edit target")
    raw = p.read_bytes() if p.exists() else None
    before = digest(raw) if raw is not None else "missing"
    if op["name"] == "write":
        return before, digest(a["content"].encode())
    old = a["old_string"].encode()
    if not raw or not old or not raw.count(old) or (raw.count(old)>1 and not a.get("replace_all")):
        return before, None
    return before, digest(raw.replace(old, a["new_string"].encode()))


class Journal:
    def __init__(self, root, sid, new=False):
        if not re.fullmatch("session-[0-9a-f-]{36}", sid):
            raise ValueError("Session")
        self.root = root.resolve()
        self.sid = sid
        self.path = root.parent / (sid + ".json")
        if new and not self.path.exists():
            self.commit(dict(session=sid, version=1, tasks=[], done={}, pending=None, summary="", epoch=0))
        else:
            self.state = self.validate(json.loads(self.path.read_text()))

    def validate(self, s):
        if s["session"] != self.sid or s["version"] != 1:
            raise ValueError("Identity mismatch")
        if not isinstance(s["tasks"], list) or not isinstance(s["done"],dict) or type(s["epoch"]) is not int:
            raise ValueError("Malformed state")
        if not isinstance(s["summary"],str) or s["epoch"]<0 or not all(isinstance(x,str) for x in s["tasks"]):
            raise ValueError("Invalid journal fields")
        if s["pending"] is not None and s["pending"]["id"] in s["done"]:
            raise ValueError("Pending conflict")
        return s

    def commit(self, changes):
        state = {**getattr(self,"state",{}), **changes}
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False, mode="w") as f:
            json.dump(state, f)
            f.flush()
            os.fsync(f.fileno())
        try:
            with open(f.name) as staged:
                self.validate(json.load(staged))
            os.replace(f.name, self.path)
            fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            self.state = state
        finally:
            if os.path.exists(f.name):
                os.unlink(f.name)

    def begin(self, key, op):
        if not key or self.state["pending"] or key in self.state["done"]:
            raise ValueError("Duplicate or unresolved tool")
        pre, expected = inspect_file(self.root, op)
        if op["name"] != "read" and any(x["op"] == op and pre == x["post"] for x in self.state["done"].values()):
            raise ValueError("Duplicate effect")
        self.commit(dict(pending=dict(id=key, op=op, pre=pre, expected=expected)))

    def reconcile(self, msgs):
        p = self.state["pending"]
        if not p:
            return
        post, _ = inspect_file(self.root, p["op"])
        result = next((m for m in msgs if m.get("role")=="tool" and m.get("tool_call_id")==p["id"]), None)
        if not result:
            if not post or post != p["expected"] or post == p["pre"]:
                raise ValueError("Ambiguous tool. Review before continuing")
            result = "Postcondition observed"
        done = dict(self.state["done"])
        done[p["id"]] = dict(p, result=result, post=post)
        self.commit(dict(done=done, pending=None))

    def compact(self, sid, summary):
        if sid != self.sid or not isinstance(summary,str) or not summary.strip() or len(summary)>16384:
            raise ValueError("Invalid summary")
        self.commit(dict(summary=summary, epoch=self.state["epoch"]+1))


def relay(lines, write, j, restricted, summary, cancelled):
    # Hold back dispatchable deltas until a durable intent exists.
    held = []
    call = {}
    content = []
    finish = None
    for line in lines:
        if cancelled.is_set():
            return
        if restricted:
            line = text_event(line)
        if line.startswith(b"data:"):
            raw = line[5:].strip()
            if raw == b"[DONE]":
                if summary and finish != "stop":
                    raise ValueError("Unfinished summary")
                if call and finish != "tool_calls":
                    raise ValueError("Unfinished tool")
                if call:
                    j.begin(call["id"], dict(name=call["name"], arguments=json.loads(call["arguments"])))
                if summary:
                    j.compact(j.sid, "".join(content))
                for b in held:
                    write(b)
                write(line)
                return
            for c in json.loads(raw)["choices"]:
                finish = c.get("finish_reason") or finish
                d = c.get("delta", {})
                if "function_call" in d or "message" in c or c.get("index",0)!=0:
                    raise ValueError("Unsupported format")
                content.append(d.get("content") or "")
                for t in d.get("tool_calls") or []:
                    if t["index"] != 0:
                        raise ValueError("Parallel tools disabled")
                    if t.get("id"):
                        call["id"] = t["id"]
                    for k in ("name","arguments"):
                        call[k] = call.get(k,"") + (t.get("function",{}).get(k) or "")
        if call or summary:
            held.append(line)
        else:
            write(line)
    if not cancelled.is_set():
        raise ValueError("Interrupted stream")
