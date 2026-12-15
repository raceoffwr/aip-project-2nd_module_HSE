import json

from matplotlib.image import imread

from data_loader import COLUMNS, load_flight_data
from generate_demo import main as demo_main
from main import main


def test_demo_flight_to_report_and_plots(tmp_path, create_demo):
    csv_path = create_demo()
    points = load_flight_data(csv_path)
    assert list(points[0]) == list(COLUMNS)
    assert [point["time"] for point in points] == list(range(0, 61, 5))

    report = tmp_path / "report.json"
    speed = tmp_path / "speed.png"
    altitude = tmp_path / "altitude.png"
    assert main([
        str(csv_path), "--report", str(report), "--speed-plot", str(speed),
        "--altitude-plot", str(altitude),
    ]) == 0
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["metrics"]["max_speed_m_s"] == 12
    assert data["metrics"]["max_altitude_m"] == 35
    assert [
        (event["field"], event["end_time"], event["change"])
        for event in data["anomalies"]
    ] == [
        ("speed", 20, 8), ("speed", 25, -8),
        ("altitude", 40, 15), ("altitude", 45, -15),
    ]
    assert imread(speed).size > 0
    assert imread(altitude).size > 0


def test_demo_without_anomalies(tmp_path, create_demo):
    csv_path = create_demo("--no-anomalies")
    points = load_flight_data(csv_path)
    assert len(points) == 13
    for point in points:
        assert point["speed"] == 4
        assert point["altitude"] == 20

    report = tmp_path / "report.json"
    assert main([str(csv_path), "--report", str(report), "--no-plots"]) == 0
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["anomalies"] == []


def test_demo_keeps_existing_file(tmp_path, capsys):
    path = tmp_path / "flight.csv"
    path.write_bytes(b"original")
    assert demo_main([str(path)]) == 1
    assert "уже существует" in capsys.readouterr().err
    assert path.read_bytes() == b"original"


def test_demo_reports_write_error(tmp_path, capsys):
    file = tmp_path / "file"
    file.touch()
    assert demo_main([str(file / "flight.csv")]) == 1
    assert "Ошибка" in capsys.readouterr().err