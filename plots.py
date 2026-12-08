"""Графики скорости и высоты по времени для отчёта о полёте."""

from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

from matplotlib.figure import Figure

from metrics import measurement_times, measurement_values


def _flight_figure(times, values, label):
    """Строит линейный график одного показателя.

    Args:
        times: Время измерений в секундах.
        values: Значения показателя в том же порядке.
        label: Подпись вертикальной оси с единицей измерения.

    Returns:
        Фигура Matplotlib с одним графиком.

    Raises:
        ValueError: Длины рядов различаются или измерений меньше двух.
    """
    if len(times) != len(values) or len(times) < 2:
        raise ValueError("Нужны ряды одной длины хотя бы из двух точек.")
    figure = Figure(figsize=(7, 4), layout="constrained")
    axes = figure.subplots()
    axes.plot(times, values, marker="o", markersize=3)
    axes.set_xlabel("Время, с")
    axes.set_ylabel(label)
    axes.grid(True, alpha=0.3)
    return figure


def _same_file(first, second):
    """Проверяет, указывают ли пути на один файл.

    Args:
        first: Первый абсолютный путь (Path).
        second: Второй абсолютный путь (Path).

    Returns:
        True для совпадающих путей или ссылок на один существующий файл.
    """
    if first == second:
        return True
    return first.exists() and second.exists() and first.samefile(second)


def save_plots(points, speed_path, altitude_path):
    """Сохраняет графики в PNG, создавая нужные каталоги.

    Args:
        points: Список измерений с полями time (с), speed (м/с)
            и altitude (м) по возрастанию времени.
        speed_path: Имя выходного файла графика скорости (строка или Path).
        altitude_path: Имя выходного файла графика высоты (строка или Path).

    Returns:
        None. Оба изображения сохраняются по указанным путям.

    Raises:
        ValueError: Некорректные измерения или конфликт выходных путей.
        OSError: Каталог или файл не удалось создать или записать.
    """
    times = measurement_times(points)
    speeds = measurement_values(points, "speed")
    heights = measurement_values(points, "altitude")
    speed_path = Path(speed_path).resolve()
    altitude_path = Path(altitude_path).resolve()
    if _same_file(speed_path, altitude_path):
        raise ValueError("Для двух графиков нужны разные файлы.")
    paths = (speed_path, altitude_path)
    for path, other in (paths, paths[::-1]):
        if path.exists() and not path.is_file():
            raise ValueError(f"Путь для графика должен быть файлом: {path}")
        if path in other.parents:
            raise ValueError("Имя файла нельзя использовать как папку.")
    speed_path.parent.mkdir(parents=True, exist_ok=True)
    altitude_path.parent.mkdir(parents=True, exist_ok=True)

    speed = _flight_figure(times, speeds, "Скорость, м/с")
    altitude = _flight_figure(times, heights, "Высота, м")
    with TemporaryDirectory(dir=speed_path.parent) as speed_dir, \
            TemporaryDirectory(dir=altitude_path.parent) as altitude_dir:
        new_speed = Path(speed_dir) / "speed.png"
        new_altitude = Path(altitude_dir) / "altitude.png"
        speed.savefig(new_speed, format="png")
        altitude.savefig(new_altitude, format="png")

        # Если вторая замена не удастся, восстановим прежнюю пару графиков.
        backup = Path(speed_dir) / "previous.png"
        if speed_path.exists():
            copy2(speed_path, backup)
        new_speed.replace(speed_path)
        try:
            if _same_file(speed_path, altitude_path):
                raise ValueError("Для двух графиков нужны разные файлы.")
            new_altitude.replace(altitude_path)
        except (OSError, ValueError):
            if backup.exists():
                backup.replace(speed_path)
            else:
                speed_path.unlink()
            raise
