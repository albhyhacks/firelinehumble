"""Front velocity against the distance model on the v4 state (PROTOCOL_STATE.md addendum). Seeds 2000-2039, once."""
import json

from tools import ps1
from tools import synthetic_fires as S
from tools.state_eval import OUT, interval, one


def main():
    if (OUT / "front.json").exists():
        raise SystemExit("seeds already used: evidence/STATE/front.json is kept")
    model = ps1.distance_model()
    rows = [one(S.make(seed), model)["v4"] for seed in range(2000, 2040)]
    result = {"seeds": [2000, 2039], "simulated": True}
    for h in ("30", "60"):
        result[f"{h}_minutes"] = {"distance_skill": round(sum(r[f"distance{h}"]["skill"] for r in rows) / len(rows), 4),
                                  "carry_skill": round(sum(r[f"carry{h}"]["skill"] for r in rows) / len(rows), 4),
                                  "carry_expected_over_true": round(sum(r[f"carry{h}"]["expected_over_true"] for r in rows) / len(rows), 3),
                                  "gain_mean_low_high": interval([r[f"carry{h}"]["skill"] - r[f"distance{h}"]["skill"] for r in rows])}
    result["passes"] = all(result[f"{h}_minutes"]["gain_mean_low_high"][1] > 0 for h in ("30", "60"))
    (OUT / "front.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
