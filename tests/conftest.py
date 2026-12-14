import pytest


@pytest.fixture
def flight():
    location = dict(latitude=55, longitude=37)
    return [
        dict(location, time=100, altitude=-2, speed=0, battery=100),
        dict(location, time=103, altitude=10, speed=9, battery=94),
        dict(location, time=112, altitude=-5, speed=2, battery=96),
        dict(location, time=118, altitude=-2, speed=0, battery=88),
    ]
