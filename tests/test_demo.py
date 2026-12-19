import json

from fireline import CONFIG, demo


def test_the_saved_demo_fire_plays_the_same_again():
    saved = json.loads(demo.OUT.read_text())
    first = CONFIG["demo"]["scenarios"][0]
    assert saved["seed"] == first["seed"] < 100  # a development fire, never a test fire
    assert "chosen to show the difference" in first["note"] and "Not evidence" in saved["chosen"]
    assert demo.play() == saved["own_wind"]
    tried = saved["live_wind_changes"]
    assert tried["fireline_burned_less"] + tried["same"] + tried["fireline_burned_more"] == tried["tried"] == 64
