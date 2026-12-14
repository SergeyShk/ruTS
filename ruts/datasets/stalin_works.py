from collections.abc import Generator
from itertools import islice
from pathlib import Path
from typing import Any

from anyts.datasets import Filters

from ..constants import DEFAULT_DATA_DIR, USER_AGENT
from ..exceptions import DataFileError, DatasetNotFoundError, ParameterError
from .dataset import (
    Dataset,
    check_limit,
    fetch_archive,
    is_complete,
    is_numbered,
    length_filters,
    substring_filter,
    to_path,
)

NAME = "stalin_works"
META = {
    "url": "https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/JMPSDM",
    "description": "Полное собрание сочинений И.В. Сталина",
    "author": "Шкарин С.С.",
}
VERSION = 1
ARCHIVE = f"{NAME}_v{VERSION}.tar.xz"
# Коммит архива: новый архив в master не ломает выпущенные версии
COMMIT = "bf6b045470904e7737155a9a29bb3502647ea298"
DOWNLOAD_URL = f"https://github.com/SergeyShk/ruTS/raw/{COMMIT}/ruts/datasets/data/{ARCHIVE}"
ARCHIVE_SHA256 = "124e9c45c486ab913af8a60c283e77ad5151f27151ce37c8eba0d5fd688b064b"
TEXT_TYPES = [
    "Протокол",
    "Прошение",
    "Стихотворение",
    "Телеграмма",
    "Доклад",
    "Приказ",
    "Статья",
    "Выступление",
    "Беседа",
    "Записка",
    "Отчет",
    "Письмо",
    "Брошюра",
    "Прокламация",
    "Постановление",
    "Резолюция",
    "Комментарий",
]
# Опубликованный архив не меняется, неполный набор узнается по числу файлов
FILE_COUNTS = {
    "volume_1": 62,
    "volume_2": 86,
    "volume_3": 118,
    "volume_4": 151,
    "volume_5": 63,
    "volume_6": 63,
    "volume_7": 70,
    "volume_8": 82,
    "volume_9": 72,
    "volume_10": 38,
    "volume_11": 60,
    "volume_12": 55,
    "volume_13": 80,
    "volume_14": 88,
    "volume_15": 95,
    "volume_16": 60,
}
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("texts")


