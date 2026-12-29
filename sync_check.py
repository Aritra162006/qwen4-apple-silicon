"""Render a generated motion fixture, measure impact lag and correct the copied cue."""

import fcntl
import json
import os
import secrets
import subprocess as sp
from pathlib import Path

from agent import command
from checkpoints import save
from runtime import alive, health, stats
from visual import compare, onset, run


def render(wd, dest):
    if stats()[0] != 1 or alive() or health():
        raise SystemExit("Wait for normal pressure and idle inference")
    out = command("node render.mjs", wd, timeout=20)
    if not out.startswith("exit 0\n"):
        raise RuntimeError(out[:200])
    rgb, pcm = wd / "preview.rgb", wd / "preview.pcm"
    assert rgb.stat().st_size == 320 * 180 * 60 * 3 and pcm.stat().st_size == 192000
    run(
        [
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "320x180",
            "-framerate",
            "30",
            "-i",
            rgb,
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-i",
            pcm,
            "-threads",
            "1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-threads:a",
            "1",
            "-c:a",
            "aac",
            dest,
        ]
    )
    rgb.unlink()
    pcm.unlink()
    pixels = run(
        [
            "-i",
            dest,
            "-vf",
            "scale=160:90,format=rgb24",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    size = 160 * 90 * 3
    assert len(pixels) == 60 * size
    heights = []
    for pos in range(0, len(pixels), size):
        ys = [i // 160 for i, v in enumerate(pixels[pos : pos + size : 3]) if v > 170]
        assert len(ys) > 50
        heights.append(sum(ys) / len(ys))
    impact = max(range(60), key=heights.__getitem__)
    audio = onset(dest)
    return dict(impact_frame=impact, onset=audio, lag=round(audio - impact / 30, 3))


def check():
    os.environ["LOCAL_CHECK"] = "1"
    key = "sync-" + secrets.token_hex(4)
    source = Path("fixtures/bounce")
    original = (source / "motion.mjs").read_bytes()
    sp.run(["./mac", "init", key, source], check=True, timeout=45, stdout=sp.DEVNULL)
    wd = Path("data/checks", key, "src").resolve()
    root = Path("logs", key)
    root.mkdir(mode=0o700)
    with (
        open("data/agent.lock", "a") as lock,
        open("data/runtime.lock", "a") as runtime,
    ):
        for f in [lock, runtime]:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = render(wd, root / "before.mp4")
        assert before["impact_frame"] == 30 and 0.15 <= before["lag"] <= 0.21
        path = wd / "motion.mjs"
        updated = round(1.18 - before["lag"], 3)
        path.write_text(
            path.read_text().replace("cueSeconds = 1.18", f"cueSeconds = {updated}")
        )
        save(wd, "Correct synthetic audio cue")
        after = render(wd, root / "after.mp4")
        report = compare(root / "before.mp4", root / "after.mp4", root / "review")
        assert report["max_rgb_error"] == 0 and abs(after["lag"]) <= 0.01
        assert (source / "motion.mjs").read_bytes() == original
        result = dict(
            before=before,
            after=after,
            visual_delta=report["max_rgb_error"],
            path=str(root),
        )
        (root / "sync.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result))


if __name__ == "__main__":
    check()
