"""Создание демонстрационной записи полёта с выбросами или без них."""

import argparse
import csv
import sys
from math import degrees
from pathlib import Path

from data_loader import COLUMNS
from metrics import EARTH_RADIUS_M


def make_measurement(time, anomalies=True):
    """Формирует одно измерение для демонстрационного полёта.

    :param time: Время от начала полёта в секундах.
    :param anomalies: Добавлять ли сбои датчиков на 20-й и 40-й секундах.
    :returns: Время, широта, долгота, высота, скорость и заряд батареи.
    """
    latitude = 55.75 + degrees(4 * time / EARTH_RADIUS_M)
    speed = 4
    altitude = 20
    if anomalies and time == 20:
        speed = 12
    if anomalies and time == 40:
        altitude = 35
    battery = 100 - time / 10
    return [time, latitude, 37.61, altitude, speed, battery]


def generate_demo(path, anomalies=True):
    """Записывает минуту полёта с шагом в пять секунд.

    :param path: Путь к новому CSV-файлу (строка или Path).
    :param anomalies: Добавлять ли скачки скорости и высоты.
    :returns: None. Создаёт недостающие папки.
    :raises FileExistsError: Указанный файл уже существует.
    :raises OSError: Невозможно создать папку или записать файл.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for time in range(0, 61, 5):
            writer.writerow(make_measurement(time, anomalies))


def main(argv=None):
    """Создаёт демонстрационный CSV из консоли.

    :param argv: Аргументы без имени программы или None для запуска из консоли.
    :returns: 0 при успехе, 1 при ошибке записи.
    :raises SystemExit: Запрошена справка или не указан путь.
    """
    parser = argparse.ArgumentParser(description="Генератор данных о полёте")
    parser.add_argument("csv", help="Путь к новому CSV-файлу")
    parser.add_argument(
        "--no-anomalies", action="store_true",
        help="Создать полёт без скачков скорости и высоты",
    )
    args = parser.parse_args(argv)
    try:
        generate_demo(args.csv, anomalies=not args.no_anomalies)
    except FileExistsError as error:
        print(f"Ошибка: {error.filename} уже существует.", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Ошибка записи CSV: {error}", file=sys.stderr)
        return 1
    print(f"Создан файл: {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())