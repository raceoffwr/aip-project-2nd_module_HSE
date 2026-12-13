"""Создание демонстрационной записи полёта с двумя выбросами."""

import argparse
import csv
import sys
from math import degrees
from pathlib import Path

from data_loader import COLUMNS
from metrics import EARTH_RADIUS_M


def generate_demo(path):
    """Записывает минуту полёта с шагом в пять секунд.

    :param path: Путь к новому CSV-файлу (строка или Path).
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
            # Движение на север со скоростью 4 м/с, два сбоя датчиков.
            latitude = 55.75 + degrees(4 * time / EARTH_RADIUS_M)
            speed = 12 if time == 20 else 4
            altitude = 35 if time == 40 else 20
            battery = 100 - time / 10
            writer.writerow([time, latitude, 37.61, altitude, speed, battery])


def main(argv=None):
    """Создаёт демонстрационный CSV из консоли.

    :param argv: Аргументы без имени программы или None для запуска из консоли.
    :returns: 0 при успехе, 1 при ошибке записи.
    :raises SystemExit: Запрошена справка или не указан путь.
    """
    parser = argparse.ArgumentParser(description="Генератор данных о полёте")
    parser.add_argument("csv", help="Путь к новому CSV-файлу")
    args = parser.parse_args(argv)
    try:
        generate_demo(args.csv)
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
