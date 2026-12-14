"""Тесты модуля data_loader."""

import pytest

from data_loader import (
    COLUMNS,
    FlightDataError,
    check_file,
    check_limit,
    check_range,
    check_time,
    check_values,
    check_width,
    find_columns,
    find_delimiter,
    format_number,
    format_row,
    get_column,
    is_comment_row,
    is_empty_row,
    load_as_columns,
    load_flight_data,
    main,
    normalize_header,
    parse_number,
    parse_row,
    print_preview,
    print_summary,
    read_csv,
    read_table,
)


HEADER = "time,latitude,longitude,altitude,speed,battery"


def make_file(tmp_path, text, name="flight.csv"):
    """Создаёт файл и возвращает путь."""
    path = tmp_path / name
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def make_values():
    """Возвращает корректную строку."""
    return {
        "time": 0.0,
        "latitude": 55.75,
        "longitude": 37.61,
        "altitude": 1.5,
        "speed": 0.0,
        "battery": 100.0,
    }


def make_indexes():
    """Возвращает номера столбцов."""
    return {name: i for i, name in enumerate(COLUMNS)}


# find_delimiter


def test_find_delimiter_comma():
    """Обычный CSV читается с запятой."""
    assert find_delimiter(HEADER) == ","


def test_find_delimiter_semicolon():
    """Файл из Excel читается с точкой с запятой."""
    assert find_delimiter("time;latitude") == ";"


def test_find_delimiter_mixed():
    """Если есть запятая, выбирается она."""
    assert find_delimiter("time;x,y") == ","


def test_find_delimiter_empty_line():
    """Пустая первая строка даёт запятую по умолчанию."""
    assert find_delimiter("") == ","


# check_file


def test_check_file_ok(tmp_path):
    """Существующий непустой файл проходит."""
    check_file(make_file(tmp_path, HEADER + "\n"))


def test_check_file_missing(tmp_path):
    """Несуществующий файл даёт ошибку."""
    with pytest.raises(FlightDataError, match="не найден"):
        check_file(tmp_path / "nope.csv")


def test_check_file_empty(tmp_path):
    """Файл нулевого размера даёт ошибку."""
    with pytest.raises(FlightDataError, match="пустой"):
        check_file(make_file(tmp_path, ""))


def test_check_file_directory(tmp_path):
    """Папка вместо файла тоже даёт ошибку."""
    with pytest.raises(FlightDataError, match="не найден"):
        check_file(tmp_path)


# read_table


def test_read_table_ok(tmp_path):
    """Таблица читается построчно."""
    table = read_table(make_file(tmp_path, HEADER + "\n0,0,0,1,0,100\n"))

    assert len(table) == 2
    assert table[1][0] == "0"


def test_read_table_semicolon(tmp_path):
    """Точка с запятой распознаётся."""
    text = HEADER.replace(",", ";") + "\n0;0;0;1;0;100\n"
    table = read_table(make_file(tmp_path, text))

    assert table[1][5] == "100"


def test_read_table_bad_encoding(tmp_path):
    """Файл не в UTF-8 даёт ошибку."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes("time,широта\n0,55\n".encode("cp1251"))

    with pytest.raises(FlightDataError, match="UTF-8"):
        read_table(path)


# is_empty_row / is_comment_row


def test_is_empty_row_true():
    """Строка из пустых ячеек считается пустой."""
    assert is_empty_row(["", "  ", ""]) is True


def test_is_empty_row_false():
    """Строка со значением не пустая."""
    assert is_empty_row(["", "5"]) is False


def test_is_comment_row_true():
    """Комментарий начинается с #."""
    assert is_comment_row(["# полёт 1"]) is True


def test_is_comment_row_false():
    """Обычная строка не комментарий."""
    assert is_comment_row(["0", "5"]) is False


def test_is_comment_row_empty():
    """Пустой список не считается комментарием."""
    assert is_comment_row([]) is False


# normalize_header


def test_normalize_header():
    """Пробелы убираются, регистр приводится к нижнему."""
    assert normalize_header([" Time ", "SPEED"]) == ["time", "speed"]


def test_normalize_header_empty():
    """Пустые названия остаются пустыми."""
    assert normalize_header(["", " "]) == ["", ""]


# read_csv


