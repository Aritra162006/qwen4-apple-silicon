"""Build a derivative pack with only mismatched gate/up pairs converted to Q8_0."""

import shutil
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, "work/stratatools")
import ctypes as c

import numpy as np
import strata_quants as q
from gguf_reader import GGUFFile
from qwen4_split_gguf import gguf, main

lib = c.CDLL(str(Path("work/llama13759/llama-b13759/libggml-base.dylib").resolve()))


def native(name):
    f = getattr(lib, name)
    f.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
    f.restype = None
    return f


deqs = {
    i: native("dequantize_row_" + gguf.GGMLQuantizationType(i).name.lower())
    for i in (16, 17, 22)
}
quant = native("quantize_row_q8_0_ref")


def convert(x, tid):
    assert x.flags.c_contiguous and x.shape[:2] == (2, 512) and x.dtype == np.uint8
    assert x.shape[2] == {16: 528, 17: 592, 22: 656}[tid]
    raw = np.empty((2, 512, 2048), dtype=np.float32)
    out = np.empty((2, 512, 2176), dtype=np.uint8)
    deqs[tid](x.ctypes.data, raw.ctypes.data, raw.size)
    quant(raw.ctypes.data, out.ctypes.data, raw.size)
    return raw, out


src = next(Path("models").glob("*00001*"))
types = {x.name: x.type_id for x in GGUFFile(src).tensors}
pairs = [
    (f"blk.{i}.ffn_gate_exps.weight", f"blk.{i}.ffn_up_exps.weight") for i in range(40)
]
replace = {name for a, b in pairs if types[a] != types[b] for name in (a, b)}
assert len(replace) == 30
dst = Path("work/ora-metal")
dst.mkdir(exist_ok=True)
target = dst / "trunk40.gguf"


def guard():
    if (
        shutil.disk_usage(".").free < 10 * 2**30
        or sp.check_output(
            ["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]
        ).strip()
        != b"1"
    ):
        raise SystemExit("Pressure or disk gate")


class Writer(gguf.GGUFWriter):
    def add_tensor(self, name, tensor, **kw):
        if name not in replace:
            return super().add_tensor(name, tensor, **kw)
        shape = list(tensor.shape)
        shape[-1] = 2048 * 34 // 32
        assert shape[:2] == [256, 512], shape
        self.add_tensor_info(
            name, tuple(shape), np.uint8, int(np.prod(shape)), raw_dtype=8
        )
        self.tensors[name].tensor = tensor

    def write_tensors_to_file(self, **kw):
        need = sum(t.nbytes for t in self.tensors.values())
        print("bytes", need, flush=True)
        if shutil.disk_usage(".").free < need + 12 * 2**30:
            raise SystemExit("Insufficient space")
        self.write_ti_data_to_file()
        self._pad(self.fout.tell())
        for name, t in self.tensors.items():
            start = self.fout.tell()
            if t.nbytes > 50000000:
                guard()
            if name in replace:
                for i in range(0, 256, 2):
                    raw, v = convert(t.tensor[i : i + 2], types[name])
                    if i == 0:
                        reference = q.dequantize(
                            t.tensor[i : i + 2], gguf.GGMLQuantizationType(types[name])
                        )
                        assert np.allclose(raw, reference, rtol=0.002, atol=0.00001)
                        back = q.dequantize(v, gguf.GGMLQuantizationType(8))
                        err = float(
                            np.sqrt(np.mean((back - raw) ** 2) / np.mean(raw**2))
                        )
                        assert err < 0.02, err
                        print(name, round(err, 6), flush=True)
                    v.tofile(self.fout)
            else:
                np.ascontiguousarray(t.tensor).tofile(self.fout)
            assert self.fout.tell() - start == t.nbytes
            self._pad(t.nbytes)
            t.tensor = None
        self.state = "weights"


gguf.GGUFWriter = Writer
if not target.exists():
    guard()
    tmp = target.with_suffix(".part")
    sys.argv = ["split", "--gguf", str(src), "--out", str(tmp)]
    assert main() in (0, None)
    tmp.rename(target)
guard()
sp.run(
    [
        sys.executable,
        "work/stratatools/iq_pack.py",
        "--gguf",
        str(target),
        "--out",
        str(dst / "pack"),
        "--compat-bf16",
    ],
    check=True,
)
