export ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$ROOT/../../bin:$PATH" CBM_CACHE_DIR="$ROOT/data/graph" ENGRAM_DATA_DIR="$ROOT/data/memory" GOMAXPROCS=2 CBM_MAX_THREADS=2 CBM_THREADS=2
umask 077
mkdir -p "$CBM_CACHE_DIR" "$ENGRAM_DATA_DIR"
export CBM_WORKERS=2 CBM_INDEX_SINGLE_THREAD=1
export ENGRAM_NO_UPDATE_CHECK=1
export DSH_HOME="$ROOT/data/dsh" HOME="$ROOT/data/home" PATH="$ROOT/../../work/harness/node_modules/.bin:$PATH"
mkdir -p "$DSH_HOME" "$HOME"
