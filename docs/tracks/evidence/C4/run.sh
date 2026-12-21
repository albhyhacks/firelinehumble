#!/bin/sh
# C4: the whole test suite and the README demo with the network refused.
# From the repository root: sh docs/tracks/evidence/C4/run.sh <python>
py=$1 here=docs/tracks/evidence/C4
export PYTHONPATH="$PWD/$here:$PWD" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
rm -f "$here/blocked.log"
"$py" -c 'import socket
try: socket.create_connection(("192.0.2.1", 80), 1)
except OSError as e: print("guard check:", e)' | tee "$here/guard.txt"
export NO_NETWORK_LOG="$PWD/$here/blocked.log"
"$py" -m pytest -q -p no:cacheprovider -W ignore > "$here/tests.log" 2>&1
echo "pytest exit $?" >> "$here/tests.log"
"$py" -m fireline.server 8766 > "$here/server.log" 2>&1 &
server=$!
sleep 15
timeout 500 "$py" tools/check_demo.py 8766 > "$here/demo.log" 2>&1
echo "check_demo exit $?" >> "$here/demo.log"
kill $server
[ -s "$here/blocked.log" ] && echo "attempted connections:" && cat "$here/blocked.log" || echo "no outside connection was attempted"
tail -4 "$here/tests.log"; cat "$here/demo.log"
