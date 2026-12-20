import re
import time
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from fireline import server
from fireline.policies import nearest
from fireline.server import Session
from fireline.world import World

WEB = Path(__file__).parent.parent / "web"


@pytest.fixture
def client():
    with TestClient(server.app) as c:
        yield c


def wait_for(socket, test, seconds=20):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        state = socket.receive_json()
        if test(state):
            return state
    raise AssertionError("no such update arrived")


def test_both_sides_play_the_same_fire_and_left_is_plain_nearest():
    s = Session(8)
    assert s.side("left")["ignition"] == s.side("right")["ignition"]
    while s.right.now < 720:
        s.tick()
    plain = World(s.snap, 8).run(nearest)
    np.testing.assert_array_equal(s.left.ignition, plain.ignition)
    assert s.left.now == s.right.now == 720


def test_right_side_plays_exactly_like_the_tested_planner():
    from fireline.planner import Planner
    s = Session(72)
    while s.right.now < 720:
        s.tick()
    np.testing.assert_array_equal(s.right.ignition, World(s.snap, 72).run(Planner()).ignition)


def test_state_never_shows_the_future():
    s = Session(8)
    for _ in range(5):
        s.tick()
    state = s.state()
    for side in ("left", "right"):
        assert max(state[side]["ignition"]) <= state["now"]


def test_updates_are_numbered_and_play_moves_time(client):
    with client.websocket_connect("/ws") as ws:
        first = ws.receive_json()
        client.post("/api/run", json={"playing": True, "speed": 20})
        states = [ws.receive_json() for _ in range(4)]
        assert [s["seq"] for s in states] == [first["seq"] + k for k in range(1, 5)]
        assert states[-1]["now"] > first["now"]
        client.post("/api/run", json={"playing": False})


def test_wind_change_while_playing_gives_a_new_plan_within_3_seconds(client):
    with client.websocket_connect("/ws") as ws:
        for seed in (21, 72, 8):
            client.post("/api/scenario", json={"seed": seed})
            client.post("/api/run", json={"playing": True, "speed": 4})
            for turn in range(2):
                state = wait_for(ws, lambda s: s["seed"] == seed and s["now"] >= 150 + 40 * turn)
                start = time.perf_counter()
                deg = (state["wind"]["from_deg"] + 120) % 360
                client.post("/api/wind", json={"from_deg": deg, "speed": 8})
                new = wait_for(ws, lambda s: abs(s["wind"]["from_deg"] - deg) <= 1)
                took = time.perf_counter() - start
                print(f"map {seed}: new plan {took:.2f} s after the wind change")
                assert new["decision"]["now"] == new["now"] and took < 3


def test_manual_mode_waits_then_approve_reject_edit(client):
    client.post("/api/run", json={"auto": False})
    for action in ("approve", "reject", "edit"):
        client.post("/api/scenario", json={"seed": 8})
        s = client.get("/api/state").json()
        assert s["pending"] and len(s["options"]) > 1
        client.post("/api/run", json={"playing": True})
        assert not client.get("/api/state").json()["playing"]
        choice = s["options"][1]["name"] if action == "edit" else None
        assert client.post("/api/plan", json={"action": action, "choice": choice}).status_code == 200
        after = client.get("/api/state").json()
        assert not after["pending"]
        want = {"approve": s["decision"]["choice"], "reject": "direct attack", "edit": choice}[action]
        assert after["decision"]["choice"] == want
        assert client.post("/api/plan", json={"action": "approve"}).status_code == 409


def test_bad_input_is_refused(client):
    assert client.post("/api/scenario", json={"seed": 1000}).status_code == 404
    assert client.post("/api/wind", json={"from_deg": 90, "speed": 900}).status_code == 422
    assert client.post("/api/run", json={"speed": 0}).status_code == 422


def test_results_show_saved_runs_with_losses(client):
    gate = client.get("/api/results").json()[0]
    p = gate["policies"]["planner"]
    worse = sum(f["planner"] > f["nearest"] for f in gate["each"])
    assert len(gate["each"]) == gate["fires"] == 65 and worse == p["losses"] > 0
    assert np.mean([f["planner"] for f in gate["each"]]) == pytest.approx(p["mean_ha"], abs=0.01)


def test_page_uses_nothing_from_the_network(client):
    assert client.get("/").status_code == 200
    for f in WEB.iterdir():
        links = re.findall(r"https?://[^\s\"')]+", f.read_text())
        assert all(link.startswith("http://www.w3.org/") for link in links), (f.name, links)


def test_risk_layers_and_waiting_crews():
    s = Session(72)
    state = s.state()
    assert len(state["new_fire"]) == len(state["right"]["vulnerable"]) == 4096
    assert max(state["new_fire"]) == 100
    assert all(v <= r for v, r in zip(state["right"]["vulnerable"], state["right"]["risk"]))
    while s.right.now < 720:
        s.tick()
    assert s.state()["posted"]


def test_imported_map_shows_its_warnings(client):
    found = [x for x in client.get("/api/scenarios").json() if x["seed"] < 0]
    assert any("example" in x["name"] for x in found)
    assert client.post("/api/scenario", json={"seed": found[0]["seed"]}).status_code == 200
    assert any("no land value data" in w for w in client.get("/api/map").json()["warnings"])
    client.post("/api/scenario", json={"seed": 8})
    assert client.get("/api/map").json()["warnings"] == []


def test_ignition_score_is_served(client):
    score = client.get("/api/ignition").json()
    assert "satellite" in score["labels"] and score["ooty"]["test_detections"] == 244


def test_browser_never_keeps_an_old_page(client):
    for path in ("/", "/app.js", "/style.css", "/relief.js", "/forest.js"):
        assert client.get(path).headers["cache-control"] == "no-cache", path


def test_waiting_cost_is_served_once_per_moment(client):
    a = client.get("/api/advice").json()
    assert [w["wait"] for w in a["waits"]] == [30, 60, 120] and a["now"] == 120
    start = time.perf_counter()
    assert client.get("/api/advice").json() == a
    assert time.perf_counter() - start < 0.2


def test_effort_and_real_fires_are_shown_good_or_bad(client):
    gate = client.get("/api/results").json()[0]
    assert [e["fires"] for e in gate["effort"]] == [64, 65, 65]
    assert gate["effort"][0]["planner"] == pytest.approx(303, abs=1)
    fires = client.get("/api/real_fires").json()
    assert {f["name"] for f in fires} == {"monchique_2018", "vila_real_2022"}
    assert all(len(f["maps"][0]["chance"]) == 4096 and "right_size" in f["maps"][0] for f in fires)


def test_every_listed_map_loads_and_ooty_has_its_terrain(client):
    maps = {x["seed"]: x["name"] for x in client.get("/api/scenarios").json() if x["seed"] < 0}
    assert len(maps) == 2  # model inputs in data/ are not maps
    for seed, name in maps.items():
        assert client.post("/api/scenario", json={"seed": seed}).status_code == 200, name
        assert bool(client.get("/api/map").json()["terrain"]) == ("ooty" in name)
    client.post("/api/scenario", json={"seed": 8})