def test_read_csv_ok(tmp_path):
    """Чтение возвращает заголовок и строки."""
    path = make_file(tmp_path, HEADER + "\n0,1,2,3,4,5\n\n6,7,8,9,10,11\n")

    header, rows = read_csv(path)

    assert header == list(COLUMNS)
    assert len(rows) == 2
    assert rows[0][0] == 2
    assert rows[1][0] == 4


def test_read_csv_upper_header(tmp_path):
    """Заголовок в верхнем регистре нормализуется."""
    text = HEADER.upper() + "\n0,0,0,1,0,1\n"
    header, _ = read_csv(make_file(tmp_path, text))

    assert header == list(COLUMNS)


def test_read_csv_comments(tmp_path):
    """Комментарии пропускаются, номера строк реальные."""
    text = HEADER + "\n# старт\n0,0,0,1,0,100\n"
    _, rows = read_csv(make_file(tmp_path, text))

    assert len(rows) == 1
    assert rows[0][0] == 3


def test_read_csv_missing(tmp_path):
    """Несуществующий файл даёт ошибку."""
    with pytest.raises(FlightDataError, match="не найден"):
        read_csv(tmp_path / "nope.csv")


def test_read_csv_empty(tmp_path):
    """Пустой файл даёт ошибку."""
    with pytest.raises(FlightDataError, match="пустой"):
        read_csv(make_file(tmp_path, ""))


def test_read_csv_no_header(tmp_path):
    """Пустая первая строка даёт ошибку."""
    with pytest.raises(FlightDataError, match="заголовка"):
        read_csv(make_file(tmp_path, "\n0,0,0,1,0,1\n"))


def test_read_csv_only_header(tmp_path):
    """Файл без измерений даёт ошибку."""
    with pytest.raises(FlightDataError, match="Нет измерений"):
        read_csv(make_file(tmp_path, HEADER + "\n\n"))


# find_columns


def test_find_columns_ok():
    """Номера находятся, лишний столбец не мешает."""
    indexes = find_columns(["note"] + list(COLUMNS))

    assert "note" not in indexes
    assert indexes["time"] == 1
    assert indexes["battery"] == 6


def test_find_columns_reordered():
    """Порядок столбцов может быть любым."""
    indexes = find_columns(list(reversed(COLUMNS)))

    assert indexes["time"] == 5
    assert indexes["battery"] == 0


def test_find_columns_missing():
    """Без обязательного столбца будет ошибка."""
    with pytest.raises(FlightDataError, match="battery"):
        find_columns(list(COLUMNS[:-1]))


def test_find_columns_duplicate():
    """Повторяющийся столбец даёт ошибку."""
    with pytest.raises(FlightDataError, match="повторяется"):
        find_columns(list(COLUMNS) + ["speed"])


# parse_number


def test_parse_number_float():
    """Дробное число читается."""
    assert parse_number(" 12.5 ", 2, "speed") == 12.5


def test_parse_number_int():
    """Целое число тоже читается."""
    assert parse_number("100", 2, "battery") == 100.0


def test_parse_number_negative():
    """Отрицательное число читается: диапазон проверяется позже."""
    assert parse_number("-0.2", 2, "altitude") == -0.2


@pytest.mark.parametrize("text", ["", "   ", "abc", "12,5"])
def test_parse_number_bad_text(text):
    """Пустое значение и текст отклоняются."""
    with pytest.raises(FlightDataError):
        parse_number(text, 2, "speed")


@pytest.mark.parametrize("text", ["nan", "NaN", "inf", "-inf"])
def test_parse_number_not_finite(text):
    """NaN и бесконечность отклоняются."""
    with pytest.raises(FlightDataError, match="NaN или inf"):
        parse_number(text, 2, "speed")


# check_width


def test_check_width_ok():
    """Строка такой же длины проходит."""
    check_width(["1", "2", "3"], ["a", "b", "c"], 2)


def test_check_width_short():
    """Меньше ячеек — ошибка."""
    with pytest.raises(FlightDataError, match="Мало ячеек"):
        check_width(["1", "2"], ["a", "b", "c"], 2)


def test_check_width_long():
    """Больше ячеек — ошибка."""
    with pytest.raises(FlightDataError, match="Лишние ячейки"):
        check_width(["1", "2", "3", "4"], ["a", "b", "c"], 2)


# check_range


def test_check_range_ok():
    """Значение внутри диапазона проходит."""
    check_range(50, 0, 100, "Заряд", 2)


