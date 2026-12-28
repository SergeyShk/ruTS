import bisect
from collections.abc import Generator
from itertools import islice
from pathlib import Path
from typing import Any

import numpy as np
from anyts.utils import load_once

from ..constants import DEFAULT_DATA_DIR, RU_VOWELS
from ..utils import normalize_yo
from .dataset import ArchiveDataset, check_limit

NAME = "stress_dict"
META = {
    "url": "https://github.com/Koziev/NLP_Datasets",
    "description": "Словарь ударений all_accents (Википедия, Викисловарь, грамматический словарь)",
    "author": "Козиев И.",
    "license": "CC0-1.0",
}
COMMIT = "95dcb28d77bae169faa3570697c67d0292c32a0d"
DOWNLOAD_URL = f"https://github.com/Koziev/NLP_Datasets/raw/{COMMIT}/Stress/all_accents.zip"
ARCHIVE = "all_accents.zip"
ARCHIVE_SHA256 = "83776e8c1dc1e1983a6b48987b7876ef6cc6f5d899bd303e21fa74f63e46cf9d"
FILENAME = "all_accents.tsv"
STRESS_MARK = "^"
CHUNK_SIZE = 1 << 24
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("dicts")
VOWELS = frozenset(letter.lower() for letter in RU_VOWELS)


class StressIndex:
    """
    Индекс файла словаря для двоичного поиска словоформ

    Описание:
        Двоичный поиск идет по байтам ключа строки (до табуляции) без декодирования:
        строки файла отсортированы по кодам символов, а порядок байтов UTF-8 совпадает
        с порядком кодов

    Аргументы:
        data (bytes): Содержимое файла словаря
    """

    def __init__(self, data: bytes) -> None:
        ends = _positions(data, ord("\n"))
        if not len(ends) or ends[-1] != len(data) - 1:
            ends = np.append(ends, len(data))
        starts = np.empty_like(ends)
        starts[0] = 0
        starts[1:] = ends[:-1] + 1
        # Первая табуляция каждой строки, у строки без табуляции - ее конец
        tabs = _positions(data, ord("\t"))
        tabs = np.append(tabs, len(data))[np.searchsorted(tabs, starts)]
        self.data = data
        self.starts = starts
        self.tabs = np.minimum(tabs, ends)
        self.ends = ends

    def __len__(self) -> int:
        return len(self.starts)

    def _key(self, position: int) -> bytes:
        return self.data[self.starts[position] : self.tabs[position]]

    def find(self, word: str) -> str | None:
        """
        Поиск словоформы

        Аргументы:
            word (str): Словоформа в нижнем регистре без ё

        Вывод:
            str|None: Запись словаря с меткой ударения, None если словоформы нет
        """
        key = word.encode("utf-8")
        position = bisect.bisect_left(range(len(self)), key, key=self._key)
        if position < len(self) and self._key(position) == key:
            return self.data[self.tabs[position] + 1 : self.ends[position]].decode("utf-8")
        return None


