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

NAME = "texts_by_grade"
META = {
    "url": "https://github.com/infoculture/plainrussian",
    "description": "Тексты с метками класса проекта Plain Russian Language",
    "author": "Бегтин И.В.",
    "license": "CC0 1.0",
}
VERSION = 1
ARCHIVE = f"{NAME}_v{VERSION}.tar.xz"
# Коммит архива: новый архив в master не ломает выпущенные версии
COMMIT = "bf6b045470904e7737155a9a29bb3502647ea298"
DOWNLOAD_URL = f"https://github.com/SergeyShk/ruTS/raw/{COMMIT}/ruts/datasets/data/{ARCHIVE}"
ARCHIVE_SHA256 = "ea49d6153c08414a30e50cc76e39c16da2adf437c78dbf88630472fd5f855952"
GRADES = (1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 17)
# Опубликованный архив не меняется, неполный набор узнается по числу файлов
FILE_COUNTS = {
    "grade_1": 11,
    "grade_3": 3,
    "grade_4": 7,
    "grade_5": 1,
    "grade_6": 4,
    "grade_7": 2,
    "grade_8": 3,
    "grade_9": 2,
    "grade_10": 3,
    "grade_11": 15,
    "grade_12": 1,
    "grade_15": 1,
    "grade_17": 15,
}
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("texts")


class TextsByGrade(Dataset):
    """
    Класс для работы с набором данных текстов с метками класса проекта Plain Russian Language

    Описание:
        68 текстов: сказки и детская литература (1 класс), школьная программа
        по литературе (3-11 классы), статья Википедии (12), газетная статья (15),
        нормативные и деловые документы (17); на 55 из них Иван Бегтин подбирал
        коэффициенты формул удобочитаемости для русского языка
        Метка - класс школы или год обучения: 12-14 соответствуют 1-3 курсам вуза,
        15-17 - 4-6 курсам. Лицензия CC0 1.0; тексты подходят для проверки формул
        удобочитаемости

    Ссылки:
        https://github.com/infoculture/plainrussian
        https://github.com/infoculture/plainrussian/tree/master/api/textmetric/textsbygrade

    Примеры использования:
    Информация о наборе данных:
        >>> from pprint import pprint
        >>> from ruts.datasets import TextsByGrade
        >>> tbg = TextsByGrade()
        >>> pprint(tbg.info)
        {'author': 'Бегтин И.В.',
         'description': 'Тексты с метками класса проекта Plain Russian Language',
         'license': 'CC0 1.0',
         'url': 'https://github.com/infoculture/plainrussian',
         'Наименование': 'texts_by_grade'}

    Итерация по набору данных:
        >>> for record in tbg.get_records(grade=1, title='Ряба'):
        ...     pprint(record)
        {'file': ...Path('.../texts/texts_by_grade_v1/grade_1/9'),
         'grade': 1,
         'id': 'grade_1/9',
         'source': 'http://skazki.org.ru/tales/yaichko/',
         'text': 'Жил себе дед да баба, у них была курочка Ряба...',
         'title': 'Курочка Ряба'}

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
                ">>> tbg = TextsByGrade()\n"
                ">>> tbg.download()"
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
        title: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[str, None, None]:
        """
        Получение текстов (без заголовков) из набора данных

        Аргументы:
            grade (int): Уровень сложности текстов
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[str]: Генератор текстов
        """
        filters = self.__get_filters(grade, title, min_len, max_len)
        check_limit(limit)
        for record in islice(self.__filtered_iter(filters), limit):
            yield record["text"]

    def get_records(
        self,
        *,
        grade: int | None = None,
        title: str | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей (с заголовками) из набора данных

        Аргументы:
            grade (int): Уровень сложности текстов
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        filters = self.__get_filters(grade, title, min_len, max_len)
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
        for record in self:
            if all(filter_(record) for filter_ in filters):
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
                header_block, text = f.read().strip().split("\n\n", 1)
                headers = tuple(header.split(": ", 1)[1] for header in header_block.split("\n"))
            return {
                "grade": int(headers[0]),
                "title": headers[1],
                "source": headers[2],
                "text": text,
                "file": filepath,
            }
        except Exception as e:
            raise DataFileError("Не удалось извлечь записи из файла") from e

    @staticmethod
    def __get_filters(
        grade: int | None,
        title: str | None,
        min_len: int | None,
        max_len: int | None,
    ) -> Filters:
        """
        Получение списка фильтров

        Аргументы:
            grade (int): Уровень сложности текстов
            title (str): Название текста (подстрока без учета регистра, буквы ё и пунктуации)
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)

        Вывод:
            filters (Filters): Список фильтров-предикатов

        Исключения:
            ParameterError: Если некорректно выбран уровень текста
            ParameterError: Если минимальная длина текста не больше 0
            ParameterError: Если максимальная длина текста не больше 0
            ParameterError: Если минимальная длина текста больше максимальной
        """
        filters: Filters = []
        if grade is not None:
            if grade not in GRADES:
                raise ParameterError(f"Некорректно выбран уровень текста {GRADES} - {grade}")
            filters.append(lambda record: record["grade"] == grade)
        if title is not None:
            filters.append(substring_filter("title", title))
        filters.extend(length_filters(min_len, max_len))
        return filters
