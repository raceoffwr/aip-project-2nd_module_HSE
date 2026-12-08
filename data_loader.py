"""Загрузка и проверка CSV с данными о полёте.

Пример:
    from data_loader import load_flight_data

    rows = load_flight_data("examples/flight.csv")
    print(rows[0]["speed"])
"""

import argparse
import csv
import math
from pathlib import Path


COLUMNS = ("time", "latitude", "longitude", "altitude", "speed", "battery")


class FlightDataError(Exception):
    """Ошибка в файле или данных."""


def find_delimiter(first_line):
    """Подбирает разделитель CSV по первой строке.

    :param first_line: первая строка файла.
    :returns: ";" для файлов Excel, иначе ",".
    """
    if ";" in first_line and "," not in first_line:
        return ";"
    return ","


def check_file(path):
    """Проверяет, что файл существует и не пустой.

    :param path: путь к файлу.
    :returns: None.
    :raises FlightDataError: файла нет, он недоступен или пустой.
    """
    try:
        if not path.is_file():
            raise FlightDataError(
                f"Файл не найден или это не файл: {path}"
            )
        size = path.stat().st_size
    except OSError as error:
        raise FlightDataError(f"Файл недоступен: {error}") from error

    if size == 0:
        raise FlightDataError(f"Файл пустой: {path}")


def read_table(path):
    """Читает все строки CSV.

    :param path: путь к файлу.
    :returns: список строк, каждая строка — список ячеек.
    :raises FlightDataError: файл не в UTF-8 или не читается.
    """
    try:
        # utf-8-sig понимает и UTF-8, и файлы с BOM из Excel.
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            delimiter = find_delimiter(file.readline())
            file.seek(0)
            return list(csv.reader(file, delimiter=delimiter))
    except UnicodeDecodeError:
        raise FlightDataError(f"Файл не в UTF-8: {path}")
    except (OSError, csv.Error) as error:
        raise FlightDataError(f"Файл не читается: {error}")


def is_empty_row(row):
    """Проверяет, что строка пустая.

    :param row: ячейки строки.
    :returns: True, если все ячейки пустые.
    """
    for cell in row:
        if cell.strip():
            return False
    return True


def is_comment_row(row):
    """Проверяет, что строка начинается с #.

    :param row: ячейки строки.
    :returns: True для строки-комментария.
    """
    return bool(row) and row[0].strip().startswith("#")


def normalize_header(header):
    """Убирает пробелы и нижний регистр в названиях.

    :param header: названия столбцов.
    :returns: нормализованные названия.
    """
    return [name.strip().lower() for name in header]


def read_csv(path):
    """Читает CSV и делит его на заголовок и данные.

    :param path: путь к файлу.
    :returns: заголовок и пары (номер строки, ячейки).
    :raises FlightDataError: файла нет, он пуст или в нём нет данных.
    """
    path = Path(path)
    check_file(path)

    table = read_table(path)
    if not table:
        raise FlightDataError(f"Файл пустой: {path}")

    header = normalize_header(table[0])
    if not any(header):
        raise FlightDataError(f"Нет заголовка: {path}")

    rows = []
    for number, row in enumerate(table[1:], start=2):
        if is_empty_row(row) or is_comment_row(row):
            continue
        rows.append((number, row))

    if not rows:
        raise FlightDataError(f"Нет измерений: {path}")
    return header, rows


def find_columns(header):
    """Ищет номера обязательных столбцов.

    :param header: названия столбцов.
    :returns: словарь «название столбца — его номер».
    :raises FlightDataError: столбца нет или он повторяется.
    """
    indexes = {}
    for name in COLUMNS:
        if name not in header:
            raise FlightDataError(f"Нет столбца {name}")
        if header.count(name) > 1:
            raise FlightDataError(f"Столбец {name} повторяется")
        indexes[name] = header.index(name)
    return indexes


def parse_number(text, number, name):
    """Превращает ячейку в число.

    :param text: значение ячейки.
    :param number: номер строки в файле.
    :param name: название столбца.
    :returns: число из ячейки.
    :raises FlightDataError: ячейка пустая, не число, NaN или inf.
    """
    text = text.strip()
    if not text:
        raise FlightDataError(f"Пусто: строка {number}, {name}")

    try:
        value = float(text)
    except ValueError as error:
        raise FlightDataError(
            f"Не число: строка {number}, {name}"
        ) from error

    if not math.isfinite(value):
        raise FlightDataError(f"NaN или inf: строка {number}, {name}")
    return value


def check_width(row, header, number):
    """Сверяет число ячеек с заголовком.

    :param row: ячейки строки.
    :param header: названия столбцов.
    :param number: номер строки.
    :returns: None.
    :raises FlightDataError: ячеек меньше или больше, чем столбцов.
    """
    if len(row) < len(header):
        raise FlightDataError(f"Мало ячеек: строка {number}")
    if len(row) > len(header):
        raise FlightDataError(f"Лишние ячейки: строка {number}")