def test_check_range_low():
    """Значение ниже границы даёт ошибку."""
    with pytest.raises(FlightDataError, match="Заряд"):
        check_range(-1, 0, 100, "Заряд", 2)


def test_check_range_high():
    """Значение выше границы даёт ошибку."""
    with pytest.raises(FlightDataError, match="Заряд"):
        check_range(101, 0, 100, "Заряд", 2)


# check_values


def test_check_values_ok():
    """Корректная строка проходит."""
    check_values(make_values(), 2)


@pytest.mark.parametrize(
    "name, value",
    [
        ("time", 0),
        ("latitude", 90),
        ("latitude", -90),
        ("longitude", 180),
        ("longitude", -180),
        ("speed", 0),
        ("battery", 0),
        ("battery", 100),
    ],
)
def test_check_values_borders(name, value):
    """Граничные значения допустимы."""
    values = make_values()
    values[name] = value

    check_values(values, 2)


@pytest.mark.parametrize(
    "name, value",
    [
        ("time", -1),
        ("latitude", 91),
        ("latitude", -91),
        ("longitude", 181),
        ("longitude", -181),
        ("speed", -0.5),
        ("battery", 101),
        ("battery", -1),
    ],
)
def test_check_values_bad(name, value):
    """Значение вне диапазона даёт ошибку."""
    values = make_values()
    values[name] = value

    with pytest.raises(FlightDataError):
        check_values(values, 2)


def test_check_values_negative_altitude_ok():
    """Высота ниже нуля разрешена."""
    values = make_values()
    values["altitude"] = -5.0

    check_values(values, 2)


# check_time


def test_check_time_first_row():
    """Для первой строки сравнивать не с чем."""
    check_time(None, 0.0, 2)


def test_check_time_grows():
    """Возрастающее время проходит."""
    check_time(1.0, 2.0, 3)


@pytest.mark.parametrize("current", [1.0, 0.5])
def test_check_time_bad(current):
    """Равное или меньшее время даёт ошибку."""
    with pytest.raises(FlightDataError, match="не растёт"):
        check_time(1.0, current, 3)


# parse_row


def test_parse_row_ok():
    """Строка превращается в словарь чисел."""
    row = ["0", "55.75", "37.61", "1.5", "0", "100"]

    values = parse_row(row, make_indexes(), 2)

    assert values["time"] == 0.0
    assert values["battery"] == 100.0


def test_parse_row_bad_number():
    """Плохая ячейка даёт ошибку."""
    row = ["0", "55.75", "37.61", "abc", "0", "100"]

    with pytest.raises(FlightDataError, match="Не число"):
        parse_row(row, make_indexes(), 2)


# load_flight_data


def test_load_ok(tmp_path):
    """Нормальный файл загружается в список словарей."""
    path = make_file(
        tmp_path,
        HEADER + ",note\n"
        "0,55.75,37.61,1.5,0,100,start\n"
        "1,55.76,37.62,2.5,3,99,ok\n",
    )

    rows = load_flight_data(str(path))

    assert len(rows) == 2
    assert rows[0]["altitude"] == 1.5
    assert rows[1]["speed"] == 3.0
    assert list(rows[0]) == list(COLUMNS)


def test_load_generator_style(tmp_path):
    """Дробное время и высота ниже нуля допустимы."""
    path = make_file(
        tmp_path,
        HEADER + "\n0,0,0,1.5,0,100\n0.5,0,0,-0.2,2.5,99.5\n",
    )

    rows = load_flight_data(path)

    assert rows[1]["time"] == 0.5
    assert rows[1]["altitude"] == -0.2


def test_load_semicolon(tmp_path):
    """Файл с точкой с запятой читается."""
    text = HEADER.replace(",", ";") + "\n0;1;2;3;4;5\n"

    rows = load_flight_data(make_file(tmp_path, text))

    assert rows[0]["battery"] == 5.0


@pytest.mark.parametrize("second_time", ["5", "4"])
def test_load_time_must_grow(tmp_path, second_time):
    """Равное или убывающее время отклоняется."""
    path = make_file(
        tmp_path,
        HEADER + f"\n5,0,0,1,0,100\n{second_time},0,0,1,0,100\n",
    )

    with pytest.raises(FlightDataError, match="не растёт"):
        load_flight_data(path)


