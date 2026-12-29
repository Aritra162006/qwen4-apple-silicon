#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
if [[ -s node.path ]]; then
 export PATH="$(dirname "$(cat node.path)"):$PATH"
fi
./mac status
if [[ ! -t 0 ]]; then exit 0; fi
while true; do
 printf '\n1  Start Qwen     2  Stop       3  Status\n4  New project    5  Ask        6  Resume\n7  Review edits   8  Import     9  Diagnostics\nF  Start fast     B  Saved benchmarks\n0  Exit menu (server unchanged)\n> '
 read -r choice || break
 case "$choice" in
  0) break;;
  f|F) ./mac fast || tail -4 logs/fast-runtime;;
  b|B) python3 speed_summary.py || true;;
  1) ./mac start || tail -4 logs/runtime;;
  2) ./mac stop || true;;
  3) ./mac status || true;;
  9) ./mac doctor || true;;
  4|5|6|7|8)
   printf 'Projects\n'
   for f in data/projects/*/src; do [[ ! -d "$f" ]] || basename "$(dirname "$f")";done
   read -rp 'Project name > ' name
   case "$choice" in
    4) ./mac new "$name" || true;;
    5|6)
     action=ask
     if [[ "$choice" == 6 ]]; then action=resume;fi
     read -rp 'Task > ' task
     ./mac "$action" "$name" "$task" || true;;
    7) ./mac changes "$name" || true;;
    8) read -rp 'Absolute path to source folder > ' src; ./mac init "$name" "$src" || true;;
   esac;;
 esac
done
