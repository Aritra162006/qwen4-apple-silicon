"""Read little-endian b13759 MCT1 traces. Utilization is distinct from physical I/O."""

import struct
import sys
from collections import Counter
from pathlib import Path


def report(file):
    data = Path(file).read_bytes()
    offset = 4

    def read(fmt):
        nonlocal offset
        record = struct.Struct("<" + fmt)
        row = record.unpack_from(data, offset)
        offset += record.size
        return row

    assert data[:4] == b"MCT1"
    layers, used, groups = read("III")
    sizes = {}
    total = 0
    for _ in range(groups):
        dev, n, count = read("III")
        ids = read(f"{count}I")
        *_, nt = read("ddQQQI")
        sz = sum(read(f"{nt}Q"))
        total += sz * n * count
        for i in ids:
            sizes[i] = sz
    freq = Counter()
    while offset < len(data):
        if len(data) - offset < 12:
            break
        layer, width, nids = read("iii")
        assert 0 <= layer < layers and 0 < nids <= 1000000
        if len(data) - offset < 4 * nids:
            offset -= 12
            break
        for eid in read(f"{nids}i"):
            if eid >= 0:
                freq[layer, eid] += 1
    unique = sum(sizes[layer] for layer, eid in freq)
    print(
        file,
        "unparsed bytes",
        len(data) - offset,
        "lookups",
        sum(freq.values()),
        "distinct",
        len(freq),
        "distinct expert MiB",
        round(unique / 2**20),
        "total expert MiB",
        round(total / 2**20),
    )


for p in sys.argv[1:]:
    report(p)