class StressDict(ArchiveDataset):
    """
    Класс для работы со словарем ударений Ильи Козиева (all_accents)

    Описание:
        1 680 535 словоформ с позицией основного ударения: данные Википедии
        и Викисловаря, дополненные формами по таблицам словоизменения грамматического
        словаря автора. У форм с подвижным ударением (реки́ - ре́ки, воды́ - во́ды)
        записан один из вариантов, омографы (за́мок - замо́к) даны одной строкой,
        буква ё заменена на е. Лицензия CC0
        При первом поиске словарь загружается в память (около 100 МБ) один раз
        на процесс. Ударения с поправками словаря расставляют word_stress и accentuate

    Ссылки:
        https://github.com/Koziev/NLP_Datasets#ударения

    Примеры использования:
    Загрузка и информация о словаре:
        >>> from ruts.datasets import StressDict
        >>> sd = StressDict()
        >>> sd.download()  # doctest: +SKIP
        >>> sd.info['license']
        'CC0-1.0'

    Поиск словоформы - номер ударного слога, считая с нуля:
        >>> sd.lookup('корова'), sd.lookup('ёжик'), sd.lookup('котоведение')
        (1, 0, None)
        >>> 'корова' in sd
        True

    Итерация по словарю:
        >>> for record in sd.get_records(limit=2):
        ...     print(record)
        {'word': '-де', 'stress': 0}
        {'word': '-ка', 'stress': 0}

    Аргументы:
        data_dir (str|Path): Путь к директории со словарем

    Методы:
        check_data: Проверка наличия файла словаря
        download: Загрузка словаря из сети
        lookup: Получение номера ударного слога словоформы
        get_texts: Получение словоформ словаря
        get_records: Получение записей словаря
    """

    name = NAME
    meta = META
    url = DOWNLOAD_URL
    archive = ARCHIVE
    checksum = ARCHIVE_SHA256
    filename = FILENAME
    default_dir = DEFAULT_DATASET_DIR
    command = f"ruts download {NAME}"
    _path: Path | None = None

    def download(self, *, force: bool = False) -> None:
        """
        Загрузка словаря из сети и извлечение файла

        Аргументы:
            force (bool): Загрузить словарь, даже если он уже загружен

        Исключения:
            DownloadError: Если архив не удалось загрузить или он дважды не прошел проверку
            DataFileError: Если проверенный архив не удалось извлечь
        """
        super().download(force=force)
        load_index.cache_clear()
        self._path = None

    def __iter__(self) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по словарю

        Вывод:
            generator[dict[str, object]]: Генератор записей словаря - словоформа
                и номер ударного слога (None, если ударение не указано)
        """
        self.check_data()
        with (self.dirpath / FILENAME).open(encoding="utf-8") as file:
            for line in file:
                word, _, accented = line.rstrip("\n").partition("\t")
                yield {"word": word, "stress": stress_from_accented(accented)}

    def get_records(self, *, limit: int | None = None) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей словаря

        Аргументы:
            limit (int): Количество записей

        Вывод:
            generator[dict[str, object]]: Генератор записей словаря

        Исключения:
            ParameterError: Если количество записей не целое неотрицательное число
        """
        check_limit(limit)
        yield from islice(self, limit)

    def get_texts(self, *, limit: int | None = None) -> Generator[str, None, None]:
        """
        Получение словоформ словаря

        Аргументы:
            limit (int): Количество словоформ

        Вывод:
            generator[str]: Генератор словоформ
        """
        for record in self.get_records(limit=limit):
            yield record["word"]

    def lookup(self, word: str) -> int | None:
        """
        Получение номера ударного слога словоформы

        Аргументы:
            word (str): Словоформа в любом регистре, с ё или без

        Вывод:
            int|None: Номер ударного слога с нуля, None если словоформы в словаре нет
                или ударение у нее не указано
        """
        accented = self._index.find(normalize_yo(word))
        if accented is None:
            return None
        return stress_from_accented(accented)

    @property
    def _index(self) -> StressIndex:
        """Индекс файла словаря; объект хранит только путь, чтобы индекс не попал в pickle"""
        if self._path is None:
            self.check_data()
            self._path = self.dirpath / FILENAME
        return load_index(self._path)

    def __len__(self) -> int:
        return len(self._index)

    def __contains__(self, word: object) -> bool:
        return isinstance(word, str) and self._index.find(normalize_yo(word)) is not None


def stress_from_accented(accented: str) -> int | None:
    """
    Номер ударного слога по записи словаря с меткой ударения

    Аргументы:
        accented (str): Словоформа с меткой ^ перед ударной гласной (кор^ова)

    Вывод:
        int|None: Номер ударного слога с нуля, None если метки нет
    """
    position = accented.find(STRESS_MARK)
    if position < 0:
        return None
    return sum(letter in VOWELS for letter in accented[:position])


def _positions(data: bytes, byte: int) -> np.ndarray:
    """
    Позиции байта в данных

    Описание:
        Маска сравнения строится кусками по CHUNK_SIZE байт, чтобы не удваивать память
    """
    positions = []
    for offset in range(0, len(data), CHUNK_SIZE):
        chunk = np.frombuffer(
            data, dtype=np.uint8, count=min(CHUNK_SIZE, len(data) - offset), offset=offset
        )
        positions.append(np.flatnonzero(chunk == byte).astype(np.int32) + offset)
    return np.concatenate(positions) if positions else np.zeros(0, dtype=np.int32)


@load_once
def load_index(filepath: Path) -> StressIndex:
    """
    Чтение файла словаря в индекс

    Аргументы:
        filepath (Path): Путь к файлу словаря

    Вывод:
        StressIndex: Индекс словаря
    """
    return StressIndex(filepath.read_bytes())
