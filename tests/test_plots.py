from pathlib import Path

import pytest
from matplotlib.image import imread

from plots import _flight_figure, save_plots


def test_plot_preserves_measurements_and_axis_units():
    figure = _flight_figure([20, 25, 40], [0, 4, 1], "Скорость, м/с")
    axes = figure.axes[0]
    line = axes.lines[0]
    assert list(line.get_xdata()) == [20, 25, 40]
    assert list(line.get_ydata()) == [0, 4, 1]
    assert axes.get_xlabel() == "Время, с"
    assert axes.get_ylabel() == "Скорость, м/с"


@pytest.mark.parametrize("values", [[0], []])
def test_plot_needs_matching_series(values):
    with pytest.raises(ValueError, match="одной длины"):
        _flight_figure([0, 10], values, "Высота, м")


def test_save_pngs_in_selected_folders(flight, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    speed = Path("результаты/скорость.png")
    altitude = Path("высота/график.png")
    speed.parent.mkdir()
    speed.write_bytes(b"old speed")
    save_plots(flight, str(speed), altitude)
    for path in (speed, altitude):
        assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        pixels = imread(path)
        assert pixels.ndim == 3
        assert pixels.min() < pixels.max()
    assert speed.read_bytes() != altitude.read_bytes()


@pytest.mark.parametrize("field, value", [
    ("time", 103), ("speed", -1), ("altitude", float("inf")),
])
def test_bad_measurement_creates_no_files(flight, tmp_path, field, value):
    flight[2][field] = value
    with pytest.raises(ValueError):
        save_plots(flight, tmp_path / "s.png", tmp_path / "a.png")
    assert list(tmp_path.iterdir()) == []


def test_same_destination_keeps_existing_content(flight, tmp_path):
    path = tmp_path / "report.png"
    path.write_bytes(b"previous output")
    with pytest.raises(ValueError, match="разные файлы"):
        save_plots(flight, path, path)
    assert path.read_bytes() == b"previous output"


def test_rejects_directory_or_nested_filename(flight, tmp_path):
    speed = tmp_path / "speed.png"
    with pytest.raises(ValueError, match="файлом"):
        save_plots(flight, speed, tmp_path / ".")
    with pytest.raises(ValueError, match="как папку"):
        save_plots(flight, speed, speed / "altitude.png")
    assert not speed.exists()


@pytest.mark.parametrize("previous_speed", [True, False])
def test_second_save_failure_restores_old_pair(
    flight, tmp_path, monkeypatch, previous_speed,
):
    speed = tmp_path / "speed.png"
    altitude = tmp_path / "altitude.png"
    if previous_speed:
        speed.write_bytes(b"previous speed")
    altitude.write_bytes(b"previous altitude")
    replace = Path.replace

    def fail_for_altitude(source, target):
        if target == altitude:
            raise OSError("Ошибка записи графика высоты")
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", fail_for_altitude)
    with pytest.raises(OSError, match="Ошибка записи"):
        save_plots(flight, speed, altitude)
    assert altitude.read_bytes() == b"previous altitude"
    if previous_speed:
        assert speed.read_bytes() == b"previous speed"
    else:
        assert not speed.exists()


@pytest.mark.filterwarnings("error::RuntimeWarning")
@pytest.mark.parametrize("values", [
    [0, 1.79e308], [-1.79e308, 1.79e308], [1.79e308, 1.79e308],
])
def test_extreme_values_fit_on_both_axes(values, tmp_path):
    times = [0, 1.79e308]
    figure = _flight_figure(times, values, "Высота, м")
    figure.savefig(tmp_path / "plot.png")
    axes = figure.axes[0]
    line = axes.lines[0]
    assert axes.get_xlabel() == "Время, с (×10³⁰⁷)"
    assert axes.get_ylabel() == "Высота, м (×10³⁰⁷)"
    assert list(line.get_xdata()) == pytest.approx([0, 17.9])
    assert list(line.get_ydata()) == pytest.approx([v / 1e307 for v in values])
    low, high = axes.get_ylim()
    assert low <= min(values) / 1e307 <= max(values) / 1e307 <= high


@pytest.mark.filterwarnings("error::RuntimeWarning")
def test_extreme_speed_keeps_original_time_and_data(tmp_path):
    speeds = [0, 1.79e308]
    figure = _flight_figure([0, 10], speeds, "Скорость, м/с")
    figure.savefig(tmp_path / "speed.png")
    axes = figure.axes[0]
    assert axes.get_xlabel() == "Время, с"
    assert axes.get_ylabel() == "Скорость, м/с (×10³⁰⁷)"
    assert list(axes.lines[0].get_xdata()) == [0, 10]
    assert list(axes.lines[0].get_ydata()) == pytest.approx([0, 17.9])
    assert speeds == [0, 1.79e308]
