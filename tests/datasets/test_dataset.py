import os
import shutil
import subprocess
import sys
from pathlib import Path

import anyts.datasets
import pytest

from ruts import datasets
from ruts.datasets import (
    SovChLit,
    StalinWorks,
    TextsByGrade,
    poetry_corpus,
    sov_chrest_lit,
    stalin_works,
    texts_by_grade,
)
from ruts.datasets.dataset import Dataset, name_filter, substring_filter
from ruts.exceptions import DataFileError, DatasetNotFoundError, DownloadError, ParameterError

ROOT = Path(__file__).parents[2]
BUNDLED_DIR = ROOT / "ruts" / "datasets" / "data"


class TestErrorDataset(Dataset):
    def __init__(self, name, meta):
        super().__init__(name, meta=meta)


class TestDataset(Dataset):
    def __init__(self, name, meta):
        super().__init__(name, meta=meta)

    def __iter__(self):
        super().__iter__()

    def check_data(self):
        super().check_data()

    def get_texts(self, *args):
        super().get_texts()

    def get_records(self, *args):
        super().get_records()

    def download(self):
        super().download()


@pytest.fixture(scope="module")
def dataset():
    return TestDataset("test", {"a": 1, "b": 2})


def test_iter_non_implement_error(dataset):
    with pytest.raises(NotImplementedError):
        dataset.__iter__()


def test_repr(dataset):
    assert dataset.__repr__() == "Набор данных('test')"


def test_info(dataset):
    assert list(dataset.info.keys()) == ["Наименование", "a", "b"]


def test_type_error():
    with pytest.raises(TypeError):
        TestErrorDataset("", {})


@pytest.mark.parametrize(
    "name", ["__iter__", "check_data", "get_texts", "get_records", "download"]
)
def test_methods(dataset, name):
    assert hasattr(dataset, name)
    with pytest.raises(NotImplementedError):
        getattr(dataset, name)()


def test_data_directory_of_the_environment(tmp_path):
    """Относительный путь считается от каталога, в котором пакет импортировали"""
    code = (
        "import os;"
        "from ruts.datasets import FreqDict, SovChLit;"
        "os.chdir('..');"
        "print(FreqDict().data_dir);"
        "print(SovChLit().data_dir)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        cwd=tmp_path,
        env={**os.environ, "RUTS_DATA_DIR": "data", "PYTHONPATH": str(ROOT)},
    )
    data = (tmp_path / "data").resolve()
    assert result.stdout.splitlines() == [str(data / "dicts"), str(data / "texts")]


def test_substring_filter_folds_case_yo_and_hyphens():
    match = substring_filter("author", "федор")
    assert match({"author": "Фёдор Достоевский"})
    assert substring_filter("author", "ФЁДОР")({"author": "Федор Сологуб"})
    # Неразрывный дефис заглавий StalinWorks находится обычным
    title = {"title": "Российская социал\u2011демократическая партия и её ближайшие задачи"}
    assert substring_filter("title", "социал-демократическая")(title)
    assert not match({"author": None})
    # й - отдельная буква, а не и с диакритикой
    assert not substring_filter("author", "николаи")({"author": "Николай Некрасов"})
    with pytest.raises(ParameterError):
        substring_filter("author", 42)


def test_name_filter_finds_a_coauthor():
    match = name_filter("author", "Вера Чаплина")
    assert match({"author": "Г. Скребицкий и В. Чаплина"})
    assert match({"author": "Г. Скребицкий, В. Чаплина"})
    assert not match({"author": "Г. Скребицкий"})
    assert not match({"author": None})
    # Имя одного соавтора и фамилия другого - не имя человека
    assert not name_filter("author", "Вера Скребицкий")({"author": "Г. Скребицкий и В. Чаплина"})


def test_downloads_send_the_user_agent_of_ruts(tmp_path, monkeypatch):
    agents = []

    def fake_download(url, dirpath, filename=None, force=False, user_agent=None, messages=None):
        agents.append(user_agent)
        raise DownloadError("Нет сети")

    for module in (anyts.datasets, poetry_corpus):
        monkeypatch.setattr(module, "download_file", fake_download)
    names = datasets.__all__
    for name in names:
        with pytest.raises(DownloadError):
            getattr(datasets, name)(data_dir=tmp_path).download()
    assert agents == ["ruTS"] * len(names)


@pytest.mark.parametrize(
    ("module", "dataset_class"),
    [(sov_chrest_lit, SovChLit), (stalin_works, StalinWorks), (texts_by_grade, TextsByGrade)],
)
def test_incomplete_dataset_is_extracted_again(tmp_path, module, dataset_class):
    dataset = dataset_class(data_dir=tmp_path)
    shutil.copy(BUNDLED_DIR / module.ARCHIVE, tmp_path / module.ARCHIVE)
    dataset.download()
    assert sum(1 for _ in dataset) == sum(module.FILE_COUNTS.values())
    # Директории уровней остаются, как после очистки временных файлов системой
    files = sorted(path for path in dataset.dirpath.rglob("*") if path.is_file())
    files[0].unlink()
    with pytest.raises(DatasetNotFoundError, match="неполон"):
        dataset.check_data()
    for path in files[1:]:
        path.unlink()
    with pytest.raises(DatasetNotFoundError):
        list(dataset.get_texts())
    # Архив после извлечения удален, без копии набор загружался бы из сети
    shutil.copy(BUNDLED_DIR / module.ARCHIVE, tmp_path / module.ARCHIVE)
    dataset.download()
    assert sum(1 for _ in dataset) == sum(module.FILE_COUNTS.values())


@pytest.mark.parametrize(
    "module, cls",
    [
        (sov_chrest_lit, SovChLit),
        (stalin_works, StalinWorks),
        (texts_by_grade, TextsByGrade),
    ],
)
def test_broken_record(bundled, module, cls):
    """Файл записи без заголовка - ошибка файла данных"""
    dataset = bundled(cls, module)
    Path(next(iter(dataset))["file"]).write_text("Текст", encoding="utf-8")
    with pytest.raises(DataFileError, match="Не удалось извлечь записи"):
        list(dataset)
