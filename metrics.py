"""Расчёт параметров полёта по измерениям из загрузчика CSV."""

from math import asin, cos, hypot, isfinite, radians, sin, sqrt
from sys import float_info


EARTH_RADIUS_M = 6_371_000
FIELD_LIMITS = {
    "latitude": (-90, 90),
    "longitude": (-180, 180),
    "speed": (0, float_info.max),
    "battery": (0, 100),
}


def measurement_values(points, field):
    """Извлекает числовой столбец в исходном порядке измерений.

    :param points: Список измерений из загрузчика CSV.
    :param field: Имя столбца, например altitude.
    :returns: Список значений в единицах выбранного столбца.
    :raises ValueError: Поле отсутствует или значение некорректно.
    """
    low, high = FIELD_LIMITS.get(field, (-float_info.max, float_info.max))
    values = []
    for index, point in enumerate(points, start=1):
        try:
            value = point[field]
        except (KeyError, TypeError) as error:
            raise ValueError(f"Измерение {index}: нет поля {field}") from error
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Измерение {index}: {field} должно быть числом.")
        if not low <= value <= high:
            raise ValueError(f"Измерение {index}: {field} вне диапазона.")
        values.append(value)
    return values


def measurement_times(points):
    """Проверяет порядок измерений.

    :param points: Список измерений с полем time в секундах.
    :returns: Список исходных отметок времени в секундах.
    :raises ValueError: Точек меньше двух или время некорректно.
    """
    if len(points) < 2:
        raise ValueError("Для анализа нужны хотя бы два измерения.")
    times = measurement_values(points, "time")
    for previous, current in zip(times, times[1:]):
        if current <= previous:
            raise ValueError("Время измерений должно строго возрастать.")
    return times


def _geographic_segment(start, end):
    """Вычисляет длину одного участка с учётом перепада высоты.

    :param start: Широта, долгота (градусы) и высота (метры) первой точки.
    :param end: Те же три координаты второй точки.
    :returns: Длина участка в метрах для сферической модели Земли.
    """
    lat1, lon1, height1 = start
    lat2, lon2, height2 = end
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    # Формула гаверсинусов для расстояния по поверхности сферы.
    a = (sin(delta_lat / 2) ** 2
         + cos(radians(lat1)) * cos(radians(lat2)) * sin(delta_lon / 2) ** 2)
    angle = 2 * asin(sqrt(min(1.0, a)))
    return hypot(EARTH_RADIUS_M * angle, height2 - height1)


def flight_distance(points):
    """Суммирует длины участков между соседними точками.

    :param points: Измерения в порядке полёта с полями latitude,
        longitude (градусы) и altitude (метры).
    :returns: Пройденное расстояние в метрах.
    :raises ValueError: Недостаточно точек, ошибка координат или переполнение.
    """
    if len(points) < 2:
        raise ValueError("Для расчёта пути нужны хотя бы два измерения.")
    latitudes = measurement_values(points, "latitude")
    longitudes = measurement_values(points, "longitude")
    heights = measurement_values(points, "altitude")
    positions = list(zip(latitudes, longitudes, heights))
    distance = 0.0
    for start, end in zip(positions, positions[1:]):
        distance += _geographic_segment(start, end)
    if not isfinite(distance):
        raise ValueError("Длина пути слишком велика для расчёта.")
    return distance


def calculate_metrics(points):
    """Рассчитывает семь показателей для JSON-отчёта.

    :param points: Измерения по возрастанию time (с). Остальные поля —
        latitude и longitude (градусы), altitude (м), speed (м/с), battery (%).
    :returns: Словарь: distance_m — путь, duration_s — длительность,
        average_speed_m_s — путь за единицу времени, max_speed_m_s — пик
        измеренной скорости, min_altitude_m и max_altitude_m — крайние высоты,
        battery_used_pp — разность начального и конечного заряда в п. п.
    :raises ValueError: Некорректная запись или переполнение при расчёте.
    """
    times = measurement_times(points)
    duration = times[-1] - times[0]
    if duration > float_info.max:
        raise ValueError("Длительность полёта слишком велика для расчёта.")
    distance = flight_distance(points)
    average_speed = distance / duration
    if not isfinite(average_speed):
        raise ValueError("Средняя скорость слишком велика для расчёта.")
    speeds = measurement_values(points, "speed")
    heights = measurement_values(points, "altitude")
    battery = measurement_values(points, "battery")
    return {
        "distance_m": distance,
        "duration_s": duration,
        "average_speed_m_s": average_speed,
        "max_speed_m_s": max(speeds),
        "min_altitude_m": min(heights),
        "max_altitude_m": max(heights),
        "battery_used_pp": battery[0] - battery[-1],
    }
