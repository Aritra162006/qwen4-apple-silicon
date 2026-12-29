import struct
from collections import Counter
from pathlib import Path

for path in sorted(Path("models").glob("*.gguf")):
    with path.open("rb") as f:

        def read(fmt):
            return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

        def string():
            return f.read(read("Q")).decode(errors="replace")

        def value(t):
            if t == 8:
                return string()
            if t == 9:
                k, n = read("I"), read("Q")
                if k == 8:
                    for _ in range(n):
                        f.seek(read("Q"), 1)
                else:
                    f.seek(n * struct.calcsize("<" + "BbhHiIf?xxQqd"[k]), 1)
                return n
            return read("BbHhIif?xxQqd"[t])

        assert f.read(4) == b"GGUF"
        version = read("I")
        count, keys = read("Q"), read("Q")
        for _ in range(keys):
            key = string()
            v = value(read("I"))
            if key in [
                "general.architecture",
                "tokenizer.ggml.pre",
                "tokenizer.ggml.model",
                "tokenizer.ggml.tokens",
                "tokenizer.chat_template",
                "qwen4exp.block_count",
                "qwen4exp.context_length",
            ]:
                print(key, str(v)[:55])
        types = Counter()
        for _ in range(count):
            name = string()
            dims = [read("Q") for i in range(read("I"))]
            t = read("I")
            off = read("Q")
            types[("expert" if "exps" in name else "other", t)] += 1
            if "exps" in name and types["expert", t] == 1 or count < 10:
                print(name, dims, t)
        print(count, types)