class StalinWorks(Dataset):
    """
    Класс для работы с набором данных полного собрания сочинений И.В. Сталина

    Описание:
        1 243 текста 16 основных томов оцифрованного полного собрания сочинений
        И.В. Сталина - произведения 1901-1952 годов, 8 млн символов

    Ссылки:
        https://dataverse.harvard.edu/file.xhtml?fileId=4623793&version=DRAFT
        https://ruslit.traumlibrary.net/page/stalin.html

    Примеры использования:
    Информация о наборе данных:
        >>> from pprint import pprint
        >>> from ruts.datasets import StalinWorks
        >>> sw = StalinWorks()
        >>> pprint(sw.info)
        {'author': 'Шкарин С.С.',
         'description': 'Полное собрание сочинений И.В. Сталина',
         'url': 'https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/JMPSDM',
         'Наименование': 'stalin_works'}

    Итерация по набору данных:
        >>> for record in sw.get_records(year=1937, text_type='Письмо', limit=1):
        ...     pprint(record)
        {'file': ...Path('.../texts/stalin_works_v1/volume_14/59'),
         'id': 'volume_14/59',
         'is_translation': False,
         'source': 'Книга "Иосиф Сталин в объятиях семьи"',
         'text': 'Маме – моей привет!...',
         'title': 'Письмо матери 10 марта 1937 года',
         'topic': '',
         'type': 'Письмо',
         'volume': 14,
         'year': 1937}

    Аргументы:
        data_dir (str|Path): Путь к директории с набором данных

    Атрибуты:
        labels (tuple[str]): Кортеж номеров томов

    Методы:
        check_data: Проверка наличия всех необходимых директорий и файлов в наборе данных
        download: Загрузка набора данных из сети
        get_texts: Получение текстов (без заголовков) из набора данных
        get_records: Получение записей (с заголовками) из набора данных
    """

    def __init__(self, *, data_dir: str | Path = DEFAULT_DATASET_DIR) -> None:
        super().__init__(NAME, meta=META)
        self.data_dir = to_path(data_dir).resolve()
        self.labels = tuple(f"volume_{i}" for i in range(1, 17))
        self._filepath = self.data_dir.joinpath(ARCHIVE)
        self._dirpath = self.data_dir.joinpath(f"{NAME}_v{VERSION}")

    @property
    def filepath(self) -> str | None:
        """
        Путь к каталогу текстов набора данных; None, пока набор не загружен
        """
        return str(self._dirpath) if is_complete(self._dirpath, FILE_COUNTS) else None

    def check_data(self) -> bool:
        """
        Проверка наличия всех необходимых директорий и файлов в наборе данных

        Вывод:
            bool: Результат проверки

        Исключения:
            DatasetNotFoundError: Если набор данных не обнаружен или неполон
        """
        if not is_complete(self._dirpath, FILE_COUNTS):
            msg = (
                f"Набор данных {NAME} не обнаружен или неполон\n"
                "Загрузите его, выполнив команды:\n"
                ">>> sw = StalinWorks()\n"
                ">>> sw.download()"
            )
            raise DatasetNotFoundError(msg)
        return True

    def download(self, *, force: bool = False) -> None:
        """
        Загрузка набора данных из сети и извлечение файлов

        Описание:
            Поврежденный архив загружается заново один раз; если архив уже есть,
            а набор неполон, архив извлекается заново. Извлеченный архив удаляется;
            без него недостающие файлы загружаются заново

        Аргументы:
            force (bool): Загрузить набор данных, даже если он уже загружен

        Исключения:
            DownloadError: Если архив не удалось загрузить или он дважды не прошел проверку
            DataFileError: Если проверенный архив не удалось извлечь
        """
        missing = not is_complete(self._dirpath, FILE_COUNTS)
        fetch_archive(
            DOWNLOAD_URL,
            self._filepath,
            ARCHIVE_SHA256,
            missing,
            force=force,
            user_agent=USER_AGENT,
        )
        self.check_data()

    def get_texts(
        self,
        *,
        volume: int | None = None,
        year: int | None = None,
        text_type: str | None = None,
        is_translation: bool | None = None,
        source: str | None = None,
        title: str | None = None,
        topic: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[str, None, None]:
        """
        Получение текстов (без заголовков) из набора данных

        Аргументы:
            volume (int): Номер тома
            year (int): Год написания
            text_type (str): Тип текстов из TEXT_TYPES
            is_translation (bool): Признак перевода
            source (str): Первоначальный источник текстов (подстрока без учета регистра, буквы ё и пунктуации)
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            topic (str): Наименование подраздела текстов (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[str]: Генератор текстов
        """
        filters = self.__get_filters(
            volume,
            year,
            text_type,
            is_translation,
            source,
            title,
            topic,
            min_len,
            max_len,
        )
        check_limit(limit)
        for record in islice(self.__filtered_iter(filters), limit):
            yield record["text"]

    def get_records(
        self,
        *,
        volume: int | None = None,
        year: int | None = None,
        text_type: str | None = None,
        is_translation: bool | None = None,
        source: str | None = None,
        title: str | None = None,
        topic: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей (с заголовками) из набора данных

        Аргументы:
            volume (int): Номер тома
            year (int): Год написания
            text_type (str): Тип текстов из TEXT_TYPES
            is_translation (bool): Признак перевода
            source (str): Первоначальный источник текстов (подстрока без учета регистра, буквы ё и пунктуации)
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            topic (str): Наименование подраздела текстов (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        filters = self.__get_filters(
            volume,
            year,
            text_type,
            is_translation,
            source,
            title,
            topic,
            min_len,
            max_len,
        )
        check_limit(limit)
        yield from islice(self.__filtered_iter(filters), limit)

    def __iter__(self) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по набору данных

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        self.check_data()
        dirpaths = (self._dirpath.joinpath(label) for label in self.labels)
        for dirpath in dirpaths:
            filepaths = filter(is_numbered, dirpath.iterdir())
            for filepath in sorted(filepaths, key=lambda path: int(path.name)):
                yield {"id": filepath.relative_to(self._dirpath).as_posix()} | self.__load_record(
                    filepath
                )

    def __filtered_iter(self, filters: Filters) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по набору данных с учетом фильтров

        Аргументы:
            filters (Filters): Список фильтров-предикатов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        if filters:
            for record in self:
                if all(filter_(record) for filter_ in filters):
                    yield record
        else:
            for record in self:
                yield record

    @staticmethod
    def __load_record(filepath: str | Path) -> dict[str, Any]:
        """
        Загрузка записи из файла набора данных

        Аргументы:
            filepath (str|Path): Путь к файлу набора данных

        Вывод:
            dict[str, object]: Справочник полей загруженной записи

        Исключения:
            DataFileError: Если не удалось извлечь записи из файла
        """
        try:
            with to_path(filepath).open(encoding="utf-8") as f:
                header_block, text = f.read().strip().split("\n\n", maxsplit=1)
                headers = tuple(
                    header.split(":", 1)[1].strip() for header in header_block.split("\n")
                )
            return {
                "volume": int(headers[0]),
                "year": int(headers[1]),
                "type": headers[2],
                "is_translation": bool(int(headers[3])),
                "source": headers[4],
                "title": headers[5],
                "topic": headers[6],
                "text": text,
                "file": filepath,
            }
        except Exception as e:
            raise DataFileError("Не удалось извлечь записи из файла") from e

    @staticmethod
    def __get_filters(
        volume: int | None,
        year: int | None,
        text_type: str | None,
        is_translation: bool | None,
        source: str | None,
        title: str | None,
        topic: str | None,
        min_len: int | None,
        max_len: int | None,
    ) -> Filters:
        """
        Получение списка фильтров

        Аргументы:
            volume (int): Номер тома
            year (int): Год написания
            text_type (str): Тип текстов из TEXT_TYPES
            is_translation (bool): Признак перевода
            source (str): Первоначальный источник текстов (подстрока без учета регистра, буквы ё и пунктуации)
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            topic (str): Наименование подраздела текстов (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)

        Вывод:
            filters (Filters): Список фильтров-предикатов

        Исключения:
            ParameterError: Если некорректно выбран номер тома
            ParameterError: Если некорректно выбран тип текста
            ParameterError: Если минимальная длина текста не больше 0
            ParameterError: Если максимальная длина текста не больше 0
            ParameterError: Если минимальная длина текста больше максимальной
        """
        filters: Filters = []
        if volume is not None:
            if volume not in range(1, 17):
                raise ParameterError(f"Некорректно выбран номер тома (1-16) - {volume}")
            filters.append(lambda record: record["volume"] == volume)
        if year is not None:
            filters.append(lambda record: record["year"] == year)
        if text_type is not None:
            if text_type not in TEXT_TYPES:
                raise ParameterError(f"Некорректно выбран тип текста - {text_type}")
            filters.append(lambda record: record["type"] == text_type)
        if is_translation is not None:
            filters.append(lambda record: record["is_translation"] == is_translation)
        if source is not None:
            filters.append(substring_filter("source", source))
        if title is not None:
            filters.append(substring_filter("title", title))
        if topic is not None:
            filters.append(substring_filter("topic", topic))
        filters.extend(length_filters(min_len, max_len))
        return filters
