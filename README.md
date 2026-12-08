# data_loader.py

Модуль читает CSV с данными о полёте, проверяет его и отдаёт
список словарей. Расчёты, аномалии и JSON — не его работа.

## Формат файла

```
time,latitude,longitude,altitude,speed,battery
0,55.75,37.61,1.5,0,100
0.5,55.75,37.61,2,2.5,99.5
```

Лишние столбцы можно. Разделитель `,` или `;` (как в Excel).
Строки, начинающиеся с `#`, считаются комментариями и пропускаются.

## Как пользоваться

```bash
pip install -r requirements.txt
pytest
python data_loader.py examples/flight.csv
```

Из кода:

```python
from data_loader import load_flight_data

rows = load_flight_data("examples/flight.csv")
print(rows[0]["speed"])
```

`load_as_columns("examples/flight.csv")` вернёт словарь списков —
удобно для графиков.

## Что проверяется

| Столбец | Правило |
|---|---|
| `time` | `>= 0`, строго растёт |
| `latitude` | от -90 до 90 |
| `longitude` | от -180 до 180 |
| `altitude` | любое конечное число |
| `speed` | `>= 0` |
| `battery` | от 0 до 100 |

`NaN` и `inf` запрещены везде. Высота ниже нуля разрешена:
в требованиях нет нижней границы, а у генератора бывает шум.

## Ошибки

Все ошибки — это `FlightDataError` с текстом, где указан номер
строки и столбец. Ловить её нужно так:

```python
from data_loader import FlightDataError, load_flight_data

try:
    rows = load_flight_data(path)
except FlightDataError as error:
    print(f"Плохой файл: {error}")
```

## Функции

| Функция | Что делает |
|---|---|
| `load_flight_data` | главная: путь → список словарей |
| `load_as_columns` | путь → словарь списков |
| `read_csv` | путь → заголовок и строки |
| `read_table` | читает CSV с учётом разделителя |
| `check_file` | проверяет, что файл есть и не пустой |
| `normalize_header` | ` Time ` → `time` |
| `find_columns` | ищет номера столбцов |
| `find_delimiter` | выбирает `,` или `;` |
| `is_empty_row` | строка без значений |
| `is_comment_row` | строка на `#` |
| `parse_number` | текст → число |
| `parse_row` | строка → словарь |
| `check_width` | число ячеек = числу столбцов |
| `check_range` | одно число в границах |
| `check_values` | диапазоны значений |
| `check_time` | время растёт |
| `get_column` | один столбец из списка строк |
| `format_number` | `100.0` → `100` |
| `format_row` | строка → текст |
| `print_preview` | печать первых строк |
| `print_summary` | количество и границы времени |
| `check_limit` | проверка `--limit` |
| `main` | запуск из консоли |

## Договорённость с командой

Павел и Данил получают `list[dict[str, float]]` с ключами
`time`, `latitude`, `longitude`, `altitude`, `speed`, `battery`.
Если нужна другая форма — согласовать до сдачи.

## Цифры для защиты

- 156 значимых строк кода (без пустых, комментариев и докстрингов);
- 23 функции;
- 101 тест;
- `pycodestyle` без замечаний.
