import pytest


@pytest.fixture
def flight():
    columns = (
        "time", "latitude", "longitude", "altitude", "speed", "battery",
    )
    readings = [
        (100, 55, 37, -2, 0, 100),
        (103, 55, 37, 10, 9, 94),
        (112, 55, 37, -5, 2, 96),
        (118, 55, 37, -2, 0, 88),
    ]
    return [dict(zip(columns, row)) for row in readings]
