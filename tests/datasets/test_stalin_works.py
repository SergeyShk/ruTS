import shutil
from pathlib import Path

import anyts.datasets as dataset_module
import pytest

from ruts.datasets import stalin_works as stalin_works_module
from ruts.datasets.stalin_works import StalinWorks
from ruts.exceptions import DownloadError, ParameterError

BUNDLED_ARCHIVE = (
    Path(__file__).parents[2] / "ruts" / "datasets" / "data" / stalin_works_module.ARCHIVE
)


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    dataset = StalinWorks(data_dir=tmp_path_factory.mktemp("ruts_data_sw"))
    # В репозитории архив лежит рядом с кодом, сеть не нужна
    shutil.copy(BUNDLED_ARCHIVE, dataset._filepath)
    dataset.download()
    return dataset


@pytest.mark.network
def test_download(tmp_path):
    dataset = StalinWorks(data_dir=tmp_path)
    dataset.download()
    assert not dataset._filepath.exists()
    assert dataset.check_data()


def test_download_extracts_existing_archive(tmp_path):
    dataset = StalinWorks(data_dir=tmp_path)
    shutil.copy(BUNDLED_ARCHIVE, dataset._filepath)
    dataset.download()
    assert dataset.check_data()
    assert not dataset._filepath.exists()


def test_download_replaces_broken_archive(tmp_path, monkeypatch):
    dataset = StalinWorks(data_dir=tmp_path)
    dataset._filepath.write_bytes(b"\x00" * 40)
    calls = []

    def fake_download(url, dirpath, filename, force=False, user_agent=None, messages=None):
        calls.append(force)
        if not force and (Path(dirpath) / filename).is_file():
            return ""
        shutil.copy(BUNDLED_ARCHIVE, Path(dirpath) / filename)
        return str(Path(dirpath) / filename)

    monkeypatch.setattr(dataset_module, "download_file", fake_download)
    dataset.download()
    assert calls == [False, True]
    assert dataset.check_data()
    other = StalinWorks(data_dir=tmp_path / "other")
    other._filepath.parent.mkdir()
    other._filepath.write_bytes(b"\x00" * 40)

    def broken_download(url, dirpath, filename, force=False, user_agent=None, messages=None):
        path = Path(dirpath) / filename
        if not force and path.is_file():
            return ""
        path.write_bytes(b"\x00" * 40)
        return str(path)

    monkeypatch.setattr(dataset_module, "download_file", broken_download)
    with pytest.raises(DownloadError):
        other.download()


def test_oserror():
    dataset = StalinWorks(data_dir="/tmp")
    with pytest.raises(OSError):
        _ = list(dataset.get_texts())


def test_get_texts(dataset):
    for text in dataset.get_texts(limit=2):
        assert isinstance(text, str)


@pytest.mark.parametrize("limit", [1, 5, 10])
def test_get_texts_limit(dataset, limit):
    assert sum(1 for _ in dataset.get_texts(limit=limit)) == limit


@pytest.mark.parametrize("min_len", [100, 200, 1000])
def test_get_texts_min_len(dataset, min_len):
    assert all(len(text) >= min_len for text in dataset.get_texts(min_len=min_len, limit=5))


@pytest.mark.parametrize("max_len", [250, 500, 1000])
def test_get_texts_max_len(dataset, max_len):
    assert all(len(text) <= max_len for text in dataset.get_texts(max_len=max_len, limit=1))


def test_get_records(dataset):
    fields = ["volume", "year", "type", "is_translation", "source", "subject", "topic"]
    for record in dataset.get_records(limit=2):
        assert isinstance(record, dict)
        assert all(field in record for field in fields)


@pytest.mark.parametrize("volume, expected", [(1, 62), (5, 63), (10, 38)])
def test_get_records_volume(dataset, volume, expected):
    records = list(dataset.get_records(volume=volume))
    assert len(records) == expected


@pytest.mark.parametrize("year, expected", [(1917, 124), (1937, 14), (1945, 22)])
def test_get_records_year(dataset, year, expected):
    records = list(dataset.get_records(year=year))
    assert len(records) == expected


@pytest.mark.parametrize(
    "text_type, expected", [("Доклад", 367), ("Письмо", 101), ("Телеграмма", 20)]
)
def test_get_records_text_type(dataset, text_type, expected):
    records = list(dataset.get_records(text_type=text_type))
    assert len(records) == expected


@pytest.mark.parametrize("is_translation, expected", [(True, 63), (False, 1180)])
def test_get_records_is_translation(dataset, is_translation, expected):
    records = list(dataset.get_records(is_translation=is_translation))
    assert len(records) == expected


@pytest.mark.parametrize(
    "source, expected", [("Правда", 704), ("Большевик", 49), ("Коммунист", 42)]
)
def test_get_records_source(dataset, source, expected):
    records = list(dataset.get_records(source=source))
    assert len(records) == expected


@pytest.mark.parametrize(
    "subject, expected", [("Съезд", 161), ("Интервью", 3), ("Приветствие", 20)]
)
def test_get_records_subject(dataset, subject, expected):
    records = list(dataset.get_records(subject=subject))
    assert len(records) == expected


@pytest.mark.parametrize("topic, expected", [("I", 330), ("2", 38), ("Доклад", 18)])
def test_get_records_topic(dataset, topic, expected):
    records = list(dataset.get_records(topic=topic))
    assert len(records) == expected


@pytest.mark.parametrize(
    "bad_filter",
    [
        {"volume": 0},
        {"volume": 99},
        {"text_type": "Фильм"},
        {"min_len": 0},
        {"min_len": -1},
        {"max_len": -1},
        {"min_len": 10, "max_len": 5},
        {"limit": -1},
    ],
)
def test_bad_filters(dataset, bad_filter):
    with pytest.raises(ValueError):
        list(dataset.get_texts(**bad_filter))


def test_bad_filters_error_type(dataset):
    with pytest.raises(ParameterError):
        list(dataset.get_records(volume=0))


def test_records_order(dataset):
    numbers = [int(record["file"].name) for record in dataset.get_records(volume=1)]
    assert numbers == sorted(numbers)
    assert numbers[:3] == [1, 2, 3]


def test_header_with_colon(dataset):
    record = next(
        record
        for record in dataset
        if record["file"].parent.name == "volume_3" and record["file"].name == "11"
    )
    assert record["subject"].startswith("О временном правительстве: Речь на митинге")
    assert list(dataset.get_records(source='Книга "Сталин: правда и ложь"', limit=1))


def test_empty_header_field(dataset):
    assert any(record["topic"] == "" for record in dataset.get_records(volume=1))


@pytest.mark.parametrize(
    "subject, expected", [("Две схватки (по поводу 9 января)", 2), ("(", 339), (".", 662)]
)
def test_subject_escaped(dataset, subject, expected):
    assert len(list(dataset.get_records(subject=subject))) == expected


def test_subject_case_insensitive(dataset):
    assert len(list(dataset.get_records(subject="съезд"))) == 161
