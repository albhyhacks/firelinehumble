"""The experimental research mode: packaged replay, imported maps, fallback, and that it leaves the demo alone."""
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from fireline import importer, research, server


def ask(map_id, change=lambda g: g, step=2, h=3):
    given = change(research.example(map_id, step))
    return research.forecast(map_id, given["records"], given["issue_at"], h)


def without_weather(g):
    return {**g, "records": [r for r in g["records"] if r["kind"] != "weather"]}


def test_replay_uses_v0_then_falls_back_then_abstains():
    out = ask("replay:Mogadouro_20072021")
    assert out["tier"] == "V0" and out["experimental"] and out["expected_new_ha"] > 0 and out["burned_ha"] == 215
    assert "not reliable" in out["uncertainty"] and "behaviour, not accuracy" in out["warning"]
    assert ask("replay:Mogadouro_20072021", without_weather)["tier"] == "distance only"
    nothing = ask("replay:Mogadouro_20072021", lambda g: {**g, "records": []})
    assert nothing["tier"] == "abstain" and not any(nothing["chance_percent"]) and nothing["burned"] == []


def test_imported_map_and_users_own_weather():
    plain = ask("map:ooty", step=0)
    assert plain["tier"] == "distance only" and "weather lacks gust_ms, rain_30d_mm" in plain["reasons"]
    assert "accuracy here is unknown" in plain["warning"]

    def full(g):
        g["records"][1]["values"].update(gust_ms=8.0, rain_30d_mm=0.0)
        return g
    assert ask("map:ooty", full, step=0)["tier"] == "V0"


def test_a_changed_model_file_is_not_loaded(tmp_path, monkeypatch):
    given = research.example("replay:Mogadouro_20072021", 2)
    shutil.copytree(research.DIR, tmp_path / "research")
    (tmp_path / "research" / "v0.pkl").write_bytes(b"something else")
    monkeypatch.setattr(research, "DIR", tmp_path / "research")
    research.engine.cache_clear()
    try:
        out = research.forecast(given["map"], given["records"], given["issue_at"])
        assert out["tier"] == "abstain" and "checksum" in out["reasons"][0]
    finally:
        research.engine.cache_clear()


def test_bad_input_is_refused_and_the_demo_session_is_untouched():
    with TestClient(server.app) as web:
        before = web.get("/api/state").json()
        given = web.get("/api/research/example", params={"map": "replay:Mogadouro_20072021", "step": 1}).json()
        good = web.post("/api/research/forecast", json=given)
        assert good.status_code == 200 and good.json()["tier"] == "V0"
        for change in ({"map": "replay:../../ooty"}, {"records": [{"kind": "weather"}]}, {"issue_at": "noon"},
                       {"horizon_h": 2}):
            assert web.post("/api/research/forecast", json={**given, **change}).status_code in (400, 422), change
        bad = json.loads(json.dumps(given))
        bad["records"][0]["values"]["cells"] = [[1.5, 2]]
        assert web.post("/api/research/forecast", json=bad).status_code == 400
        assert web.get("/api/state").json() == before
        assert web.get("/research.html").status_code == 200


def test_research_ignition_inputs_are_the_day_before():
    made = research.ignition()
    if made is None:
        pytest.skip("model not built: python tools/p9.py")
    assert (made["weather_date"], made["valid_date"]) == ("2024-03-30", "2024-03-31")
    assert made["chance"].shape == (64, 64) and (made["chance"] > 0).all() and (made["chance"] < 1).all()


@pytest.mark.parametrize("k", range(1, 6))
def test_outsider_packages_go_from_import_to_forecast(k, tmp_path, monkeypatch):
    """Five outsider-style packages (not the organisers' data, which has not arrived)."""
    (tmp_path / "data").mkdir()
    importer.main([str(Path(__file__).parent / "messy" / str(k) / "import.yaml"), "--out", str(tmp_path / "data" / "theirs.npz")])
    monkeypatch.setattr(research, "ROOT", tmp_path)
    given = research.example("map:theirs")
    given["records"][1]["values"].update(gust_ms=9.0, days_since_rain=12.0, rain_30d_mm=3.0)
    out = research.forecast("map:theirs", given["records"], given["issue_at"])
    assert out["tier"] in ("V0", "distance only"), out["reasons"]
    assert out["expected_new_ha"] >= 0 and len(out["chance_percent"]) == 4096


def test_distance_inputs_at_serving_are_the_ones_it_was_trained_on():
    from tools import forecaster as F, progression as P
    fire = research.replay_fire(research.DIR / "fires" / "Mogadouro_20072021.npz")
    known = P.state(fire, 2)
    cells, far, near = P.candidates(fire, known, 1.0)
    x = P.features(fire, 1.0, cells, far, near, known, P.weather(fire, known["t"]))
    np.testing.assert_allclose(x[:, F.DISC], np.c_[np.log(far[cells]), np.zeros(cells.sum())], rtol=1e-6)


def test_state_comparison_is_labelled_experimental_and_leaves_the_demo_alone():
    with TestClient(server.app) as client:
        before = client.get("/api/state").json()["seed"]
        assert any(s["id"] == "sim:1000" for s in client.get("/api/research/state-sources").json())
        out = client.get("/api/research/state?source=sim:1000&step=30").json()
        assert out["experimental"] and out["simulated"] and [p["title"][:9] for p in out["panels"]] == ["Simulated", "Current e", "Experimen"]
        assert all(len(p[key]) == 4096 and 0 <= min(p[key]) and max(p[key]) <= 1 for p in out["panels"] for key in ("burning", "affected", "new60"))
        assert client.get("/api/research/state?source=sim:7&step=30").status_code == 400
        assert client.get("/api/research/state?source=sim:1000&step=31").status_code == 400
        assert client.get("/api/state").json()["seed"] == before
    assert "state.html" not in (research.ROOT / "web" / "index.html").read_text()
