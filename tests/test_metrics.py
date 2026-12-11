import json

import pytest

from metrics import (
    calculate_metrics,
    flight_distance,
    measurement_times,
    measurement_values,
)


def test_complete_flight(flight):
    metrics = calculate_metrics(flight)
    assert metrics == pytest.approx({
        "distance_m": 30,
        "duration_s": 18,
        "average_speed_m_s": 30 / 18,
        "max_speed_m_s": 9,
        "min_altitude_m": -5,
        "max_altitude_m": 10,
        "battery_used_pp": 12,
    })
    assert json.loads(json.dumps(metrics, allow_nan=False)) == metrics


def test_distance_sums_segments_even_when_flight_returns_to_start(flight):
    assert flight_distance(flight) == pytest.approx(12 + 15 + 3)


def test_vertical_flight(flight):
    start = flight[0]
    end = dict(start, altitude=8, time=104)
    result = calculate_metrics([start, end])
    assert result["distance_m"] == 10
    assert result["average_speed_m_s"] == 2.5


def test_hover_and_battery_increase(flight):
    start = dict(flight[0], battery=80)
    end = dict(start, time=105, battery=81.5)
    result = calculate_metrics([start, end])
    assert result["distance_m"] == result["average_speed_m_s"] == 0
    assert result["battery_used_pp"] == -1.5


def test_measurement_times_keep_original_seconds(flight):
    assert measurement_times(flight) == [100, 103, 112, 118]


def test_values_keep_order_and_allow_negative_altitudes(flight):
    assert measurement_values(flight, "altitude") == [-2, 10, -5, -2]


@pytest.mark.parametrize("function", [
    calculate_metrics, measurement_times, flight_distance,
])
@pytest.mark.parametrize("count", [0, 1])
def test_short_flight(flight, function, count):
    with pytest.raises(ValueError, match="два измерения"):
        function(flight[:count])


@pytest.mark.parametrize("time", [102, 103])
def test_unordered_time_inside_flight(flight, time):
    flight[2]["time"] = time
    with pytest.raises(ValueError, match="возрастать"):
        calculate_metrics(flight)


@pytest.mark.parametrize("field, value", [
    ("time", float("nan")),
    ("longitude", float("-inf")),
    ("altitude", None),
    ("speed", True),
    ("speed", -0.5),
    ("battery", 101),
    ("battery", -1),
    ("latitude", "4"),
])
def test_bad_value_reports_measurement(flight, field, value):
    flight[1][field] = value
    with pytest.raises(ValueError, match="Измерение 2"):
        calculate_metrics(flight)


def test_missing_coordinate(flight):
    del flight[2]["longitude"]
    with pytest.raises(ValueError, match="Измерение 3: нет поля longitude"):
        flight_distance(flight)


@pytest.mark.parametrize("first, last, message", [
    ({"altitude": -1e308}, {"altitude": 1e308}, "Длина пути"),
    ({"time": -1e308}, {"time": 1e308}, "Длительность"),
    ({"time": 0}, {"time": 1e-308, "longitude": 100}, "Средняя скорость"),
    ({}, {"longitude": 10**400}, "Измерение 2"),
])
def test_overflow_is_reported_before_json_export(flight, first, last, message):
    start = dict(flight[0], **first)
    end = dict(flight[1], **last)
    with pytest.raises(ValueError, match=message):
        calculate_metrics([start, end])
