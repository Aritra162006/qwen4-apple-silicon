"""Local, project-scoped retrieval and recoverable index refresh."""

import json
import os
import re
import sqlite3
import subprocess
import uuid
from contextlib import closing
from pathlib import Path

from bench import graph, index


def healthy(folder):
    files = [
        p
        for p in folder.glob("*.db")
        if p.name not in ("activity.db", "_config.db")
        and not p.name.endswith(".adr.db")
    ]
    if not files:
        return False
    for p in files:
        if p.is_symlink() or p.stat().st_size < 100:
            return False
        try:
            with closing(
                sqlite3.connect(p.as_uri() + "?mode=ro", uri=True, timeout=2)
            ) as db:
                if db.execute("pragma quick_check").fetchone() != ("ok",):
                    return False
        except sqlite3.DatabaseError:
            return False
    return True


def refresh(wd, force=False):
    base = wd.parent
    pointer = base / "current-index"
    folder = base / "state-src/graph"
    if pointer.is_file():
        name = pointer.read_text().strip()
        if not re.fullmatch(r"index-[0-9a-f]{32}", name):
            force = True
        else:
            folder = base / name
    if not force and healthy(folder):
        os.environ["CBM_CACHE_DIR"] = str(folder)
        return index(wd)
    # Never overwrite or delete a damaged graph. Publish a replacement only after checking it.
    fresh = base / ("index-" + uuid.uuid4().hex)
    fresh.mkdir(mode=0o700)
    os.environ["CBM_CACHE_DIR"] = str(fresh)
    subprocess.run(
        ["codebase-memory-mcp", "config", "set", "watcher_enabled", "false"],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=20,
    )
    project = index(wd)
    if not healthy(fresh):
        raise RuntimeError("New graph failed integrity check")
    tmp = pointer.with_suffix(".new")
    tmp.write_text(fresh.name)
    tmp.replace(pointer)
    return project


def candidates(prompt, wd, project):
    words = list(dict.fromkeys(re.findall(r"\b[A-Za-z_][A-Za-z_0-9]{2,60}\b", prompt)))
    ignore = set(
        "the and what this find where about edit test tests write read explain with from which that file files code change show these into using function implement class how does only return inspect".split()
    )
    terms = [w for w in words if w.lower() not in ignore][:8]
    if not terms:
        return ""
    # A single combined query avoids starting the CLI for every identifier.
    result = graph(
        "search_graph",
        project=project,
        name_pattern="^(" + "|".join(terms) + ")$",
        limit=8,
    )
    hits = [
        r.replace(project + ".", "").strip()
        for r in result.splitlines()
        if re.search(r"\.[a-zA-Z]{1,6} \d+-\d+", r)
    ]
    paths = []
    tokens = {x.lower() for x in terms}
    # Pair source basenames from graph matches with similarly named test files.
    for hit in hits:
        location = re.search(r"(\S+\.[a-zA-Z0-9]+) \d+-\d+", hit)
        if location:
            tokens.add(Path(location.group(1)).stem.lower())
    for path in wd.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        label = path.relative_to(wd).as_posix()
        parts = set(
            re.findall("[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", label).lower())
        )
        test = bool(parts & {"tests", "test", "spec", "__tests__"})
        score = 4 * len(parts & tokens) + sum(
            2 for t in tokens if t in path.stem.lower()
        )
        if score:
            paths.append((-(score + int(test)), label))
    ranked = [p for score, p in sorted(paths)[:10]]
    return "\n".join(dict.fromkeys(hits + ranked))[:1800]


def trim_tools(messages, window=16384, *, measured=None):
    # Byte count is an estimate; DeepSeek's meter drives durable summarization.
    estimated = (
        measured
        if measured is not None
        else len(json.dumps(messages, ensure_ascii=False).encode()) / 3
    )
    level = (
        85
        if estimated >= window * 0.85
        else 75
        if estimated >= window * 0.75
        else 60
        if estimated >= window * 0.60
        else 0
    )
    seen = set()
    recent = 0
    for m in reversed(messages):
        text = m.get("content")
        if m.get("role") != "tool" or not isinstance(text, str):
            continue
        recent += 1
        limit = 5000 if recent <= 2 else {0: 5000, 60: 2500, 75: 900, 85: 420}[level]
        if text in seen and level >= 60:
            m["content"] = "[duplicate of later tool result]"
        elif len(text) > limit:
            tail = min(500, limit // 3)
            m["content"] = text[: limit - tail - 20] + "\n[trimmed]\n" + text[-tail:]
        seen.add(text)
    return level
