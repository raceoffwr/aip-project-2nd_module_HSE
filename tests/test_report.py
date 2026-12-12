"""Проверки поиска скачков, отчёта и запуска программы."""

import json
from pathlib import Path

import pytest

from data_loader import load_flight_data
from main import main
from report import build_report, find_anomalies, print_report, save_report


CSV = Path("examples/flight.csv")
POINTS = [
    {"time": 1, "speed": 1.0, "altitude": 20},
    {"time": 4, "speed": 1.1, "altitude": 18},
    {"time": 5, "speed": 0, "altitude": 22},
]


def test_two_changes_in_one_interval():
    events = find_anomalies(POINTS, 0.1, 2)
    assert events == [
        {"field": "speed", "start_time": 4, "end_time": 5,
         "before": 1.1, "after": 0, "change": -1.1},
        {"field": "altitude", "start_time": 4, "end_time": 5,
         "before": 18, "after": 22, "change": 4},
    ]


def test_equal_to_threshold_is_allowed():
    assert find_anomalies(POINTS, 1.1, 4) == []


@pytest.mark.parametrize("limit", [-1, float("nan"), float("inf"), None])
def test_bad_limit(limit):
    with pytest.raises(ValueError, match="speed"):
        find_anomalies(POINTS, limit, 2)
    with pytest.raises(ValueError, match="altitude"):
        find_anomalies(POINTS, 2, limit)


def test_report_without_anomalies(capsys):
    report = build_report(load_flight_data(CSV), 5, 10)
    assert report["metrics"]["max_speed_m_s"] == 4
    assert report["anomalies"] == []
    print_report(report)
    assert "Обнаружено аномалий: 0" in capsys.readouterr().out


def test_short_flight():
    with pytest.raises(ValueError):
        build_report([], 5, 10)


def test_save_report(tmp_path):
    report = build_report(load_flight_data(CSV), 2, 1)
    path = tmp_path / "итоги" / "полёт.json"
    save_report(report, path)
    assert json.loads(path.read_text(encoding="utf-8")) == report
    with pytest.raises(OSError):
        save_report(report, tmp_path)


def test_console_and_json(tmp_path, capsys):
    path = tmp_path / "report.json"
    args = [str(CSV), "--report", str(path), "--no-plots",
            "--speed-threshold", "2", "--altitude-threshold", "1"]
    assert main(args) == 0
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["thresholds"] == {"speed": 2, "altitude": 1}
    assert len(report["anomalies"]) == 3
    output = capsys.readouterr().out
    assert "Обнаружено аномалий: 3" in output
    assert "Скорость: 0.0 → 2.5 м/с" in output
    assert "Высота: 2.0 → 3.5 м" in output


def test_output_conflict(tmp_path, capsys):
    path = tmp_path / "flight.csv"
    original = CSV.read_bytes()
    path.write_bytes(original)
    assert main([str(path), "--report", str(path)]) == 1
    assert "разные файлы" in capsys.readouterr().err
    assert path.read_bytes() == original


def test_invalid_csv(tmp_path, capsys):
    path = tmp_path / "report.json"
    assert main(["examples/bad_time.csv", "--report", str(path)]) == 1
    assert "Ошибка" in capsys.readouterr().err
    assert not path.exists()
