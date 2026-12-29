set -eu
g=builds/work/ggml/src
clang++ -std=c++17 -O2 -Isource/llama.cpp-b13759/ggml/include -fblocks tests/matched.cpp $g/libggml*.a $g/ggml-metal/libggml-metal.a $g/ggml-blas/libggml-blas.a -framework Metal -framework Accelerate -framework Foundation -o builds/matched
