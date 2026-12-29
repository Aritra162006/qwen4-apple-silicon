"""Experimental serial Metal inference with one resident process, no network."""

import os
import queue
import shutil
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

from runtime import alive, health, stats

sys.path.insert(0, "work/stratatools")
from strata_tokenizer import Tokenizer

d = Path("work/ora-metal")
trunk = d / "trunk40.gguf"
adapter = d / "loop_adapter_mlx.safetensors"


class Resident:
    def __init__(self, loops, depth=3):
        self.loops = loops
        self.depth = depth
        self.q = queue.Queue()
        pressure, self.swap = stats()
        if pressure != 1 or alive() or health():
            raise RuntimeError("Busy or memory pressure")
        self.tok = Tokenizer.from_gguf(trunk)
        env = {
            **os.environ,
            "STRATA_METAL_CLASS_WASTE": "0.7",
            "STRATA_METAL_STREAM": "1",
            "STRATA_HC_Q8": "0",
            "STRATA_PREFILL_CPU_SHARE": "0",
            "STRATA_METAL_KV_V4": "1",
            "STRATA_METAL_ARENA_GB": os.getenv("ARENA_GB", "1.0"),
            "STRATA_METAL_WIRE_ARENA": "0",
            "STRATA_METAL_PREFETCH": "0",
            "STRATA_METAL_SPLIT_MOE": "0",
            "STRATA_METAL_F16": "1",
            "STRATA_METAL_PROMPT_CHUNK": "128",
        }
        root = Path("work/strata/engine").resolve()
        env.update(
            STRATA_GGML_COMMON=str(root / "include/strata/quant/strata-quant-common.h"),
            STRATA_METAL_KERNELS=str(root / "metal/kernels"),
            STRATA_METAL_ENGINE_KERNELS=str(root / "metal/src/engine/msl"),
        )
        args = [
            "work/strata/bin/strata",
            "--serve",
            "--pack",
            str(d / "pack"),
            "--native",
            str(trunk),
            "--native-dense-gguf",
            str(trunk),
            "--ple-gguf",
            str(next(Path("models").glob("*00002-of*gguf"))),
            "--expert-cache",
            "64",
            "--mmap-experts",
            "--prefill",
            "128",
            "--max-context",
            "2048",
            "--conversation-cache-mib",
            "512",
            "--conversation-cache-slots",
            "2",
            "--conversation-cache-min-tokens",
            "512",
            "--prompt-cache",
            "4",
            "--greedy",
        ]
        if loops:
            assert adapter.exists()
            args += ["--loop-adapter", str(adapter), "--loop-passes", str(depth)]
        self.start = time.monotonic()
        self.p = sp.Popen(
            args,
            stdin=-1,
            stdout=-1,
            stderr=open("logs/metal-engine", "w"),
            text=True,
            env=env,
            bufsize=1,
        )

        def pump():
            for line in self.p.stdout:
                self.q.put(line.strip())
            self.q.put(None)

        threading.Thread(target=pump, daemon=True).start()
        try:
            for line in self.lines(180):
                if line.startswith("READY"):
                    print(
                        "Ready",
                        self.p.pid,
                        round(time.monotonic() - self.start, 3),
                        line[:240],
                        flush=True,
                    )
                    break
        except BaseException:
            self.close()
            raise

    def lines(self, timeout):
        deadline = time.monotonic() + timeout
        last = 0
        while time.monotonic() < deadline:
            if time.monotonic() - last > 1.5:
                pressure, swap = stats()
                if (
                    pressure != 1
                    or swap - self.swap > 512
                    or shutil.disk_usage(".").free < 8 * 2**30
                ):
                    raise RuntimeError(
                        f"Resource gate: pressure {pressure}, swap delta {swap - self.swap}"
                    )
                last = time.monotonic()
            try:
                line = self.q.get(timeout=1)
            except queue.Empty:
                continue
            if line is None or line.startswith("ERR"):
                raise RuntimeError(line or "Metal stopped")
            yield line
        raise TimeoutError("Metal inference timeout")

    def run(self, text, tier, limit=40):
        assert tier <= self.depth and tier in (1, 2, 3) and (self.loops or tier == 1)
        if "<|" in text:
            raise ValueError("No control tokens in prompts")
        prompt = (
            "<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n<|im_start|>user\n"
            + text
            + "<|im_end|>\n<|im_start|>assistant\n<think></think>"
        )
        ids = self.tok.encode(prompt, parse_special=True)
        if len(ids) + limit > 2048:
            raise ValueError("Metal probe exceeds 2048 tokens")
        begin = time.monotonic()
        self.p.stdin.write(
            f"GEN {limit} loop_passes={tier} " + ",".join(map(str, ids)) + "\n"
        )
        self.p.stdin.flush()
        output = []
        first = None
        for line in self.lines(300):
            if line.startswith("T "):
                if first is None:
                    first = time.monotonic()
                output.append(int(line.split()[1]))
            if line.startswith("DONE"):
                if first is None:
                    raise RuntimeError(line)
                end = time.monotonic()
                tokens = output[:]
                for eos in (248046, 248044):
                    if eos in tokens:
                        tokens = tokens[: tokens.index(eos)]
                result = self.tok.decode(tokens).strip()
                return dict(
                    tier=tier,
                    pid=self.p.pid,
                    prompt_tokens=len(ids),
                    tokens=len(output),
                    ttft=round(first - begin, 3),
                    seconds=round(end - begin, 3),
                    tps=round((len(output) - 1) / max(0.001, end - first), 2),
                    answer=result,
                    engine=line[:200],
                    swap_delta=stats()[1] - self.swap,
                )

    def close(self):
        try:
            self.p.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.p.wait(7)
        except sp.TimeoutExpired:
            self.p.terminate()
            self.p.wait(10)
