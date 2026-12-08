import pytest


@pytest.fixture
def flight():
    columns = (
        "time_s", "x_m", "y_m", "altitude_m", "speed_m_s", "battery_pct",
    )
    readings = [
        (100, 0, 0, -2, 0, 100),
        (103, 3, 4, 10, 9, 94),
        (112, 3, 4, -2, 2, 96),
        (118, 0, 0, -2, 0, 88),
    ]
    return [dict(zip(columns, row)) for row in readings]
