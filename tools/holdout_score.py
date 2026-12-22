"""The one scoring of the sealed fires under PROTOCOL_P3. NOT TO BE RUN without a GO and the owner's word.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/holdout_score.py --owner-approved

Refuses without that flag, without every GO check, with uncommitted code, or a second time. Everything fitted or chosen
comes from development fires; those near a sealed fire by date or first-map position (never by final extent) are left out.
"""
import json
import subprocess
import sys

from tools import benchmark as B
from tools import progression as P

OUT = P.ROOT / "docs" / "tracks" / "evidence" / "A8"


def git(*args):
    return subprocess.run(["git", *args], cwd=P.ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main():
    assert "--owner-approved" in sys.argv, "the owner has not approved scoring the sealed fires"
    assert not (OUT / "holdout.json").exists(), "the sealed fires have been scored"
    assert not git("status", "--porcelain", "tools", "fireline", "docs/tracks"), "commit the candidate first"
    chosen = json.loads((B.OUT / "results_F.json").read_text())
    assert all(chosen["go_checks"].values()), f"no GO: {chosen['go_checks']}"
    name, result = chosen["adopted"], {}
    for which in ("F", "G"):
        bench = B.Bench(which)
        development = set(bench.fires)
        B.cache(which + "_sealed", P.names(sealed=True))
        bench.dir = B.CACHE / (which + "_sealed")
        bench.add(json.loads((bench.dir / "index.json").read_text()))
        sealed = {r["fire"] for r in bench.rows} - development
        bench.where.update(B.places(sorted(sealed)))
        picks = [c["setting"] for c in json.loads((B.OUT / f"results_{which}.json").read_text())["choices_by_fold"][name]]
        fixed = [max(picks, key=picks.count)]
        scores = {n: B.split_run(bench, n, development, sealed, settings=fixed if n == name else None)[0]
                  for n in (name, *B.SIMPLE)}
        result[which] = {"all": {n: B.summary(bench, s) for n, s in scores.items()},
                         "gain_over": {s: B.compare(bench, scores[name], scores[s]) for s in B.SIMPLE},
                         "strata": B.strata(bench, scores)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "holdout.json").write_text(json.dumps({"candidate": name, "commit": git("rev-parse", "HEAD"), **result}, indent=1))
    print(json.dumps({w: r["all"] for w, r in result.items()}, indent=1))


if __name__ == "__main__":
    main()
