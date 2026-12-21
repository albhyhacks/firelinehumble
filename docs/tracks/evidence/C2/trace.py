"""C2 and C3: play the demo fire and write down every score behind every decision.

PYTHONPATH=<a source tree> python trace.py out.json     the tree may be this one or an exported old commit
"""
import hashlib
import json
import sys

import numpy as np

from fireline import demo
from fireline import planner as P

decisions, original = [], P.Planner.decide


def decide(self, obs):
    had_plan, queues = self.planned_at is not None, self.queues
    switched = original(self, obs)
    f, options, best, seeds = self._last
    value = obs.snap.value / obs.snap.value.mean()
    weight = (1 - P.P["value_weight"] + P.P["value_weight"] * value).ravel() * (f.lit == np.inf)
    cost = lambda lit, cut: weight[lit < np.inf].sum() + P.P["cut_cost"] * ((cut < np.inf) & (f.cut == np.inf)).sum()
    present = P.DIRECT if queues is None else "present line"
    score = {}
    for name in self.options:
        cells = options[name] or [[] for _ in obs.units]
        flat = [[r * P.N + c for r, c in q] for q in cells]
        score[name] = float(np.mean([cost(*f.play(s, flat, keep_targets=name in (P.DIRECT, "present line"))[:2]) for s in seeds]))
    order = sorted(score, key=score.get)
    margin = 1 - score[order[0]] / score[present] if had_plan and present in score and score[present] else None
    seen = hashlib.sha256(np.ascontiguousarray(obs.ignition).tobytes() + np.ascontiguousarray(obs.cut_time).tobytes()).hexdigest()[:16]
    decisions.append({"now": obs.now, "observed_state": seen, "chosen": self.name, "switched": switched, "present": present,
                      "gain_of_best_over_present": margin, "scores": {n: round(score[n], 6) for n in order[:4]}})
    return switched


P.Planner.decide = decide
result = demo.play()
out = {"nearest_ha": result["nearest_ha"], "fireline_ha": result["fireline_ha"], "contained_at": result["fireline_contained_at"],
       "result_sha256": hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest(),
       "switch_gain_needed": P.P["switch_gain"], "calls": [(c["minute"], c["call"]) for c in result["calls"]], "decisions": decisions}
out["trace_sha256"] = hashlib.sha256(json.dumps(decisions, sort_keys=True).encode()).hexdigest()
open(sys.argv[1], "w").write(json.dumps(out, indent=1))
print(out["fireline_ha"], out["contained_at"], out["result_sha256"][:16], out["trace_sha256"][:16])
