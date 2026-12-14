from pathlib import Path

import pytest
from matplotlib.image import imread

from data_loader import load_flight_data
from metrics import calculate_metrics, flight_distance
from plots import save_plots


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "flight.csv"


def test_csv_to_metrics_and_png(tmp_path, monkeypatch):
    points = load_flight_data(EXAMPLE)
    assert calculate_metrics(points) == pytest.approx({
        "distance_m": 417.54, "duration_s": 166.52,
        "average_speed_m_s": 2.51, "max_speed_m_s": 4,
        "min_altitude_m": 1.5, "max_altitude_m": 5, "battery_used_pp": 1.6,
    }, abs=0.005)

    monkeypatch.chdir(tmp_path)
    speed = Path("скорость.png")
    altitude = Path("графики/высота.png")
    speed.write_bytes(b"old speed")
    save_plots(points, str(speed), altitude)
    for path in (speed, altitude):
        assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        pixels = imread(path)
        assert pixels.ndim == 3
        assert pixels.min() < pixels.max()
    assert speed.read_bytes() != altitude.read_bytes()


@pytest.mark.parametrize("lat1, lon1, lat2, lon2, metres", [
    (0, 0, 0, 0.001, 111.195),
    (60, 0, 60, 0.001, 55.597),
    (0, 179.999, 0, -179.999, 222.390),
    (55, 37, 55.001, 37, 111.195),
])
def test_geographic_distance(lat1, lon1, lat2, lon2, metres):
    start = dict(latitude=lat1, longitude=lon1, altitude=0)
    end = dict(latitude=lat2, longitude=lon2, altitude=10)
    expected = (metres**2 + 10**2) ** 0.5
    assert flight_distance([start, end]) == pytest.approx(expected, abs=0.01)


def test_example_distance_matches_recorded_speeds():
    points = load_flight_data(EXAMPLE)
    for start, end in zip(points, points[1:]):
        seconds = end["time"] - start["time"]
        mean_speed = (start["speed"] + end["speed"]) / 2
        distance = flight_distance([start, end])
        assert mean_speed * seconds == pytest.approx(distance, abs=0.1)
