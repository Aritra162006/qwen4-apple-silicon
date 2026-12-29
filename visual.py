"""Local comparison of video output. Sampling can miss brief events."""

import fcntl
import json
import statistics
import subprocess as sp
import sys
import tempfile
import uuid
from pathlib import Path

from preview import inspect
from runtime import alive, health


def run(args):
    return sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            *args,
        ],
        timeout=120,
    )


def thumb(path, seconds, dest):
    run(
        [
            "-ss",
            str(max(0, seconds)),
            "-i",
            path,
            "-frames:v",
            "1",
            "-vf",
            "scale=640:640:force_original_aspect_ratio=decrease",
            "-threads",
            "1",
            dest,
        ]
    )
    if not dest.is_file():
        raise RuntimeError("No frame at selected time")


def frames(path):
    return run(
        [
            "-i",
            path,
            "-vf",
            "fps=5,scale=96:54,format=rgb24",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
    )


def onset(path):
    # First 10 ms mono block with RMS above approx. -40 dBFS.
    raw = run(
        [
            "-i",
            path,
            "-t",
            "60",
            "-vn",
            "-ac",
            "1",
            "-ar",
            "8000",
            "-threads",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    samples = memoryview(raw).cast("h")
    for i in range(0, len(samples) - 79, 80):
        if sum(x * x for x in samples[i : i + 80]) > 80 * 328**2:
            return i / 8000
    return None


def compare(a, b, out):
    first, second = inspect(a), inspect(b)
    if max(first["duration"], second["duration"]) > 300:
        raise ValueError("Use preview clips up to five minutes")
    n = 96 * 54 * 3
    x, y = frames(a), frames(b)
    if not min(len(x), len(y)):
        raise ValueError("Empty clip")
    mae = [
        sum(abs(p - q) for p, q in zip(x[i : i + n], y[i : i + n])) / n
        for i in range(0, min(len(x), len(y)), n)
    ]
    worst = max(range(len(mae)), key=mae.__getitem__)
    t = (worst + 0.5) / 5
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for path, tag in [(a, "reference"), (b, "candidate")]:
        thumb(
            path,
            min(t, max(0, min(first["duration"], second["duration"]) - 0.1)),
            out / (tag + ".png"),
        )
    starts = [
        onset(path) if stats["audio_end_delta"] is not None else None
        for path, stats in [(a, first), (b, second)]
    ]
    report = dict(
        reference=first,
        candidate=second,
        common_samples=len(mae),
        different_samples=sum(v >= 1 for v in mae),
        mean_rgb_error=round(statistics.mean(mae), 3),
        max_rgb_error=round(max(mae), 3),
        worst_sample_s=t,
        audio_onsets_s=starts,
        duration_change_s=second["duration"] - first["duration"],
    )
    (out / "comparison.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    lock = open("data/agent.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if alive() or health():
        raise SystemExit("Stop inference before comparing clips")
    base = Path("logs") / ("frames-" + uuid.uuid4().hex[:8])
    if len(sys.argv) == 3:
        a, b = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
        if any(
            not p.is_file() or p.suffix.lower() not in [".mp4", ".mov", ".webm", ".mkv"]
            for p in [a, b]
        ):
            raise SystemExit("Use local clips")
        print(compare(a, b, base))
        print(base)
    else:
        a = Path("logs/timing.mp4")
        with tempfile.TemporaryDirectory(dir="work") as tmp:
            b = Path(tmp) / "variant.mp4"
            run(
                [
                    "-i",
                    a,
                    "-vf",
                    "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,2,2.6)'",
                    "-c:a",
                    "copy",
                    "-threads",
                    "1",
                    b,
                ]
            )
            control = compare(a, a, Path(tmp) / "same")
            test = compare(a, b, base)
            assert (
                control["max_rgb_error"] == 0
                and test["candidate"]["black"] >= 2
                and 2 <= test["worst_sample_s"] <= 2.6
            )
            # Known nonmusical test impulses validate time detection at 10 ms resolution.
            import struct
            import wave

            starts = []
            for offset in (0.25, 0.44):
                clip = Path(tmp) / "test.wav"
                with wave.open(str(clip), "wb") as fp:
                    fp.setparams((1, 2, 8000, 0, "NONE", "NONE"))
                    fp.writeframes(
                        bytes(round(offset * 8000) * 2)
                        + struct.pack("<h", 16000) * 80
                        + bytes(16000)
                    )
                starts.append(onset(clip))
            assert starts == [0.25, 0.44], starts
            print(test)
            print(base, "test impulses", starts)
