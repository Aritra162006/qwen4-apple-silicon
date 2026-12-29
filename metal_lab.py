"""Experimental serial Metal inference with a dedicated process, no network."""

import os
import queue
import shutil
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

from resources import counters
from runtime import alive, health, stats

sys.path.insert(0, "work/stratatools")
from strata_tokenizer import Tokenizer

d = Path("work/ora-metal")
trunk = d / "trunk40.gguf"
adapter = d / "loop_adapter_mlx.safetensors"


class MetalRequest:
    def __init__(self, loops, depth=3, *, profile="stock"):
        self.loops = loops
        self.depth = depth
        self.q = queue.Queue()
        self.peak = 0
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
            "--adapt-every",
            "0",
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
            "--prompt-cache",
            "0",
            "--greedy",
        ]
        env.update(
            STRATA_METAL_LOOP_ADAPTIVE="0",
            STRATA_METAL_LOOP_PREFILL_T1="0",
            STRATA_METAL_LOOP_PREFILL_TAIL="0",
        )
        if profile == "phase":
            env["STRATA_METAL_LOOP_ADAPTIVE"] = "1"
        elif profile == "tail":
            env["STRATA_METAL_LOOP_PREFILL_TAIL"] = "32"
        elif profile == "cache":
            args[args.index("--prompt-cache") + 1] = "2"
            args += [
                "--prompt-cache-every",
                "128",
                "--prompt-cache-tail",
                "--conversation-cache-mib",
                "0",
            ]
        elif profile == "draft":
            pack = d / "dflash2-q4_0-sel4.pack"
            if not pack.is_file() or loops:
                raise ValueError("Requires verified T1 draft setup")
            args += [
                "--mtp-draft-vocab",
                str(d / "draft_vocab.bin"),
                "--draft",
                "dflash2",
                "--draft-model",
                str(pack),
                "--draft-tap",
                "block-input",
                "--draft-fallback",
                "none",
                "--spec",
                "8",
                "--draft-conf",
                "0.35",
            ]
        elif profile != "stock":
            raise ValueError("Invalid Metal profile")
        if loops:
            if not adapter.exists():
                raise RuntimeError("Loop adapter missing")
            args += ["--loop-adapter", str(adapter), "--loop-passes", str(depth)]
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
                sample = counters(self.p.pid)
                if sample:
                    self.peak = max(self.peak, sample[0])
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

    def run(self, text, tier, limit=40, omega=0.0, *, think=False):
        if not 1 <= tier <= self.depth or (tier > 1 and not self.loops):
            raise ValueError("Invalid tier")
        if omega not in (0.0, 0.25) or (omega and tier == 1):
            raise ValueError("Unsupported LoopCD setting")
        if "<|" in text:
            raise ValueError("No control tokens in prompts")
        prompt = (
            "<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n<|im_start|>user\n"
            + text
            + "<|im_end|>\n<|im_start|>assistant\n<think></think>"
        )
        if think:
            prompt = prompt.replace(
                "effort is set to off.", "effort is set to low.", 1
            ).removesuffix("</think>")
        ids = self.tok.encode(prompt, parse_special=True)
        if think and ids[-1] != 248068:
            raise ValueError("Unexpected thinking delimiter")
        if len(ids) + limit > 2048:
            raise ValueError("Metal probe exceeds 2048 tokens")
        begin = time.monotonic()
        self.p.stdin.write(
            f"GEN {limit} loop_passes={tier} loop_cd_omega={omega} "
            + ",".join(map(str, ids))
            + "\n"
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
                thought_tokens = 0
                if think:
                    thought_tokens = (
                        tokens.index(248069) if 248069 in tokens else len(tokens)
                    )
                    tokens = tokens[thought_tokens + 1 :]
                result = self.tok.decode(tokens).strip()
                return dict(
                    tier=tier,
                    omega=omega,
                    reasoning_tokens=thought_tokens,
                    final_tokens=len(tokens),
                    peak_footprint_mib=round(self.peak / 2**20, 1),
                    truncated=line.split()[5] == "length",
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
            try:
                self.p.wait(5)
            except sp.TimeoutExpired:
                self.p.kill()
                self.p.wait()
