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
        "min_altitude_m": -2,
        "max_altitude_m": 10,
        "battery_used_pp": 12,
    })
    assert json.loads(json.dumps(metrics, allow_nan=False)) == metrics


def test_distance_sums_segments_even_when_flight_returns_to_start(flight):
    assert flight_distance(flight) == pytest.approx(13 + 12 + 5)


def test_vertical_flight(flight):
    start = flight[0]
    end = dict(start, altitude_m=8, time_s=104)
    result = calculate_metrics([start, end])
    assert result["distance_m"] == 10
    assert result["average_speed_m_s"] == 2.5


def test_hover_and_battery_increase(flight):
    start = dict(flight[0], battery_pct=80)
    end = dict(start, time_s=105, battery_pct=81.5)
    result = calculate_metrics([start, end])
    assert result["distance_m"] == result["average_speed_m_s"] == 0
    assert result["battery_used_pp"] == -1.5


def test_measurement_times_keep_original_seconds(flight):
    assert measurement_times(flight) == [100, 103, 112, 118]


def test_values_keep_order_and_allow_negative_altitudes(flight):
    assert measurement_values(flight, "altitude_m") == [-2, 10, -2, -2]


@pytest.mark.parametrize("function", [
    calculate_metrics, measurement_times, flight_distance,
])
@pytest.mark.parametrize("count", [0, 1])
def test_short_flight(flight, function, count):
    with pytest.raises(ValueError, match="два измерения"):
        function(flight[:count])


@pytest.mark.parametrize("time", [102, 103])
def test_unordered_time_inside_flight(flight, time):
    flight[2]["time_s"] = time
    with pytest.raises(ValueError, match="возрастать"):
        calculate_metrics(flight)


@pytest.mark.parametrize("field, value", [
    ("time_s", float("nan")),
    ("x_m", float("-inf")),
    ("altitude_m", None),
    ("speed_m_s", True),
    ("speed_m_s", -0.5),
    ("battery_pct", 101),
    ("battery_pct", -1),
    ("y_m", "4"),
])
def test_bad_value_reports_measurement(flight, field, value):
    flight[1][field] = value
    with pytest.raises(ValueError, match="Измерение 2"):
        calculate_metrics(flight)


def test_missing_coordinate(flight):
    del flight[2]["x_m"]
    with pytest.raises(ValueError, match="Измерение 3: нет поля x_m"):
        flight_distance(flight)


@pytest.mark.parametrize("first, last, message", [
    ({"x_m": -1e308}, {"x_m": 1e308}, "Длина пути"),
    ({"time_s": -1e308}, {"time_s": 1e308}, "Длительность"),
    ({"time_s": 0}, {"time_s": 1e-308, "x_m": 100}, "Средняя скорость"),
    ({}, {"x_m": 10**400}, "Измерение 2"),
])
def test_overflow_is_reported_before_json_export(flight, first, last, message):
    start = dict(flight[0], **first)
    end = dict(flight[1], **last)
    with pytest.raises(ValueError, match=message):
        calculate_metrics([start, end])
