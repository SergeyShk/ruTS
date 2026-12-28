"""Без extra viz из тестов каталога идут только тесты подсветки: остальные рисуют графики"""

from importlib.util import find_spec

collect_ignore_glob = [] if find_spec("matplotlib") else ["test_[!h]*.py"]
