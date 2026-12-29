# Reproduction

Use the original project root on the same Mac with Python 3.15, AppleClang, CMake and existing model/runtime installation. Scripts depend on project sources listed in hashes.json. Place the archive files in a new subfolder, below called audit-replay. Never replay on top of historical data. No sudo. Run only one command at a time and stop on any pressure event. These commands are independent stages, not an unattended queue.

```sh
D=audit-replay
python3 -B "$D/evidence.py"
python3 -B "$D/metadata.py" > "$D/metadata.txt"
python3 -B "$D/recovery.py" > "$D/recovery.txt"
git apply --check "$D/window.patch"
python3 -B "$D/cache.py" > "$D/cache.jsonl"
python3 -B "$D/bench_io.py" > "$D/io.jsonl"
clang -O2 "$D/band.c" -o "$D/band"
"$D/band" > "$D/band.txt"
curl -fsSL https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b13759 -o "$D/source.tgz"
tar xzf "$D/source.tgz" -C "$D"
python3 "$D/instrument.py"
cmake -S "$D/llama.cpp-b13759" -B "$D/build" -DBUILD_SHARED_LIBS=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_METAL_EMBED_LIBRARY=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$D/build" --target llama-server -j 3
python3 -B "$D/run.py" 0-4-0-0-base
python3 -B "$D/run.py" 0-4-512-4-prof-tiny 0-4-512-4-off-tiny
python3 -B "$D/run.py" 0-4-512-4-warm-tiny 0-6-512-4-a-tiny 0-8-512-4-a-tiny 0-10-512-4-a-tiny
python3 -B "$D/run.py" 0-4-512-4-repo-tiny
python3 -B "$D/run.py" 0-4-768-4-a-tiny 0-4-1024-4-prof-tiny 0-4-1024-4-off-tiny
python3 -B "$D/run.py" 0-4-1024-4-a-tiny 0-4-1024-4-b-tiny 0-4-1024-4-c-tiny
python3 -B "$D/run.py" 4-4-512-4-prof 8-4-512-4-prof 16-4-512-4-prof 32-4-512-4-prof
python3 "$D/stats.py"
```

Previously aborted profiles (run individually only after resolving pressure) were 0-4-1024-4-warm, 64-4-512-4-prof, 64-4-0-0-base, 0-4-512-4-a-micro-soak and 0-4-512-4-a-micro-small-soak. Pass one profile to run.py. For historical JS replay use 0-4-1024-4-prof-coding-trace. prof and off use the local build, other variants use runtime.path. The wrapper extends speed.py in memory. Check hashes and args before using with changed sources. stats.py needs local engine logs for regenerating stage reports. Inspect interleaved QANS and timing lines on future runs. The archive supplies extracted cycles instead of raw engines.
