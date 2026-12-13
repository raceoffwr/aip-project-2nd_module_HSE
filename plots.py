"""Графики скорости и высоты по времени для отчёта о полёте."""

from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

from matplotlib.figure import Figure

from metrics import measurement_times, measurement_values


def _flight_figure(times, values, label):
    """Строит линейный график одного показателя.

    :param times: Время измерений в секундах.
    :param values: Значения показателя в том же порядке.
    :param label: Название и единица измерения вертикальной оси.
    :returns: Фигура Matplotlib с одним графиком.
    :raises ValueError: Длины рядов различаются или точек меньше двух.
    """
    if len(times) != len(values) or len(times) < 2:
        raise ValueError("Нужны ряды одной длины хотя бы из двух точек.")
    times, time_label = _scale_axis(times, "Время, с")
    values, label = _scale_axis(values, label)
    figure = Figure(figsize=(7, 4), layout="constrained")
    axes = figure.subplots()
    axes.plot(times, values, marker="o", markersize=3)
    axes.set_xlabel(time_label)
    axes.set_ylabel(label)
    axes.grid(True, alpha=0.3)
    return figure


def _scale_axis(values, label):
    """Оставляет запас для расчёта границ и делений оси в Matplotlib.

    :param values: Числа для одной оси графика.
    :param label: Подпись оси с единицей измерения.
    :returns: Значения для графика и подпись с учётом масштаба.
    """
    if any(abs(value) >= 1e307 for value in values):
        return [value / 1e307 for value in values], label + " (×10³⁰⁷)"
    return values, label


def _check_paths(speed, altitude):
    """Проверяет, что у графиков разные выходные файлы.

    :param speed: Путь для графика скорости.
    :param altitude: Путь для графика высоты.
    :returns: None.
    :raises ValueError: Пути ведут к одному файлу.
    """
    if speed == altitude or (
        speed.exists() and altitude.exists() and speed.samefile(altitude)
    ):
        raise ValueError("Для двух графиков нужны разные файлы.")


def save_plots(points, speed_path, altitude_path):
    """Сохраняет графики скорости и высоты по времени в PNG.

    :param points: Измерения с полями time (с), speed (м/с) и altitude (м).
    :param speed_path: Выходной файл графика скорости (строка или Path).
    :param altitude_path: Выходной файл графика высоты (строка или Path).
    :returns: None. Недостающие папки создаются при сохранении.
    :raises ValueError: Некорректные измерения или конфликт выходных путей.
    :raises OSError: Ошибка создания папки или записи файла.
    """
    times = measurement_times(points)
    speeds = measurement_values(points, "speed")
    heights = measurement_values(points, "altitude")
    speed_path = Path(speed_path).resolve()
    altitude_path = Path(altitude_path).resolve()
    _check_paths(speed_path, altitude_path)
    for path in (speed_path, altitude_path):
        if path.exists() and not path.is_file():
            raise ValueError(f"Путь для графика должен быть файлом: {path}")
    if (speed_path in altitude_path.parents
            or altitude_path in speed_path.parents):
        raise ValueError("Имя файла нельзя использовать как папку.")
    speed_path.parent.mkdir(parents=True, exist_ok=True)
    altitude_path.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=speed_path.parent) as speed_dir, \
            TemporaryDirectory(dir=altitude_path.parent) as altitude_dir:
        new_speed = Path(speed_dir) / "speed.png"
        new_altitude = Path(altitude_dir) / "altitude.png"
        _flight_figure(times, speeds, "Скорость, м/с").savefig(new_speed)
        _flight_figure(times, heights, "Высота, м").savefig(new_altitude)

        # Если вторая замена не удастся, восстановим прежнюю пару графиков.
        backup = Path(speed_dir) / "previous.png"
        if speed_path.exists():
            copy2(speed_path, backup)
        new_speed.replace(speed_path)
        try:
            _check_paths(speed_path, altitude_path)
            new_altitude.replace(altitude_path)
        except (OSError, ValueError):
            if backup.exists():
                backup.replace(speed_path)
            else:
                speed_path.unlink()
            raise
