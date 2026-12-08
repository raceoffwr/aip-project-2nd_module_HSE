"""Расчёт параметров полёта по измерениям из загрузчика CSV."""

from math import asin, cos, dist, hypot, isfinite, radians, sin, sqrt
from sys import float_info


EARTH_RADIUS_M = 6_371_000
LOCAL_FIELDS = {
    "time": "time_s",
    "altitude": "altitude_m",
    "speed": "speed_m_s",
    "battery": "battery_pct",
}


def measurement_values(points, field):
    """Извлекает числовой столбец, сохраняя порядок измерений.

    Args:
        points: Список словарей, по одному на каждое измерение.
        field: Имя числового поля, например `altitude`.

    Returns:
        Список чисел в единицах выбранного поля.

    Raises:
        ValueError: Поле отсутствует, значение некорректно или вне диапазона.
    """
    if points and isinstance(points[0], dict) and field not in points[0]:
        local_field = LOCAL_FIELDS.get(field)
        if local_field in points[0]:
            field = local_field
    values = []
    for index, point in enumerate(points, start=1):
        try:
            value = point[field]
        except (KeyError, TypeError) as error:
            message = f"Измерение {index}: нет поля {field}."
            raise ValueError(message) from error
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Измерение {index}: {field} должно быть числом.")
        if not -float_info.max <= value <= float_info.max:
            raise ValueError(f"Измерение {index}: {field} вне диапазона.")
        if field == "latitude" and not -90 <= value <= 90:
            raise ValueError(f"Измерение {index}: широта вне диапазона ±90°.")
        if field == "longitude" and not -180 <= value <= 180:
            raise ValueError(f"Измерение {index}: долгота вне диапазона ±180°.")
        if field in ("speed", "speed_m_s") and value < 0:
            raise ValueError(f"Измерение {index}: скорость меньше нуля.")
        if field in ("battery", "battery_pct") and not 0 <= value <= 100:
            raise ValueError(f"Измерение {index}: заряд вне границ 0–100 %.")
        values.append(value)
    return values


def measurement_times(points):
    """Проверяет, что запись содержит хотя бы один интервал времени.

    Args:
        points: Список измерений с полем `time` в секундах.

    Returns:
        Список исходных отметок времени в секундах.

    Raises:
        ValueError: Точек меньше двух, время некорректно или не возрастает.
    """
    if len(points) < 2:
        raise ValueError("Для анализа нужны хотя бы два измерения.")
    times = measurement_values(points, "time")
    for previous, current in zip(times, times[1:]):
        if current <= previous:
            raise ValueError("Время измерений должно строго возрастать.")
    return times


def _geographic_segment(start, end):
    """Вычисляет длину воздушного участка с учётом перепада высоты.

    Args:
        start: Широта, долгота (градусы) и высота (метры) первой точки.
        end: Те же три координаты второй точки.

    Returns:
        Длина участка в метрах. Земля считается сферой.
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
    """Суммирует длины трёхмерных отрезков между соседними точками.

    Args:
        points: Список измерений с широтой latitude, долготой longitude
            (градусы) и высотой altitude (метры), в порядке полёта.
            Для локальной записи также допустимы x_m, y_m и altitude_m.

    Returns:
        Пройденное расстояние в метрах.

    Raises:
        ValueError: Точек меньше двух, координаты некорректны или длина
            пути слишком велика для представления числом с плавающей точкой.
    """
    if len(points) < 2:
        raise ValueError("Для расчёта пути нужны хотя бы два измерения.")
    first = points[0]
    if isinstance(first, dict) and ("x_m" in first or "y_m" in first):
        fields = ("x_m", "y_m", "altitude_m")
        segment_length = dist
    else:
        fields = ("latitude", "longitude", "altitude")
        segment_length = _geographic_segment
    columns = [measurement_values(points, field) for field in fields]
    positions = list(zip(*columns))
    distance = 0.0
    for start, end in zip(positions, positions[1:]):
        distance += segment_length(start, end)
    if not isfinite(distance):
        raise ValueError("Длина пути слишком велика для расчёта.")
    return distance


def calculate_metrics(points):
    """Вычисляет показатели для отчёта о полёте.

    Args:
        points: Список измерений в порядке возрастания времени. Поля —
            time (с), latitude и longitude (градусы), altitude (м),
            speed (м/с) и battery (заряд в процентах от 0 до 100).

    Returns:
        Словарь чисел для JSON. distance_m — длина пути, duration_s —
        длительность, average_speed_m_s — путь за единицу времени,
        max_speed_m_s — наибольшая измеренная скорость. min_altitude_m
        и max_altitude_m — крайние высоты. battery_used_pp — разность
        начального и конечного заряда в процентных пунктах.

    Raises:
        ValueError: Запись слишком короткая, нарушен порядок времени,
            отсутствует поле, исходное или рассчитанное значение
            выходит за допустимые пределы.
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
