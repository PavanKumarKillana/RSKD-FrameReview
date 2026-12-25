import subprocess
from pathlib import Path
import pytest
from backend import media, config


@pytest.mark.parametrize("name,count", [("cfr",360),("vfr",145)])
def test_index_and_presentation_gaps(name,count):
    info = media.inspect(config.SAMPLES / f"{name}.mp4")
    assert len(info["pts"]) == count
    assert info["timestamps"][0] == 0
    gaps = {round(b-a, 5) for a,b in zip(info["timestamps"], info["timestamps"][1:])}
    assert len(gaps) > 1 if name == "vfr" else max(gaps)-min(gaps) < .00002


def test_invalid_media(tmp_path):
    path = tmp_path / "bad.mp4"
    path.write_bytes(b"not a video")
    with pytest.raises((ValueError, subprocess.SubprocessError)):
        media.inspect(path)