def test_load_negative_time(tmp_path):
    """Отрицательное время отклоняется."""
    path = make_file(tmp_path, HEADER + "\n-1,0,0,1,0,100\n")

    with pytest.raises(FlightDataError, match="Время < 0"):
        load_flight_data(path)


def test_load_short_row(tmp_path):
    """Строка с малым числом ячеек отклоняется."""
    path = make_file(tmp_path, HEADER + "\n0,55.75,37.61\n")

    with pytest.raises(FlightDataError, match="Мало ячеек"):
        load_flight_data(path)


def test_load_extra_cells(tmp_path):
    """Строка длиннее заголовка отклоняется."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,1,0,100,999\n")

    with pytest.raises(FlightDataError, match="Лишние ячейки"):
        load_flight_data(path)


def test_load_bad_number(tmp_path):
    """Текст вместо числа даёт ошибку."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,abc,0,100\n")

    with pytest.raises(FlightDataError, match="Не число"):
        load_flight_data(path)


def test_load_missing_column(tmp_path):
    """Без столбца загрузка не начинается."""
    path = make_file(
        tmp_path,
        "time,latitude,longitude,altitude,battery\n0,0,0,1,100\n",
    )

    with pytest.raises(FlightDataError, match="speed"):
        load_flight_data(path)


# get_column / load_as_columns


def test_get_column():
    """Из списка строк берётся один столбец."""
    rows = [{"speed": 1.0}, {"speed": 2.0}]

    assert get_column(rows, "speed") == [1.0, 2.0]


def test_load_as_columns_ok(tmp_path):
    """Данные раскладываются по столбцам."""
    path = make_file(
        tmp_path,
        HEADER + "\n0,0,0,1,0,100\n0.5,0,0,2,2.5,99\n",
    )

    columns = load_as_columns(path)

    assert list(columns) == list(COLUMNS)
    assert columns["time"] == [0.0, 0.5]
    assert columns["speed"] == [0.0, 2.5]


def test_load_as_columns_error(tmp_path):
    """Ошибка проверки не теряется."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,1,0,150\n")

    with pytest.raises(FlightDataError, match="Заряд"):
        load_as_columns(path)


def test_load_as_columns_missing_file(tmp_path):
    """Через load_as_columns тоже приходит ошибка файла."""
    with pytest.raises(FlightDataError, match="не найден"):
        load_as_columns(tmp_path / "nope.csv")


# format_number / format_row


def test_format_number_float():
    """Дробное число печатается без хвоста."""
    assert format_number(12.5) == "12.5"


def test_format_number_int():
    """Целое число печатается без .0."""
    assert format_number(100.0) == "100"


def test_format_number_negative():
    """Отрицательное число печатается со знаком минус."""
    assert format_number(-0.2) == "-0.2"


def test_format_row():
    """Строка склеивается через разделитель."""
    text = format_row(make_values())

    assert text.startswith("0 | 55.75")
    assert text.endswith("100")


def test_format_row_missing_key():
    """Без обязательного ключа будет KeyError."""
    with pytest.raises(KeyError):
        format_row({"time": 0.0})


# print_preview / print_summary


def test_print_preview_limit(capsys):
    """Печатается заголовок и не больше limit строк."""
    print_preview([make_values() for _ in range(5)], 2)

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 3
    assert lines[0] == " | ".join(COLUMNS)


def test_print_preview_zero(capsys):
    """С limit=0 печатается только заголовок."""
    print_preview([make_values()], 0)

    assert len(capsys.readouterr().out.strip().splitlines()) == 1


def test_print_preview_aligns_columns(capsys):
    """Разделители стоят на одних позициях в каждой строке."""
    first = make_values()
    second = dict(first, latitude=1.0, altitude=100.0, speed=12.5)

    print_preview([first, second], 2)

    lines = capsys.readouterr().out.splitlines()
    separators = [
        [index for index, char in enumerate(line) if char == "|"]
        for line in lines
    ]
    assert len(lines) == 3
    assert separators[0] == separators[1] == separators[2]


def test_print_summary(capsys):
    """Сводка показывает количество и границы времени."""
    rows = [make_values(), dict(make_values(), time=2.5)]

    print_summary(rows)

    text = capsys.readouterr().out
    assert "Измерений: 2" in text
    assert "0 - 2.5" in text


def test_print_summary_one_row(capsys):
    """Одна строка даёт одинаковые границы времени."""
    print_summary([make_values()])

    assert "0 - 0" in capsys.readouterr().out


# check_limit


def test_check_limit_ok():
    """Нулевой и положительный лимит допустимы."""
    check_limit(0)
    check_limit(10)


def test_check_limit_bad():
    """Отрицательный лимит даёт ошибку."""
    with pytest.raises(FlightDataError, match="отрицательным"):
        check_limit(-1)


def test_get_column_missing_key():
    """Если столбца нет в словаре, будет KeyError."""
    with pytest.raises(KeyError):
        get_column([{"speed": 1.0}], "time")


# main


def test_main_ok(tmp_path, monkeypatch, capsys):
    """Успешный запуск печатает сводку и таблицу."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,1,0,100\n")
    monkeypatch.setattr("sys.argv", ["data_loader.py", str(path)])

    assert main() == 0

    out = capsys.readouterr().out
    assert "Измерений: 1" in out
    assert "time | latitude" in out