def check_range(value, low, high, name, number):
    """Проверяет, что значение попало в диапазон.

    :param value: проверяемое число.
    :param low: нижняя граница.
    :param high: верхняя граница.
    :param name: название столбца.
    :param number: номер строки.
    :returns: None.
    :raises FlightDataError: значение вне диапазона.
    """
    if not low <= value <= high:
        raise FlightDataError(f"{name} вне {low}..{high}: строка {number}")


def check_values(values, number):
    """Проверяет диапазоны одной строки.

    :param values: числа строки.
    :param number: номер строки.
    :returns: None.
    :raises FlightDataError: значение вне диапазона.
    """
    if values["time"] < 0:
        raise FlightDataError(f"Время < 0: строка {number}")
    if values["speed"] < 0:
        raise FlightDataError(f"Скорость < 0: строка {number}")
    check_range(values["latitude"], -90, 90, "Широта", number)
    check_range(values["longitude"], -180, 180, "Долгота", number)
    check_range(values["battery"], 0, 100, "Заряд", number)


def check_time(previous, current, number):
    """Проверяет, что время строго растёт.

    :param previous: время прошлой строки или None.
    :param current: время текущей строки.
    :param number: номер строки.
    :returns: None.
    :raises FlightDataError: время не больше предыдущего.
    """
    if previous is not None and current <= previous:
        raise FlightDataError(f"Время не растёт: строка {number}")


def parse_row(row, indexes, number):
    """Собирает строку CSV в словарь чисел.

    :param row: ячейки строки.
    :param indexes: номера столбцов из find_columns.
    :param number: номер строки.
    :returns: словарь с числами строки.
    :raises FlightDataError: ячейка пустая или не число.
    """
    values = {}
    for name in COLUMNS:
        values[name] = parse_number(row[indexes[name]], number, name)
    return values


def load_flight_data(path):
    """Загружает измерения из CSV-файла.

    :param path: путь к файлу.
    :returns: список измерений по порядку строк.
    :raises FlightDataError: данные не прошли проверку.
    """
    header, rows = read_csv(path)
    indexes = find_columns(header)

    data = []
    last_time = None
    for number, row in rows:
        check_width(row, header, number)
        values = parse_row(row, indexes, number)
        check_values(values, number)
        check_time(last_time, values["time"], number)
        last_time = values["time"]
        data.append(values)

    return data


def get_column(rows, name):
    """Возвращает один столбец из измерений.

    :param rows: список измерений.
    :param name: название столбца.
    :returns: список значений этого столбца.
    """
    return [row[name] for row in rows]


def load_as_columns(path):
    """Раскладывает данные по столбцам для графиков.

    :param path: путь к файлу.
    :returns: словарь «столбец — список значений».
    :raises FlightDataError: данные не прошли проверку.
    """
    rows = load_flight_data(path)
    return {name: get_column(rows, name) for name in COLUMNS}


def format_number(value):
    """Печатает число без лишних нулей.

    :param value: число.
    :returns: строка, например "100" вместо "100.0".
    """
    return f"{value:g}"


def format_row(values):
    """Превращает одно измерение в строку текста.

    :param values: числа одной строки.
    :returns: ячейки, соединённые через " | ".
    """
    return " | ".join(format_number(values[name]) for name in COLUMNS)


def print_preview(rows, limit=3):
    """Печатает первые строки таблицей.

    :param rows: список измерений.
    :param limit: сколько строк показать.
    :returns: None.
    """
    print(" | ".join(COLUMNS))
    for row in rows[:limit]:
        print(format_row(row))


def print_summary(rows):
    """Печатает число измерений и границы времени.

    :param rows: список измерений.
    :returns: None.
    """
    print(f"Измерений: {len(rows)}")
    print(
        f"Время: {format_number(rows[0]['time'])} - "
        f"{format_number(rows[-1]['time'])}"
    )


def check_limit(limit):
    """Проверяет значение параметра --limit.

    :param limit: сколько строк хочет увидеть пользователь.
    :returns: None.
    :raises FlightDataError: число отрицательное.
    """
    if limit < 0:
        raise FlightDataError("--limit не может быть отрицательным")


def main():
    """Проверяет файл из командной строки.

    :returns: 0 при успехе, 1 при ошибке.
    """
    parser = argparse.ArgumentParser(description="Проверка CSV с полётом")
    parser.add_argument("path", nargs="?", help="путь к файлу")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()

    try:
        if not args.path:
            raise FlightDataError("Не указан путь к файлу")
        check_limit(args.limit)
        rows = load_flight_data(args.path)
    except FlightDataError as error:
        print(f"Ошибка: {error}")
        return 1

    print_summary(rows)
    print_preview(rows, args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
