import shutil
from pathlib import Path

import pytest

import ruts.datasets
from ruts.datasets import FreqDict, StressDict
from tests.datasets import test_freq2011, test_stress_dict
from tests.test_verse_stats import ROWS

DATA = Path(ruts.datasets.__file__).parent / "data"


@pytest.fixture(scope="session")
def bundled(tmp_path_factory):
    """Набор данных из его архива в репозитории, без сети"""

    def extract(dataset, module):
        path = tmp_path_factory.mktemp(module.NAME)
        shutil.copy(DATA / module.ARCHIVE, path / module.ARCHIVE)
        extracted = dataset(data_dir=path)
        extracted.download()
        return extracted

    return extract


@pytest.fixture(scope="session")
def dictionaries(tmp_path_factory):
    """Каталог с частотным словарем и словарем ударений из нескольких слов"""
    path = tmp_path_factory.mktemp("dicts")
    test_freq2011.write_dict(path)
    test_stress_dict.write_dict(path, sorted(ROWS))
    return path


@pytest.fixture(scope="session")
def freq_dict(dictionaries):
    return FreqDict(data_dir=dictionaries)


@pytest.fixture(scope="session")
def stress_dict(dictionaries):
    return StressDict(data_dir=dictionaries)


@pytest.fixture
def default_dictionaries(dictionaries, monkeypatch):
    """Словари тестов - те, что читают FreqDict() и StressDict()"""
    for cls in (FreqDict, StressDict):
        monkeypatch.setattr(cls, "default_dir", dictionaries)
