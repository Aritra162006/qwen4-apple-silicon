#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export GIT_CEILING_DIRECTORIES="$PWD/source"
S=source/llama.cpp-b13759
A=../audit-20261229-0210
test ! -e "$S" || { echo "Use a fresh evidence directory. Existing source preserved."; exit 1; }
mkdir -p source builds results benchmarks
test "$(shasum -a 256 "$A/source.tgz" | cut -d' ' -f1)" = 4922a3461dc483466ccba950cdf961457a45e0c960b95571c36643ed0278b321
tar xzf "$A/source.tgz" -C source
sh scripts/build.sh B1
(cd "$S"; git apply -p3 ../../patches/audit.diff)
sh scripts/build.sh B2
(cd "$S"; git apply -R -p3 ../../patches/audit.diff; git apply ../../patches/B6.patch)
sh scripts/build.sh B6
sh scripts/test.sh
sh scripts/matched.sh
