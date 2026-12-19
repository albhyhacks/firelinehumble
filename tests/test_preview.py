import struct

from fireline.preview import main


def test_preview_writes_a_png(tmp_path):
    out = tmp_path / "fire.png"
    main(["--seed", "1", "--out", str(out)])
    data = out.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert width > 2 * height * 0.9 and height >= 512
