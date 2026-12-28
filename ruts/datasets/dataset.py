import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, ClassVar

import anyts.datasets
from anyts.datasets import Filter

from ..constants import CORE_MESSAGES, USER_AGENT
from ..utils import normalize_yo, with_core_messages

check_limit = with_core_messages(anyts.datasets.check_limit)
download_file = with_core_messages(anyts.datasets.download_file)
extract_archive = with_core_messages(anyts.datasets.extract_archive)
fetch_archive = with_core_messages(anyts.datasets.fetch_archive)
length_filters = with_core_messages(anyts.datasets.length_filters)
year_filters = with_core_messages(anyts.datasets.year_filters)
to_path = with_core_messages(anyts.datasets.to_path)


class Dataset(anyts.datasets.Dataset):
    """
    Абстрактный класс для работы с набором данных

    Аргументы:
        name (str): Наименование набора данных
        meta (dict): Справочная информация о наборе данных

    Методы:
        check_data: Проверка наличия всех необходимых директорий и файлов в наборе данных
        get_texts: Получение текстов (без заголовков) из набора данных
        get_records: Получение записей (с заголовками) из набора данных
        download: Загрузка набора данных из сети
    """

    __test__ = False
    repr_name = "Набор данных"
    name_key = "Наименование"


class ArchiveDataset(Dataset, anyts.datasets.ArchiveDataset):
    """
    Базовый класс набора данных в одном архиве

    Описание:
        Набор из многих файлов полон, если в каждой директории file_counts есть все
        файлы записей

    Аргументы:
        data_dir (str|Path): Путь к директории с набором данных; по умолчанию default_dir

    Методы:
        is_complete: Проверка, что все файлы набора данных на месте
        check_data: Проверка наличия всех необходимых директорий и файлов в наборе данных
        download: Загрузка набора данных из сети и извлечение файлов
    """

    user_agent = USER_AGENT
    messages = CORE_MESSAGES
    file_counts: ClassVar[Mapping[str, int]] = {}

    @property
    def dirpath(self) -> Path:
        """
        Директория файлов набора данных; файл словаря, который ruTS 1.0 извлекала прямо
        в data_dir, читается оттуда
        """
        dirpath = super().dirpath
        if self.filename and not (dirpath / self.filename).is_file():
            return self.data_dir if (self.data_dir / self.filename).is_file() else dirpath
        return dirpath

    def download(self, *, force: bool = False) -> None:
        """
        Загрузка набора данных из сети и извлечение файлов

        Аргументы:
            force (bool): Загрузить набор данных, даже если он уже загружен

        Исключения:
            DownloadError: Если архив не удалось загрузить или он дважды не прошел проверку
            DataFileError: Если проверенный архив не удалось извлечь
        """
        super().download(force=force)
        # Файл словаря 1.0 после извлечения нового больше не читается
        if self.filename and self.dirpath != self.data_dir:
            (self.data_dir / self.filename).unlink(missing_ok=True)

    def is_complete(self) -> bool:
        """
        Проверка, что все файлы набора данных на месте

        Вывод:
            bool: Результат проверки
        """
        if self.file_counts:
            return is_complete(self.dirpath, self.file_counts)
        return super().is_complete()


def substring_filter(field: str, value: str) -> Filter:
    """
    Фильтр записей по подстроке поля без учета регистра, буквы ё и пунктуации

    Аргументы:
        field (str): Наименование поля записи
        value (str): Искомая подстрока

    Вывод:
        Filter: Фильтр-предикат

    Исключения:
        ParameterError: Если подстрока не строка
    """
    return anyts.datasets.substring_filter(field, value, fold=normalize_yo, messages=CORE_MESSAGES)


_COAUTHORS = re.compile(r"\s+и\s+|\s*,\s*")


def name_filter(field: str, value: str) -> Filter:
    """
    Фильтр записей по имени человека в поле без учета регистра и буквы ё

    Описание:
        Поле с соавторами через «и» или запятую проходит по имени любого из них:
        «Вера Чаплина» находит «Г. Скребицкий и В. Чаплина»

    Аргументы:
        field (str): Наименование поля записи
        value (str): Имя или его часть

    Вывод:
        Filter: Фильтр-предикат

    Исключения:
        ParameterError: Если имя не строка
    """
    keep = anyts.datasets.name_filter(field, value, fold=normalize_yo, messages=CORE_MESSAGES)

    def keep_coauthor(record: dict[str, Any]) -> bool:
        if keep(record):
            return True
        names = _COAUTHORS.split(text) if isinstance(text := record[field], str) else []
        return len(names) > 1 and any(keep({field: name}) for name in names)

    return keep_coauthor


def is_numbered(path: Path) -> bool:
    """
    Проверка, что файл - запись набора данных, названная номером

    Аргументы:
        path (Path): Путь к файлу

    Вывод:
        bool: Результат проверки
    """
    return path.name.isdigit()


def is_complete(
    dirpath: Path, counts: Mapping[str, int], *, is_record: Callable[[Path], bool] = is_numbered
) -> bool:
    """
    Проверка, что в каждой директории набора данных есть все файлы записей

    Аргументы:
        dirpath (Path): Директория набора данных
        counts (Mapping[str, int]): Число файлов записей по пути директории внутри набора
        is_record (Callable[[Path], bool]): Предикат файла записи, по умолчанию is_numbered

    Вывод:
        bool: Результат проверки
    """
    for name, count in counts.items():
        path = dirpath.joinpath(name)
        if not path.is_dir() or sum(map(is_record, path.iterdir())) < count:
            return False
    return True
