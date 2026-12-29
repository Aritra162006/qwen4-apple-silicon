"""Long-context probe invoked under speed.py's supervised single-server lock."""
import ctypes as ct
import json
import time
import live
from runtime import stats


def sample(pid):
    data = (ct.c_uint64 * 20)()
    if ct.CDLL("/usr/lib/libproc.dylib").proc_pid_rusage(pid, 2, ct.byref(data)):
        raise RuntimeError("Process counters unavailable")
    # rusage_info_v2 CPU values are in Mach ticks, not wall clock time.
    scale = (ct.c_uint32 * 2)()
    if ct.CDLL(None).mach_timebase_info(ct.byref(scale)):
        raise RuntimeError("Missing Mach timebase")
    return (time.monotonic(), data[18] / 2**20,
            (data[2] + data[3]) * scale[0] / scale[1] / 1e6)


def run(proc, folder, target, threads, cache):
    labels = ["AX21987", "BZ73952", "CT98472"]
    prompt = "Memorize the three record codes in order. Ignore filler.\n"
    for label in labels:
        prompt += " Record code " + label + "." + " blue" * (target // 3)
    prompt += ("\nStart with the three codes separated by spaces. Then write a "
               "numbered list of 100 Python programming tips with examples.")
    body = dict(model="qwen4", messages=[dict(role="user", content=prompt)],
                stream=True, max_tokens=257, temperature=0, cache_prompt=False,
                stream_options={"include_usage": True},
                chat_template_kwargs={"enable_thinking": False})
    first = None
    answer = ""
    usage, timings = {}, {}
    start = sample(proc.pid)
    for line in live.request(body, timeout=3600):
        if not line.startswith(b"data: ") or b"[DONE]" in line:
            continue
        d = json.loads(line[6:])
        if "error" in d:
            raise RuntimeError(d["error"])
        usage = d.get("usage") or usage
        timings = d.get("timings") or timings
        for item in d.get("choices", []):
            part = item["delta"].get("content") or ""
            if part and first is None:
                first = sample(proc.pid)
            answer += part
    end = sample(proc.pid)
    (folder / "answer.txt").write_text(answer)
    n = usage.get("completion_tokens", 0) - 1
    if first is None or n < 1:
        raise RuntimeError("No measurable completion")
    ms = 1000 * (end[0] - first[0]) / n
    pressure, swap = stats()
    result = dict(target=target, threads=threads, cache_mib=cache, usage=usage,
                  ttft=first[0]-start[0], prefill_reads_mib=first[1]-start[1],
                  decode_ms_per_token=ms, tps=1000/ms, decoded_intervals=n,
                  read_mib_per_token=(end[1]-first[1])/n,
                  cpu_ms_per_token=(end[2]-first[2])/n, timings=timings,
                  recall=answer.strip().startswith(" ".join(labels)),
                  pressure=pressure, swap_mib=swap)
    result["valid"] = (target <= usage["prompt_tokens"] < target+768 and
                       n >= 200 and result["recall"] and pressure == 1)
    (folder / "long.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result), flush=True)
    if not result["valid"]:
        raise RuntimeError("Short output, context mismatch, pressure or recall failure")
