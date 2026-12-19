import json
from dataclasses import replace

import numpy as np
import pytest

from conftest import flat
from fireline.snapshot import SnapshotError, load, save, wind_by_step


def test_round_trip(tmp_path):
    a = replace(flat(wind=(3.0, -1.0)), about="Who to credit", weather={"temp_c": 30.0, "humidity": 25.0, "dry_days": 9, "height_m": 1300.0})
    save(a, tmp_path / "m.npz")
    b = load(tmp_path / "m.npz")
    for name in ("elevation", "fuel", "density", "moisture", "blocked", "value",
                 "wind_time", "wind_uv", "ignition"):
        np.testing.assert_array_equal(getattr(a, name), getattr(b, name))
    assert (a.units, a.labels, a.weather, a.about) == (b.units, b.labels, b.weather, b.about)


def bad(name, value, at=(3, 4)):
    arr = getattr(flat(), name).astype(float)
    arr[at] = value
    return {name: arr}


@pytest.mark.parametrize("change, message", [
    ({"elevation": np.zeros((64, 63))}, "elevation.*shape"),
    (bad("moisture", 12.0), "moisture.*range"),        # percent instead of fraction
    (bad("density", -0.1), "density.*range"),
    (bad("elevation", np.nan), "elevation.*finite"),
    (bad("fuel", 9), "fuel"),
    (bad("fuel", 1.5), "fuel"),
    ({"wind_time": np.array([0.0, 60.0, 30.0]), "wind_uv": np.zeros((3, 2))}, "wind_time.*increas"),
    ({"wind_time": np.array([10.0])}, "wind_time.*0"),
    ({"wind_uv": np.full((1, 2), 99.0)}, "wind"),
    ({"ignition": np.array([[70, 2]])}, "ignition"),
    ({"ignition": np.zeros((0, 2), int)}, "ignition"),
    ({"units": [{"id": "a", "row": 64, "col": 1}]}, "units"),
    ({"units": [{"id": "a"}]}, "units"),
    ({"labels": {}}, "label"),
])
def test_bad_data_is_rejected_with_a_clear_message(change, message):
    with pytest.raises(SnapshotError, match=message):
        replace(flat(), **change)


def test_unburnable_ignition_rejected():
    blocked = np.zeros((64, 64), bool)
    blocked[32, 32] = True
    with pytest.raises(SnapshotError, match="ignition"):
        replace(flat(), blocked=blocked)


def test_bad_files_are_rejected(tmp_path):
    p = tmp_path / "m.npz"
    with pytest.raises(SnapshotError, match="m.npz"):
        load(p)
    save(flat(), p)
    meta = json.loads(p.with_suffix(".json").read_text())
    meta["measures"]["moisture"] = "percent"
    p.with_suffix(".json").write_text(json.dumps(meta))
    with pytest.raises(SnapshotError, match="moisture"):
        load(p)
    p.write_bytes(b"junk")
    with pytest.raises(SnapshotError, match="m.npz"):
        load(p)


def test_wind_is_held_between_readings():
    s = replace(flat(), wind_time=np.array([0.0, 25.0]), wind_uv=np.array([[1.0, 0], [2.0, 0]]))
    assert wind_by_step(s, 50)[:, 0].tolist() == [1, 1, 1, 2, 2]
