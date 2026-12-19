from fireline import CONFIG


def test_config_has_every_fuel_class():
    assert sorted(CONFIG["fuels"]) == [0, 1, 2, 3, 4, 5]
    assert CONFIG["grid"] == {"size": 64, "cell_m": 100.0, "step_min": 10}
