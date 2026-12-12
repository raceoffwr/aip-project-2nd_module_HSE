"""Запуск анализа полёта из консоли."""

import argparse
import sys
from itertools import combinations
from pathlib import Path

from data_loader import FlightDataError, load_flight_data
from report import build_report, print_report, save_report


def parse_args(argv=None):
    """Читает параметры командной строки.

    :param argv: Аргументы без имени программы или None для чтения из консоли.
    :returns: Путь csv, пути report, speed_plot и altitude_plot, пороги
        speed_threshold и altitude_threshold и флаг no_plots.
    :raises SystemExit: Запрошена справка или неверно указаны аргументы.
    """
    parser = argparse.ArgumentParser(
        description="Анализ полёта по CSV",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("csv", type=Path, help="Файл измерений")
    parser.add_argument(
        "--report", type=Path, default="results/report.json",
        help="Отчёт JSON",
    )
    parser.add_argument(
        "--speed-threshold", type=float, default=5,
        help="Допустимое изменение скорости, м/с",
    )
    parser.add_argument(
        "--altitude-threshold", type=float, default=10,
        help="Допустимое изменение высоты, м",
    )
    parser.add_argument(
        "--speed-plot", type=Path, default="results/speed.png",
        help="График скорости",
    )
    parser.add_argument(
        "--altitude-plot", type=Path, default="results/altitude.png",
        help="График высоты",
    )
    parser.add_argument(
        "--no-plots", action="store_true", help="Не создавать графики",
    )
    return parser.parse_args(argv)


def check_paths(paths):
    """Проверяет пути до записи результатов, чтобы не затереть исходный CSV.

    :param paths: Список путей Path к исходному файлу и результатам.
    :returns: None.
    :raises ValueError: Пути конфликтуют или ведут к папкам.
    :raises OSError: Не удалось проверить файл.
    """
    files = [path.resolve() for path in paths]
    for path in files:
        if path.exists() and not path.is_file():
            raise ValueError(f"Ожидался файл: {path}")
    for first, second in combinations(files, 2):
        if first == second or (
            first.exists() and second.exists() and first.samefile(second)
        ):
            raise ValueError(f"Нужны разные файлы: {first}")
        if first in second.parents or second in first.parents:
            raise ValueError("Имя файла нельзя использовать как папку.")


def main(argv=None):
    """Загружает измерения, выводит отчёт и при необходимости строит графики.

    :param argv: Аргументы без имени программы или None для запуска из консоли.
    :returns: 0 при успехе, 1 при ошибке анализа или записи.
    :raises SystemExit: Справка или ошибка разбора командной строки.
    """
    args = parse_args(argv)
    try:
        paths = [args.csv, args.report]
        if not args.no_plots:
            paths.extend([args.speed_plot, args.altitude_plot])
        check_paths(paths)
        points = load_flight_data(args.csv)
        report = build_report(
            points, args.speed_threshold, args.altitude_threshold
        )
        save_report(report, args.report)
        print_report(report)
        print(f"Отчёт сохранён: {args.report}")
        if not args.no_plots:
            from plots import save_plots

            save_plots(points, args.speed_plot, args.altitude_plot)
            print(f"Графики: {args.speed_plot}, {args.altitude_plot}")
    except (FlightDataError, ValueError, OSError, ImportError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
