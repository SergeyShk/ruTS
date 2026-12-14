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
    name_filter,
    substring_filter,
    to_path,
)

NAME = "sov_chrest_lit"
META = {
    "url": "https://dataverse.harvard.edu/file.xhtml?fileId=3670902&version=DRAFT",
    "description": "Корпус советских хрестоматий по литературе",
    "author": "Шкарин С.С.",
}
VERSION = 1
ARCHIVE = f"{NAME}_v{VERSION}.tar.xz"
# Коммит архива: новый архив в master не ломает выпущенные версии
COMMIT = "bf6b045470904e7737155a9a29bb3502647ea298"
DOWNLOAD_URL = f"https://github.com/SergeyShk/ruTS/raw/{COMMIT}/ruts/datasets/data/{ARCHIVE}"
ARCHIVE_SHA256 = "d1f3b775b7dde6b2d975ade62b8a7fd99b2758e2ae4912ea307202209e0f82df"
TEXT_TYPES = [
    "Рассказ",
    "Стихотворение",
    "Сказка",
    "Пословица",
    "Загадка",
    "Песня",
    "Басня",
    "Совет",
    "Шутка",
]
GRADES = (1,)
# Опубликованный архив не меняется, неполный набор узнается по числу файлов
FILE_COUNTS = {"grade_1": 179}
# Опечатка распознавания в заголовках: цифра 3 вместо буквы З
AUTHOR_FIXES = {"3. Александрова": "З. Александрова"}
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("texts")


class SovChLit(Dataset):
    """
    Класс для работы с набором данных советских хрестоматий по литературе

    Описание:
        179 текстов хрестоматии «Родная речь. Книга для чтения в I классе начальной школы»
        (Е.Е. Соловьева, Л.А. Карпинская, Н.Н. Щепетова, 1963), оцифрованной проектом
        «Школьные учебники СССР»

    Ссылки:
        https://dataverse.harvard.edu/file.xhtml?fileId=3670902&version=DRAFT
        https://sheba.spb.ru/shkola/lit.htm

    Примеры использования:
    Информация о наборе данных:
        >>> from pprint import pprint
        >>> from ruts.datasets import SovChLit
        >>> svc = SovChLit()
        >>> pprint(svc.info)
        {'author': 'Шкарин С.С.',
         'description': 'Корпус советских хрестоматий по литературе',
         'url': 'https://dataverse.harvard.edu/file.xhtml?fileId=3670902&version=DRAFT',
         'Наименование': 'sov_chrest_lit'}

    Итерация по набору данных:
        >>> for record in svc.get_records(max_len=100, category='Весна', limit=1):
        ...     pprint(record)
        {'author': 'С. Маршак',
         'book': 'Родная речь. Книга для чтения в I классе начальной школы',
         'category': 'Весна',
         'file': ...Path('.../texts/sov_chrest_lit_v1/grade_1/114'),
         'grade': 1,
         'id': 'grade_1/114',
         'text': 'Рыхлый снег темнеет в марте, тают льдинки на окне.\\n'
                 'Зайчик бегает по парте и по карте на стене.',
         'title': 'Март',
         'type': 'Стихотворение',
         'year': 1963}

    Аргументы:
        data_dir (str|Path): Путь к директории с набором данных

    Атрибуты:
        labels (tuple[str]): Кортеж уровней сложности текстов

    Методы:
        check_data: Проверка наличия всех необходимых директорий и файлов в наборе данных
        download: Загрузка набора данных из сети
        get_texts: Получение текстов (без заголовков) из набора данных
        get_records: Получение записей (с заголовками) из набора данных
    """

    def __init__(self, *, data_dir: str | Path = DEFAULT_DATASET_DIR) -> None:
        super().__init__(NAME, meta=META)
        self.data_dir = to_path(data_dir).resolve()
        self.labels = tuple(f"grade_{grade}" for grade in GRADES)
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
                ">>> svc = SovChLit()\n"
                ">>> svc.download()"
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
        grade: int | None = None,
        book: str | None = None,
        year: int | None = None,
        category: str | None = None,
        text_type: str | None = None,
        title: str | None = None,
        author: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[str, None, None]:
        """
        Получение текстов (без заголовков) из набора данных

        Аргументы:
            grade (int): Уровень сложности текстов
            book (str): Наименование книги (подстрока без учета регистра, буквы ё и пунктуации)
            year (int): Год издания книги
            category (str): Категория текстов (подстрока без учета регистра, буквы ё и пунктуации)
            text_type (str): Тип текстов из TEXT_TYPES
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[str]: Генератор текстов
        """
        filters = self.__get_filters(
            grade, book, year, category, text_type, title, author, min_len, max_len
        )
        check_limit(limit)
        for record in islice(self.__filtered_iter(filters), limit):
            yield record["text"]

    def get_records(
        self,
        *,
        grade: int | None = None,
        book: str | None = None,
        year: int | None = None,
        category: str | None = None,
        text_type: str | None = None,
        title: str | None = None,
        author: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей (с заголовками) из набора данных

        Аргументы:
            grade (int): Уровень сложности текстов
            book (str): Наименование книги (подстрока без учета регистра, буквы ё и пунктуации)
            year (int): Год издания книги
            category (str): Категория текстов (подстрока без учета регистра, буквы ё и пунктуации)
            text_type (str): Тип текстов из TEXT_TYPES
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        filters = self.__get_filters(
            grade, book, year, category, text_type, title, author, min_len, max_len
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
                "grade": int(headers[0]),
                "book": headers[1],
                "year": int(headers[2]),
                "category": headers[3],
                "type": headers[4],
                "title": headers[5],
                "author": AUTHOR_FIXES.get(headers[6], headers[6]),
                "text": text,
                "file": filepath,
            }
        except Exception as e:
            raise DataFileError("Не удалось извлечь записи из файла") from e

    @staticmethod
    def __get_filters(
        grade: int | None,
        book: str | None,
        year: int | None,
        category: str | None,
        text_type: str | None,
        title: str | None,
        author: str | None,
        min_len: int | None,
        max_len: int | None,
    ) -> Filters:
        """
        Получение списка фильтров

        Аргументы:
            grade (int): Уровень сложности текстов
            book (str): Наименование книги (подстрока без учета регистра, буквы ё и пунктуации)
            year (int): Год издания книги
            category (str): Категория текстов (подстрока без учета регистра, буквы ё и пунктуации)
            text_type (str): Тип текстов из TEXT_TYPES
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)

        Вывод:
            filters (Filters): Список фильтров-предикатов

        Исключения:
            ParameterError: Если некорректно выбран уровень текста
            ParameterError: Если некорректно выбран тип текста
            ParameterError: Если минимальная длина текста не больше 0
            ParameterError: Если максимальная длина текста не больше 0
            ParameterError: Если минимальная длина текста больше максимальной
        """
        filters: Filters = []
        if grade is not None:
            if grade not in GRADES:
                raise ParameterError(f"Некорректно выбран уровень текста {GRADES} - {grade}")
            filters.append(lambda record: record["grade"] == grade)
        if book is not None:
            filters.append(substring_filter("book", book))
        if year is not None:
            filters.append(lambda record: record["year"] == year)
        if category is not None:
            filters.append(substring_filter("category", category))
        if text_type is not None:
            if text_type not in TEXT_TYPES:
                raise ParameterError(f"Некорректно выбран тип текста - {text_type}")
            filters.append(lambda record: record["type"] == text_type)
        if title is not None:
            filters.append(substring_filter("title", title))
        if author is not None:
            filters.append(name_filter("author", author))
        filters.extend(length_filters(min_len, max_len))
        return filters
