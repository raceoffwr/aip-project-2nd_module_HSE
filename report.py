"""Поиск аномалий и вывод отчёта о полёте."""

import json
from decimal import Decimal
from math import isfinite
from pathlib import Path

from metrics import calculate_metrics, measurement_times, measurement_values


METRIC_LABELS = {
    "distance_m": "Длина пути, м",
    "duration_s": "Длительность, с",
    "average_speed_m_s": "Средняя скорость, м/с",
    "max_speed_m_s": "Максимальная скорость, м/с",
    "min_altitude_m": "Минимальная высота, м",
    "max_altitude_m": "Максимальная высота, м",
    "battery_used_pp": "Расход батареи, п. п.",
}

FIELDS = {"speed": ("Скорость", "м/с"), "altitude": ("Высота", "м")}


def find_anomalies(points, speed_threshold, altitude_threshold):
    """Ищет скачки между соседними измерениями в обоих направлениях.

    :param points: Измерения с полями time (с), speed (м/с), altitude (м).
    :param speed_threshold: Допустимое изменение скорости в м/с.
    :param altitude_threshold: Допустимое изменение высоты в м.
    :returns: Список событий по времени. В каждом есть поле (field),
        начало и конец интервала в секундах (start_time, end_time),
        значения до и после (before, after) и разность со знаком (change).
    :raises ValueError: Неверные измерения, порог или слишком большой скачок.
    """
    limits = {"speed": speed_threshold, "altitude": altitude_threshold}
    for field, limit in limits.items():
        if type(limit) not in (int, float) or not isfinite(limit) or limit < 0:
            raise ValueError(f"Порог {field} должен быть числом от нуля.")

    times = measurement_times(points)
    values = {key: measurement_values(points, key) for key in limits}
    events = []
    for i in range(1, len(times)):
        for field, limit in limits.items():
            before = values[field][i - 1]
            after = values[field][i]
            # В десятичной записи 1.1 - 1.0 ровно 0.1 и не превышает порог 0.1.
            change = Decimal(str(after)) - Decimal(str(before))
            if abs(change) <= Decimal(str(limit)):
                continue
            if not isfinite(float(change)):
                raise ValueError("Слишком большое изменение показателя.")
            events.append({
                "field": field,
                "start_time": times[i - 1],
                "end_time": times[i],
                "before": before,
                "after": after,
                "change": float(change),
            })
    return events


def build_report(points, speed_threshold, altitude_threshold):
    """Собирает единый отчёт для консоли и файла.

    :param points: Список измерений из load_flight_data.
    :param speed_threshold: Порог скорости в м/с.
    :param altitude_threshold: Порог высоты в м.
    :returns: Словарь с результатом calculate_metrics (metrics), порогами
        speed и altitude (thresholds) и событиями find_anomalies (anomalies).
    :raises ValueError: Неверные измерения или пороги.
    """
    return {
        "metrics": calculate_metrics(points),
        "thresholds": {
            "speed": speed_threshold,
            "altitude": altitude_threshold,
        },
        "anomalies": find_anomalies(
            points, speed_threshold, altitude_threshold
        ),
    }


def print_report(report):
    """Выводит параметры полёта и все найденные скачки.

    :param report: Словарь из build_report.
    :returns: None.
    """
    print("Параметры полёта")
    for key, label in METRIC_LABELS.items():
        print(f"{label}: {report['metrics'][key]:.2f}")

    events = report["anomalies"]
    print(f"Обнаружено аномалий: {len(events)}")
    for event in events:
        label, unit = FIELDS[event["field"]]
        print(
            f"{event['start_time']}–{event['end_time']} с. "
            f"{label}: {event['before']} → {event['after']} {unit} "
            f"({event['change']:+} {unit})"
        )


def save_report(report, path):
    """Сохраняет отчёт в JSON и создаёт недостающие папки.

    :param report: Словарь из build_report.
    :param path: Путь к файлу отчёта.
    :returns: None.
    :raises OSError: Не удалось создать папку или записать файл.
    :raises ValueError: Отчёт содержит бесконечность или NaN.
    """
    content = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + "\n", encoding="utf-8")
