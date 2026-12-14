import pytest

import metrics


def test_complete_flight(flight):
    assert metrics.calculate_metrics(flight) == pytest.approx({
        "distance_m": 30,
        "duration_s": 18,
        "average_speed_m_s": 30 / 18,
        "max_speed_m_s": 9,
        "min_altitude_m": -5,
        "max_altitude_m": 10,
        "battery_used_pp": 12,
    })


def test_flight_measurements(flight):
    assert metrics.measurement_times(flight) == [100, 103, 112, 118]
    assert metrics.measurement_values(flight, "altitude") == [-2, 10, -5, -2]
    assert metrics.flight_distance(flight) == 12 + 15 + 3


def test_vertical_flight(flight):
    result = metrics.calculate_metrics(flight[:2])
    assert result["distance_m"] == 12
    assert result["average_speed_m_s"] == 4


def test_hover_and_battery_increase(flight):
    start = dict(flight[0], battery=80)
    end = dict(start, time=105, battery=81.5)
    result = metrics.calculate_metrics([start, end])
    assert result["distance_m"] == result["average_speed_m_s"] == 0
    assert result["battery_used_pp"] == -1.5


@pytest.mark.parametrize("function", [
    metrics.calculate_metrics,
    metrics.measurement_times,
    metrics.flight_distance,
])
@pytest.mark.parametrize("count", [0, 1])
def test_short_flight(flight, function, count):
    with pytest.raises(ValueError, match="два измерения"):
        function(flight[:count])


@pytest.mark.parametrize("time", [102, 103])
def test_unordered_time(flight, time):
    flight[2]["time"] = time
    with pytest.raises(ValueError, match="возрастать"):
        metrics.calculate_metrics(flight)


@pytest.mark.parametrize("field, value", [
    ("time", -1), ("time", float("nan")), ("altitude", None),
    ("speed", True), ("speed", -0.5), ("battery", 101), ("battery", -1),
    ("latitude", "4"), ("latitude", -91), ("latitude", 91),
    ("longitude", -181), ("longitude", 181),
    ("longitude", float("-inf")), ("longitude", 10**400),
])
def test_bad_value(flight, field, value):
    flight[1][field] = value
    with pytest.raises(ValueError, match="Измерение 2"):
        metrics.calculate_metrics(flight)


def test_missing_coordinate(flight):
    del flight[2]["longitude"]
    with pytest.raises(ValueError, match="Измерение 3: нет поля longitude"):
        metrics.flight_distance(flight)


@pytest.mark.parametrize("field, first, second, message", [
    ("altitude", -1e308, 1e308, "Длина пути"),
    ("time", 0, 1e-308, "Средняя скорость"),
])
def test_overflow(flight, field, first, second, message):
    flight[0][field] = first
    flight[1][field] = second
    with pytest.raises(ValueError, match=message):
        metrics.calculate_metrics(flight[:2])
