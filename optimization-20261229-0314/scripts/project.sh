set -eu
cd "$(dirname "$0")/.."
mkdir -p experiments/project
cp ../*.py ../*.md ../*.yml ../*.sb ../*.sh ../mac experiments/project/
cp -R ../docs ../fixtures experiments/project/
cd harness
export PATH="$(dirname "$(cat ../../node.path)"):$PATH" LOCAL_CHECK=1 LOCAL_TRACE=1 LOCAL_BUDGET=1
source env.sh
if [ ! -d data/checks/repo/src ]; then python3 -B agent.py init repo ../experiments/project; fi
if [ "${1:-}" = live ]; then
 python3 -B agent.py ask repo 'Which Python file defines fit and which file imports it for the agent request path? Output only the defining filename then the importing filename separated by a space. Do not edit files.'
else
 python3 -B agent.py find repo 'fit budget request' 
fi
