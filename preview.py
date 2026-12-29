"""Deterministic timing proxy, not a scene render."""

import fcntl
import json
import statistics
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from runtime import alive, health


def inspect(path):
    probe = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    v = next(x for x in probe["streams"] if x["codec_type"] == "video")
    a = next((x for x in probe["streams"] if x["codec_type"] == "audio"), None)

    def end(x):
        return float(x.get("start_time", 0)) + float(x["duration"])

    r = dict(
        duration=float(v["duration"]),
        rate=v["avg_frame_rate"],
        audio_end_delta=end(a) - end(v) if a else None,
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(path),
        "-vf",
        "fps=5,scale=64:36,format=gray",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    last = None
    diff = []
    dark = 0
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        while b := p.stdout.read(2304):
            if last:
                diff.append(sum(abs(x - y) for x, y in zip(last, b)) / 2304)
            dark += sum(b) < 2304 * 8
            last = b
        assert p.wait() == 0
    return dict(
        r,
        samples=len(diff) + 1,
        black=dark,
        static_pairs=sum(d < 0.05 for d in diff),
        mean_motion=round(statistics.mean(diff), 3) if diff else None,
    )


if __name__ == "__main__":
    lock = open("data/agent.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if alive() or health():
        raise SystemExit("Stop inference before preview")
    if len(sys.argv) > 1:
        print(inspect(Path(sys.argv[1]).resolve()))
        sys.exit()
    # Synthetic constant speed and eased progress bars.
    a = [(i / 149) ** 2 for i in range(150)]
    with tempfile.TemporaryDirectory(dir="work") as tmp:
        data = Path(tmp) / "timing.gray"
        out = Path(tmp) / "timing.mp4"
        with data.open("wb") as f:
            for i, x in enumerate(a):
                frame = bytearray([32]) * 320 * 64
                for y in range(10, 54):
                    pos = (
                        y * 320
                        + int(300 * (i / (len(a) - 1) if y < 32 else x / a[-1]))
                        + 5
                    )
                    frame[pos : pos + 8] = bytes([235 if y < 32 else 170]) * 8
                f.write(frame)
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-filter_threads",
                "1",
                "-threads",
                "1",
                "-f",
                "rawvideo",
                "-pixel_format",
                "gray",
                "-video_size",
                "320x64",
                "-framerate",
                "30",
                "-i",
                data,
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=mono",
                "-shortest",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                "-threads:v",
                "1",
                "-threads:a",
                "1",
                out,
            ],
            check=True,
        )
        result = inspect(out)
        print(result)
        assert result["black"] == 0 and abs(result["audio_end_delta"]) < 0.05
        out.replace("logs/timing.mp4")
