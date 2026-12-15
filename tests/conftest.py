import pytest

from generate_demo import main as demo_main


@pytest.fixture
def flight():
    location = dict(latitude=55, longitude=37)
    return [
        dict(location, time=100, altitude=-2, speed=0, battery=100),
        dict(location, time=103, altitude=10, speed=9, battery=94),
        dict(location, time=112, altitude=-5, speed=2, battery=96),
        dict(location, time=118, altitude=-2, speed=0, battery=88),
    ]


@pytest.fixture
def create_demo(tmp_path):
    """Возвращает функцию для создания временного CSV с заданными опциями."""
    def create(*options):
        path = tmp_path / "данные" / "полёт.csv"
        assert demo_main([str(path), *options]) == 0
        return path

    return create