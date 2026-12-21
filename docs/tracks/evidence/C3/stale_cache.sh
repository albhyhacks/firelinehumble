#!/bin/sh
# C3: does numba's compile cache notice a change to a function compiled in from another file?
# Run from the repository root with a new empty folder: sh docs/tracks/evidence/C3/stale_cache.sh <folder> <python>
# Works on a copy of the code. The repository is not changed.
set -e
work=$1 py=$2
cp -r fireline config.yaml "$work"/
rm -rf "$work"/fireline/__pycache__
cat > "$work"/probe.py <<'P'
import numpy as np
from fireline.engine import cross, PARAMS, BASE, CHANCE
from fireline.rollout import tables
from fireline.synthetic import make_map
snap = make_map(0, 4)
minutes = tables(snap, snap.wind_uv[0])[2]
r = c = 32
direct = cross.py_func(snap.elevation, snap.fuel, snap.density, snap.moisture, r, c, 0, 1, *snap.wind_uv[0], PARAMS, BASE, CHANCE, 100.0)[1]
print(f"planner's compiled table {minutes[r * 64 + c, 4]:.4f} min, engine source {direct:.4f} min")
P
cd "$work"
export PYTHONPATH=.
echo "before the edit:"; "$py" probe.py
sed -i 's/speed = base\[fuel\[r, c\]\] \*/speed = 2 * base[fuel[r, c]] */' fireline/engine.py
grep -q 'speed = 2 \* base' fireline/engine.py
echo "after doubling the speed in engine.py, same cache:"; "$py" probe.py
