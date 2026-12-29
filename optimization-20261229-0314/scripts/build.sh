set -eu
S=source/llama.cpp-b13759
cmake -S "$S" -B builds/work -DBUILD_SHARED_LIBS=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_METAL_EMBED_LIBRARY=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build builds/work --target llama-server -j 4
mkdir -p builds/$1
cp builds/work/bin/llama-server builds/$1/
cp builds/work/CMakeCache.txt builds/$1/
