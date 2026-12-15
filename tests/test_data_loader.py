"""Ключевые проверки загрузки и валидации полётных CSV."""

import pytest

from data_loader import FlightDataError, load_flight_data, main, read_csv


HEADER = "time,latitude,longitude,altitude,speed,battery"
ROW = "0,55,37,20,4,100"


def make_csv(tmp_path, text):
    path = tmp_path / "flight.csv"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_read_csv(tmp_path):
    path = make_csv(tmp_path, "# полёт\n" + HEADER + "\n" + ROW)
    header, rows = read_csv(path)
    assert header == HEADER.split(",")
    assert rows == [(3, ROW.split(","))]


def test_header_without_data(tmp_path):
    with pytest.raises(FlightDataError, match="Нет измерений"):
        read_csv(make_csv(tmp_path, HEADER))


def test_wrong_encoding(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_bytes(b"\xff")
    with pytest.raises(FlightDataError, match="UTF-8"):
        read_csv(path)


@pytest.mark.parametrize("delimiter", [",", ";"])
def test_load_valid(tmp_path, delimiter):
    text = "speed,time,battery,longitude,latitude,altitude\n4,0,100,37,55,-2"
    rows = load_flight_data(make_csv(tmp_path, text.replace(",", delimiter)))
    assert rows == [{"time": 0, "latitude": 55, "longitude": 37,
                     "altitude": -2, "speed": 4, "battery": 100}]
    assert isinstance(rows[0]["speed"], float)


@pytest.mark.parametrize("row, message", [
    ("0,55,37,20,abc,100", "Не число"),
    ("0,55,37,20,,100", "Пусто"),
    ("0,55,37,20,inf,100", "NaN или inf"),
    ("0,55,37,20", "Мало ячеек"),
    ("0,55,37,20,4,100,extra", "Лишние ячейки"),
    ("0,55,37,20,4,101", "Заряд"),
    ("0,91,37,20,4,100", "Широта"),
    ("0,55,181,20,4,100", "Долгота"),
    ("0,55,37,20,-1,100", "Скорость"),
])
def test_bad_row(tmp_path, row, message):
    with pytest.raises(FlightDataError, match=message):
        load_flight_data(make_csv(tmp_path, HEADER + "\n" + row))


def test_missing_column(tmp_path):
    text = "time,latitude,longitude,altitude,battery\n0,55,37,20,100"
    with pytest.raises(FlightDataError, match="Нет столбца speed"):
        load_flight_data(make_csv(tmp_path, text))


def test_time_repeated(tmp_path):
    with pytest.raises(FlightDataError, match="не растёт: строка 3"):
        load_flight_data(make_csv(tmp_path, "\n".join([HEADER, ROW, ROW])))


def test_multiline_field(tmp_path):
    text = HEADER + ",note\n" + ROW + ',"начало\n# продолжение"\n'
    _, rows = read_csv(make_csv(tmp_path, text + ROW + ",ок"))
    assert rows[0][1][-1] == "начало\n# продолжение"
    assert rows[1][0] == 4


def test_unclosed_quote(tmp_path):
    path = make_csv(tmp_path, HEADER + ",note\n" + ROW + ',"начало')
    with pytest.raises(FlightDataError, match="формата CSV: строка 2"):
        read_csv(path)


@pytest.mark.parametrize("limit, expected_count", [(0, 0), (1, 1), (100, 2)])
def test_cli_preview(tmp_path, monkeypatch, capsys, limit, expected_count):
    path = make_csv(tmp_path, HEADER + "\n" + ROW + "\n2,55,37,20,12,99")
    args = ['data_loader.py', str(path), '--limit', str(limit)]
    monkeypatch.setattr('sys.argv', args)
    assert main() == 0
    summary, times, header, *measurements = capsys.readouterr().out.splitlines()
    assert summary == "Измерений: 2"
    assert times == "Время: 0 - 2"
    assert len(measurements) == expected_count
    expected_rows = [ROW, "2,55,37,20,12,99"]
    separators = [i for i, c in enumerate(header) if c == "|"]
    for line, expected in zip(measurements, expected_rows):
        cells = [cell.strip() for cell in line.split('|')]
        assert cells == expected.split(',')
        assert [i for i, c in enumerate(line) if c == "|"] == separators


def test_cli_missing_file(tmp_path, monkeypatch, capsys):
    args = ['data_loader.py', str(tmp_path / 'missing.csv')]
    monkeypatch.setattr('sys.argv', args)
    assert main() == 1
    assert "не найден" in capsys.readouterr().out
