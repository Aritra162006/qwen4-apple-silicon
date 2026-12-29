#!/bin/bash
set -eu
source "$(dirname "$0")/env.sh"
cd "$1"; shift
project="$(pwd -P)"
case "$project" in "$ROOT/work/"tmp*|"$ROOT/data/projects/"*/src|"$ROOT/data/checks/"*/src) ;; *) exit 2;; esac
state="$(dirname "$project")/state-$(basename "$project")"
mkdir -p "$state"/{tmp,home,dsh,memory,graph}
node="$(dirname "$(dirname "$(which node)")")"
patch="$ROOT/local.yml"
if [[ "$project" == "$ROOT/data/checks/history-"*/src && "${LOCAL_HISTORY_CHECK:-}" == 1 ]]; then
 patch="$ROOT/work/history-check.yml"
fi
exec /usr/bin/sandbox-exec -D PROJECT="$project" -D STATE="$state" -D NODE="$node" -D PACKAGES="$ROOT/work/harness" -D BIN="$ROOT/bin" -D PATCH="$patch" -f "$ROOT/offline.sb" env -i HOME="$state/home" PATH="$node/bin:$ROOT/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" DSH_HOME="$state/dsh" TMPDIR="$state/tmp" BRIDGE="$ROOT/bin/bridge.py" LOCAL_DUMMY="${LOCAL_DUMMY:?}" LANG=en_US.UTF-8 NO_PROXY=127.0.0.1 LOCAL_STATE="$state" "$ROOT/work/harness/node_modules/.bin/dsh" headless --patch "$patch" --permission-mode workspace-write --approval-policy never "$@"
