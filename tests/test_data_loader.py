"""Ключевые проверки загрузки и валидации полётных CSV."""

import pytest

from data_loader import (
    COLUMNS,
    FlightDataError,
    check_file,
    check_time,
    check_values,
    find_columns,
    load_as_columns,
    load_flight_data,
    main,
    parse_number,
    print_preview,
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


def test_check_file_ok(tmp_path):
    """Существующий непустой файл проходит."""
    check_file(make_file(tmp_path, HEADER + "\n"))


def test_check_file_missing(tmp_path):
    """Несуществующий файл даёт ошибку."""
    with pytest.raises(FlightDataError, match="не найден"):
        check_file(tmp_path / "nope.csv")


def test_read_table_ok(tmp_path):
    """Таблица читается построчно."""
    table = read_table(make_file(tmp_path, HEADER + "\n0,0,0,1,0,100\n"))
    assert table[0] == HEADER.split(",")
    assert table[1][0] == "0"


def test_read_table_bad_encoding(tmp_path):
    """Файл не в UTF-8 даёт ошибку."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes("time,широта\n0,55\n".encode("cp1251"))

    with pytest.raises(FlightDataError, match="UTF-8"):
        read_table(path)


def test_read_csv_ok(tmp_path):
    """Чтение возвращает заголовок и строки."""
    path = make_file(tmp_path, HEADER + "\n0,1,2,3,4,5\n\n6,7,8,9,10,11\n")

    header, rows = read_csv(path)

    assert header == list(COLUMNS)
    assert len(rows) == 2
    assert rows[0][0] == 2
    assert rows[1][0] == 4


def test_read_csv_comments(tmp_path):
    """Комментарии пропускаются, номера строк реальные."""
    text = HEADER + "\n# старт\n0,0,0,1,0,100\n"
    _, rows = read_csv(make_file(tmp_path, text))

    assert len(rows) == 1
    assert rows[0][0] == 3


def test_read_csv_only_header(tmp_path):
    """Файл без измерений даёт ошибку."""
    with pytest.raises(FlightDataError, match="Нет измерений"):
        read_csv(make_file(tmp_path, HEADER + "\n\n"))


def test_find_columns_reordered():
    """Порядок столбцов может быть любым."""
    indexes = find_columns(list(reversed(COLUMNS)))

    assert indexes["time"] == 5
    assert indexes["battery"] == 0


def test_find_columns_missing():
    """Без обязательного столбца будет ошибка."""
    with pytest.raises(FlightDataError, match="battery"):
        find_columns(list(COLUMNS[:-1]))


def test_parse_number_float():
    """Дробное число читается."""
    assert parse_number(" 12.5 ", 2, "speed") == 12.5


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


def test_check_values_ok():
    """Корректная строка проходит."""
    check_values(make_values(), 2)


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


def test_check_time_grows():
    """Возрастающее время проходит."""
    check_time(1.0, 2.0, 3)


@pytest.mark.parametrize("current", [1.0, 0.5])
def test_check_time_bad(current):
    """Равное или меньшее время даёт ошибку."""
    with pytest.raises(FlightDataError, match="не растёт"):
        check_time(1.0, current, 3)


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


def test_main_ok(tmp_path, monkeypatch, capsys):
    """Успешный запуск печатает сводку и таблицу."""
    path = make_file(tmp_path, HEADER + "\n0,0,0,1,0,100\n")
    monkeypatch.setattr("sys.argv", ["data_loader.py", str(path)])

    assert main() == 0

    out = capsys.readouterr().out
    assert "Измерений: 1" in out
    assert "time | latitude" in out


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
