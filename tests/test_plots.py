from pathlib import Path

import pytest

from plots import _flight_figure, save_plots


@pytest.mark.filterwarnings("error::RuntimeWarning")
@pytest.mark.parametrize("speeds, expected, label", [
    ([0, 4, 1], [0, 4, 1], "Скорость, м/с"),
    ([0, 1.79e308, 0], [0, 17.9, 0], "Скорость, м/с (×10³⁰⁷)"),
])
def test_speed_plot(tmp_path, speeds, expected, label):
    original = speeds.copy()
    figure = _flight_figure([20, 25, 40], speeds, "Скорость, м/с")
    figure.savefig(tmp_path / "speed.png")
    axes = figure.axes[0]
    line = axes.lines[0]
    assert list(line.get_xdata()) == [20, 25, 40]
    assert list(line.get_ydata()) == pytest.approx(expected)
    assert axes.get_xlabel() == "Время, с"
    assert axes.get_ylabel() == label
    assert speeds == original


@pytest.mark.filterwarnings("error::RuntimeWarning")
@pytest.mark.parametrize("heights, expected", [
    ([0, 1.79e308], [0, 17.9]),
    ([-1.79e308, 1.79e308], [-17.9, 17.9]),
    ([1.79e308, 1.79e308], [17.9, 17.9]),
])
def test_scaled_axes(tmp_path, heights, expected):
    figure = _flight_figure([0, 1.79e308], heights, "Высота, м")
    figure.savefig(tmp_path / "height.png")
    axes = figure.axes[0]
    assert axes.get_xlabel() == "Время, с (×10³⁰⁷)"
    assert axes.get_ylabel() == "Высота, м (×10³⁰⁷)"
    assert list(axes.lines[0].get_xdata()) == pytest.approx([0, 17.9])
    assert list(axes.lines[0].get_ydata()) == pytest.approx(expected)
    low, high = axes.get_ylim()
    assert low <= min(expected) <= max(expected) <= high


@pytest.mark.parametrize("values", [[0], []])
def test_mismatched_lengths(values):
    with pytest.raises(ValueError, match="одной длины"):
        _flight_figure([0, 10], values, "Высота, м")


@pytest.mark.parametrize("field, bad", [
    ("time", 103), ("speed", -1), ("altitude", float("inf")),
])
def test_bad_data(flight, tmp_path, field, bad):
    flight[2][field] = bad
    with pytest.raises(ValueError):
        save_plots(flight, tmp_path / "s.png", tmp_path / "a.png")
    assert list(tmp_path.iterdir()) == []


def test_same_file(flight, tmp_path):
    path = tmp_path / "report.png"
    path.write_bytes(b"original")
    with pytest.raises(ValueError, match="разные файлы"):
        save_plots(flight, path, path)
    assert path.read_bytes() == b"original"


@pytest.mark.parametrize("name, message", [
    (".", "файлом"),
    ("speed.png/altitude.png", "как папку"),
])
def test_invalid_paths(flight, tmp_path, name, message):
    speed = tmp_path / "speed.png"
    with pytest.raises(ValueError, match=message):
        save_plots(flight, speed, tmp_path / name)
    assert not speed.exists()


@pytest.mark.parametrize("old_speed", [b"speed", None])
def test_rollback(flight, tmp_path, monkeypatch, old_speed):
    speed = tmp_path / "speed.png"
    altitude = tmp_path / "altitude.png"
    if old_speed is not None:
        speed.write_bytes(old_speed)
    altitude.write_bytes(b"altitude")
    replace = Path.replace

    def fail_for_altitude(source, target):
        if target == altitude:
            raise OSError("Ошибка записи графика высоты")
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", fail_for_altitude)
    with pytest.raises(OSError, match="Ошибка записи"):
        save_plots(flight, speed, altitude)
    assert altitude.read_bytes() == b"altitude"
    if old_speed is None:
        assert not speed.exists()
    else:
        assert speed.read_bytes() == old_speed
