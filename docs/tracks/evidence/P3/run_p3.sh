#!/bin/sh
# The rest of P3, offline. Safe to run again after any interruption: finished steps are skipped or loaded from disk.
# It never touches the sealed fires.  Start: see RESUME.md next to this file.
cd "$(dirname "$0")/../../../.." || exit 1
E3=docs/tracks/evidence/P3
exec 9> datasets/processed/p3.lock
flock -n 9 || { echo "already running"; exit 0; }
export PYTHONPATH=.
R=datasets/raw/.venv/bin/python
step() { echo "== $(date '+%F %T') $*"; }
bench() {   # $1 = G or F, $2 = a key its finished results must hold
    if grep -q "\"$2\"" $E3/results_$1.json 2>/dev/null; then step "$1 already done"; return; fi
    if [ ! -f datasets/processed/bench/$1/index.json ]; then
        step "cache $1"; OMP_NUM_THREADS=1 $R -W ignore -u tools/benchmark.py cache $1 || exit 1
    fi
    step "run $1"; OMP_NUM_THREADS=4 $R -W ignore -u tools/benchmark.py run $1 || exit 1
}
bench G strata
bench F go_checks
step "latency (run while nothing else of ours is running)"
[ -f $E3/latency.json ] || $R -W ignore $E3/latency.py || exit 1
step "full test suite, offline"
uptime
/home/visshal/firelinehumble/.venv/bin/python -m pytest -q 2>&1 | tail -15 > $E3/tests_idle.log
cat $E3/tests_idle.log
step "research-environment tests"
$R -m pytest -q tests/test_progression.py tests/test_ingest.py 2>&1 | tail -3
step "finished"