def test_main_limit(tmp_path, monkeypatch, capsys):
    """Параметр --limit ограничивает таблицу."""
    path = make_file(
        tmp_path,
        HEADER + "\n0,0,0,1,0,100\n1,0,0,1,0,100\n2,0,0,1,0,100\n",
    )
    monkeypatch.setattr(
        "sys.argv", ["data_loader.py", str(path), "--limit", "1"]
    )

    assert main() == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 4
    assert lines[2].startswith("time |")


def test_main_bad_limit(tmp_path, monkeypatch, capsys):
    """Отрицательный --limit даёт ошибку и код 1."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,1,0,100\n")
    monkeypatch.setattr(
        "sys.argv", ["data_loader.py", str(path), "--limit", "-5"]
    )

    assert main() == 1
    assert "Ошибка" in capsys.readouterr().out


def test_main_error(tmp_path, monkeypatch, capsys):
    """Плохой файл печатает ошибку и даёт код 1."""
    path = tmp_path / "missing.csv"
    monkeypatch.setattr("sys.argv", ["data_loader.py", str(path)])

    assert main() == 1
    assert "Ошибка" in capsys.readouterr().out


def test_main_without_path(monkeypatch, capsys):
    """Без пути печатается понятная ошибка, а не traceback."""
    monkeypatch.setattr("sys.argv", ["data_loader.py"])

    assert main() == 1
    assert "Не указан путь" in capsys.readouterr().out


def test_preamble_and_separator_in_extra_header(tmp_path):
    header = HEADER.replace(",", ";") + ';"заметка, текст"'
    path = make_file(
        tmp_path, '\ufeff# заголовок,"\n\n' + header + '\n0;1;2;3;4;100;ок\n',
    )
    assert load_flight_data(path)[0]["battery"] == 100
    assert read_csv(path)[1][0][0] == 4


def test_multiline_field_preserves_physical_line_numbers(tmp_path):
    path = make_file(
        tmp_path, HEADER + ',note\n0,1,2,3,4,100,"начало\n# продолжение"\n'
        '1,1,2,3,-1,90,ок\n',
    )
    assert read_csv(path)[1][0][1][-1] == "начало\n# продолжение"
    with pytest.raises(FlightDataError, match="строка 4"):
        load_flight_data(path)


def test_quote_in_comment_cannot_hide_next_record(tmp_path):
    path = make_file(tmp_path, HEADER + '\n# отметка,"\n0,1,2,3,4,100\n')
    assert len(load_flight_data(path)) == 1


def test_quoted_hash_in_extra_column_is_data(tmp_path):
    path = make_file(tmp_path, 'note,' + HEADER + '\n"#старт",0,1,2,3,4,100\n')
    assert load_flight_data(path)[0]["time"] == 0


def test_unclosed_quote_reports_start_of_broken_record(tmp_path):
    path = make_file(
        tmp_path, HEADER + ',note\n0,1,2,3,4,100,"начало\n1,1,2,3,4,90,ок\n',
    )
    with pytest.raises(FlightDataError, match="формата CSV: строка 2"):
        load_flight_data(path)


def test_multiline_extra_header_before_required_columns(tmp_path):
    header = '"дополнительное\nполе";' + HEADER.replace(",", ";")
    path = make_file(tmp_path, header + "\nок;0;1;2;3;4;100\n")
    assert read_csv(path)[1][0][0] == 3
    assert load_flight_data(path)[0]["speed"] == 4
