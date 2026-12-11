import json
from pathlib import Path

import pytest
from matplotlib.image import imread

from data_loader import load_flight_data
from metrics import calculate_metrics, flight_distance
from plots import save_plots


def test_csv_to_metrics_and_png(tmp_path):
    csv_file = tmp_path / "flight.csv"
    csv_file.write_text(
        "time,latitude,longitude,altitude,speed,battery\n"
        "5,55,37,2,0,85\n"
        "8,55,37,14,4,83\n"
        "14,55,37,2,2,82\n",
        encoding="utf-8",
    )
    points = load_flight_data(csv_file)
    result = calculate_metrics(points)
    assert json.loads(json.dumps(result, allow_nan=False)) == pytest.approx({
        "distance_m": 24, "duration_s": 9, "average_speed_m_s": 24 / 9,
        "max_speed_m_s": 4, "min_altitude_m": 2, "max_altitude_m": 14,
        "battery_used_pp": 3,
    })
    speed = tmp_path / "speed.png"
    altitude = tmp_path / "altitude.png"
    save_plots(points, speed, altitude)
    assert imread(speed).size > 0
    assert imread(altitude).size > 0


@pytest.mark.parametrize("latitude, lon1, lon2, metres", [
    (0, 0, 0.001, 111.195),
    (60, 0, 0.001, 55.597),
    (0, 179.999, -179.999, 222.390),
])
def test_longitude_in_degrees(latitude, lon1, lon2, metres):
    start = dict(latitude=latitude, longitude=lon1, altitude=0)
    end = dict(start, longitude=lon2, altitude=10)
    expected_distance = (metres**2 + 10**2) ** 0.5
    assert flight_distance([start, end]) == pytest.approx(
        expected_distance, abs=0.01,
    )


def test_change_of_latitude():
    start = dict(latitude=55, longitude=37, altitude=0)
    end = dict(start, latitude=55.001)
    assert flight_distance([start, end]) == pytest.approx(111.195, abs=0.01)


@pytest.mark.parametrize("field, bad", [("latitude", 91), ("longitude", 181)])
def test_bad_geographic_coordinate(field, bad):
    start = dict(latitude=55, longitude=37, altitude=0)
    end = dict(start)
    end[field] = bad
    with pytest.raises(ValueError, match="Измерение 2"):
        flight_distance([start, end])


def test_example_distance_matches_recorded_speeds():
    """Время, координаты и показания скорости согласованы в учебном примере."""
    path = Path(__file__).resolve().parents[1] / "examples" / "flight.csv"
    points = load_flight_data(path)
    for start, end in zip(points, points[1:]):
        seconds = end["time"] - start["time"]
        mean_speed = (start["speed"] + end["speed"]) / 2
        distance = flight_distance([start, end])
        assert mean_speed * seconds == pytest.approx(distance, abs=0.1)
