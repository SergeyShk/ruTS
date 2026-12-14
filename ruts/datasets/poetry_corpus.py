import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Generator
from functools import lru_cache, partial
from hashlib import blake2b
from itertools import islice
from pathlib import Path
from typing import Any

from anyts.datasets import Filters, sha256

from ..constants import CORE_MESSAGES, DEFAULT_DATA_DIR, USER_AGENT
from ..exceptions import DataFileError, DatasetNotFoundError, DownloadError, ParameterError
from ..utils import normalize_yo
from .dataset import (
    Dataset,
    check_limit,
    download_file,
    length_filters,
    name_filter,
    substring_filter,
    to_path,
)

NAME = "poetry_corpus"
META = {
    "url": "https://github.com/IlyaGusev/PoetryCorpus",
    "description": "Корпус русской поэзии PoetryCorpus",
    "author": "Гусев И.О.",
    "license": "Apache-2.0",
}
COMMIT = "7a5f70e6a46b4717f7c903671f9a6a917aee6162"
DOWNLOAD_URL = f"https://github.com/IlyaGusev/PoetryCorpus/raw/{COMMIT}/datasets/corpus/all.xml"
FILENAME = "poetry_corpus.xml"
FILE_SHA256 = "3f6e43fb066916f3ee32dd7b63488c4831b62a29f72caa41e806a8ef59749c89"
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("texts")
# Опечатки исходного корпуса: имена авторов и годы написания по автору и названию
AUTHOR_FIXES = {"Апполон Григорьев": "Аполлон Григорьев"}
YEAR_FIXES = {("Михаил Лермонтов", "Листок"): (1841, 1841)}
# Латинские буквы, неотличимые от русских, и их русские пары
HOMOGLYPHS = str.maketrans("aceopxyABCEHKMOPTXY", "асеорхуАВСЕНКМОРТХУ")
_HOMOGLYPH_LETTERS = frozenset("aceopxyABCEHKMOPTXY")
_LETTERS = re.compile(r"[^\W\d_]+")
_LATIN = re.compile(r"[a-zA-Z]")
_CYRILLIC = re.compile(r"[а-яёА-ЯЁ]")
_ROMAN = re.compile(r"[IVXLCDM]{2,}")


class PoetryCorpus(Dataset):
    """
    Класс для работы с корпусом русской поэзии PoetryCorpus

    Описание:
        16 405 стихотворений 194 авторов XVIII-XX веков (13 млн символов), собранные
        Ильей Гусевым для библиотеки rupo: автор, название (у безымянных - первая строка
        с многоточием), годы написания (у 12 629) и темы (у 3 889). Лицензия Apache-2.0;
        корпус подходит для стилометрии, стиховедения и сравнения авторов

    Ссылки:
        https://github.com/IlyaGusev/PoetryCorpus
        https://github.com/IlyaGusev/rupo

    Примеры использования:
    Информация о наборе данных:
        >>> from pprint import pprint
        >>> from ruts.datasets import PoetryCorpus
        >>> pc = PoetryCorpus()
        >>> pprint(pc.info)
        {'author': 'Гусев И.О.',
         'description': 'Корпус русской поэзии PoetryCorpus',
         'license': 'Apache-2.0',
         'url': 'https://github.com/IlyaGusev/PoetryCorpus',
         'Наименование': 'poetry_corpus'}

    Итерация по набору данных:
        >>> for record in pc.get_records(author='Лермонтов', theme='О любви', limit=1):
        ...     pprint(record)
        {'author': 'Михаил Лермонтов',
         'id': 39,
         'text': 'Благодарю!.. Вчера мое признанье...',
         'themes': ('О любви',),
         'title': 'Благодарю!',
         'year_from': 1830,
         'year_to': 1830}

    Аргументы:
        data_dir (str|Path): Путь к директории с набором данных

    Атрибуты:
        authors (Counter): Число стихотворений по авторам
        themes (Counter): Число стихотворений по темам

    Методы:
        check_data: Проверка наличия файла набора данных
        download: Загрузка набора данных из сети
        get_texts: Получение текстов (без заголовков) из набора данных
        get_records: Получение записей (с заголовками) из набора данных
    """

    def __init__(self, *, data_dir: str | Path = DEFAULT_DATASET_DIR) -> None:
        super().__init__(NAME, meta=META)
        self.data_dir = to_path(data_dir).resolve()
        self._filepath = self.data_dir.joinpath(FILENAME)

    @property
    def filepath(self) -> str | None:
        """
        Путь к файлу набора данных
        """
        if self._filepath.is_file():
            return str(self._filepath)
        return None

    @property
    def authors(self) -> Counter[str]:
        """
        Число стихотворений по авторам
        """
        return Counter(record["author"] for record in self)

    @property
    def themes(self) -> Counter[str]:
        """
        Число стихотворений по темам
        """
        return Counter(theme for record in self for theme in record["themes"])

    def check_data(self) -> bool:
        """
        Проверка наличия файла набора данных

        Вывод:
            bool: Результат проверки

        Исключения:
            DatasetNotFoundError: Если набор данных не обнаружен
        """
        if not self._filepath.is_file():
            msg = (
                f"Набор данных {NAME} не обнаружен\n"
                "Загрузите его, выполнив команды:\n"
                ">>> pc = PoetryCorpus()\n"
                ">>> pc.download()"
            )
            raise DatasetNotFoundError(msg)
        return True

    def download(self, *, force: bool = False) -> None:
        """
        Загрузка набора данных из сети

        Описание:
            Поврежденный файл загружается заново один раз

        Аргументы:
            force (bool): Загрузить набор данных, даже если он уже загружен

        Исключения:
            DownloadError: Если файл не удалось загрузить или он дважды не прошел проверку
        """
        download_file(
            url=DOWNLOAD_URL,
            dirpath=self.data_dir,
            filename=FILENAME,
            force=force,
            user_agent=USER_AGENT,
        )
        if self._filepath.is_file() and sha256(self._filepath) != FILE_SHA256:
            self._filepath.unlink()
            download_file(
                url=DOWNLOAD_URL,
                dirpath=self.data_dir,
                filename=FILENAME,
                force=True,
                user_agent=USER_AGENT,
            )
            if sha256(self._filepath) != FILE_SHA256:
                self._filepath.unlink(missing_ok=True)
                raise DownloadError(CORE_MESSAGES["checksum"].format(path=self._filepath))
        _load_copies.cache_clear()
        self.check_data()

    def get_texts(
        self,
        *,
        author: str | None = None,
        title: str | None = None,
        theme: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[str, None, None]:
        """
        Получение текстов (без заголовков) из набора данных

        Аргументы:
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название или первая строка (подстрока без учета регистра, буквы ё и пунктуации)
            theme (str): Тема (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[str]: Генератор текстов
        """
        filters = self.__get_filters(author, title, theme, year_from, year_to, min_len, max_len)
        check_limit(limit)
        for record in islice(self.__filtered_iter(filters), limit):
            yield record["text"]

    def get_records(
        self,
        *,
        author: str | None = None,
        title: str | None = None,
        theme: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей (с заголовками) из набора данных

        Аргументы:
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название или первая строка (подстрока без учета регистра, буквы ё и пунктуации)
            theme (str): Тема (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        filters = self.__get_filters(author, title, theme, year_from, year_to, min_len, max_len)
        check_limit(limit)
        yield from islice(self.__filtered_iter(filters), limit)

    def __iter__(self) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по набору данных

        Описание:
            Файл читается потоково. Стихотворение, текст которого повторяет более раннее
            с точностью до пробелов, регистра и буквы ё, пропускается; год, темы
            и название повтора дополняют оставленную запись

        Вывод:
            generator[dict[str, object]]: Генератор записей

        Исключения:
            DataFileError: Если не удалось извлечь записи из файла
        """
        self.check_data()
        copies = _load_copies(str(self._filepath))
        seen: set[bytes] = set()
        for record in load_records(self._filepath):
            key = _text_key(record["text"])
            if key not in seen:
                seen.add(key)
                yield record | copies.get(key, {})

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
    def __get_filters(
        author: str | None,
        title: str | None,
        theme: str | None,
        year_from: int | None,
        year_to: int | None,
        min_len: int | None,
        max_len: int | None,
    ) -> Filters:
        """
        Получение списка фильтров

        Описание:
            Стихотворения без года не проходят фильтры по годам

        Аргументы:
            author (str): Автор (слова имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название или первая строка (подстрока без учета регистра, буквы ё и пунктуации)
            theme (str): Тема (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)

        Вывод:
            filters (Filters): Список фильтров-предикатов

        Исключения:
            ParameterError: Если наименьший год больше наибольшего
            ParameterError: Если минимальная длина текста не больше 0
            ParameterError: Если максимальная длина текста не больше 0
            ParameterError: Если минимальная длина текста больше максимальной
        """
        filters: Filters = []
        if author is not None:
            filters.append(name_filter("author", author))
        if title is not None:
            filters.append(substring_filter("title", title))
        if theme is not None:
            if not isinstance(theme, str):
                raise ParameterError(f"Тема должна быть строкой, а не {type(theme).__name__}")
            needle = normalize_yo(theme)
            filters.append(
                lambda record: any(needle in normalize_yo(item) for item in record["themes"])
            )
        if year_from is not None:
            filters.append(
                lambda record: record["year_from"] is not None and record["year_from"] >= year_from
            )
        if year_to is not None:
            filters.append(
                lambda record: record["year_to"] is not None and record["year_to"] <= year_to
            )
        if year_from is not None and year_to is not None and year_from > year_to:
            raise ParameterError("Наименьший год больше наибольшего")
        filters.extend(length_filters(min_len, max_len))
        return filters


def load_records(filepath: str | Path) -> Generator[dict[str, Any], None, None]:
    """
    Потоковое чтение стихотворений из файла корпуса

    Аргументы:
        filepath (str|Path): Путь к файлу корпуса

    Вывод:
        generator[dict[str, object]]: Генератор записей

    Исключения:
        DataFileError: Если не удалось извлечь записи из файла
    """
    depth = 0
    number = 0
    try:
        for event, element in ET.iterparse(to_path(filepath), events=("start", "end")):
            if event == "start":
                depth += 1
                continue
            depth -= 1
            if element.tag == "item" and depth == 1:
                author = (element.findtext("author") or "").strip()
                author = AUTHOR_FIXES.get(author, author)
                text = fix_homoglyphs((element.findtext("text") or "").strip())
                title = fix_homoglyphs((element.findtext("name") or "").strip()) or _first_line(
                    text
                )
                year_from, year_to = YEAR_FIXES.get(
                    (author, title),
                    (_year(element.findtext("date_from")), _year(element.findtext("date_to"))),
                )
                number += 1
                yield {
                    "id": number,
                    "author": author,
                    "title": title,
                    "themes": tuple(
                        (theme.text or "").strip() for theme in element.findall("themes/item")
                    ),
                    "year_from": year_from,
                    "year_to": year_to,
                    "text": text,
                }
                element.clear()
    except ET.ParseError as e:
        raise DataFileError(
            "Не удалось извлечь записи из файла, загрузите его заново: "
            ">>> PoetryCorpus().download(force=True)"
        ) from e


def _text_key(text: str) -> bytes:
    """
    Ключ текста стихотворения: повторы совпадают с точностью до пробелов, регистра и буквы ё

    Аргументы:
        text (str): Текст стихотворения

    Вывод:
        bytes: Хэш нормализованного текста
    """
    # Хэш, а не текст: множество ключей не держит в памяти тексты корпуса
    return blake2b(normalize_yo(" ".join(text.split())).encode(), digest_size=16).digest()


@lru_cache(maxsize=1)
def _load_copies(filepath: str) -> dict[bytes, dict[str, Any]]:
    """
    Сведения повторов стихотворений корпуса по ключу текста

    Описание:
        У стихотворения с повторами берутся название и годы копии с годом и темы
        первой копии с темами

    Аргументы:
        filepath (str): Путь к файлу корпуса

    Вывод:
        dict[bytes, dict[str, object]]: Название, годы и темы по ключу текста

    Исключения:
        DataFileError: Если не удалось извлечь записи из файла
    """
    copies: dict[bytes, list[dict[str, Any]]] = {}
    for record in load_records(filepath):
        copies.setdefault(_text_key(record.pop("text")), []).append(record)
    merged = {}
    for key, records in copies.items():
        if len(records) > 1:
            dated = next((record for record in records if record["year_from"]), records[0])
            merged[key] = {
                "title": dated["title"],
                "year_from": dated["year_from"],
                "year_to": dated["year_to"],
                "themes": next((record["themes"] for record in records if record["themes"]), ()),
            }
    return merged


def fix_homoglyphs(text: str) -> str:
    """
    Замена латинских двойников русских букв кириллицей

    Описание:
        В слове с кириллицей двойники заменяются, если другой латиницы в нем нет
        («тлeнья»); слово целиком из двойников - в строке с кириллицей, где нет
        другой латиницы («Ax», «B саду»). Латинские слова и цитаты («Ma chere
        conscience») и римские числа («XX век») остаются

    Аргументы:
        text (str): Текст стихотворения

    Вывод:
        str: Текст без латинских двойников
    """
    if not _LATIN.search(text):
        return text
    lines = []
    for line in text.split("\n"):
        latin = [
            word
            for word in _LETTERS.findall(line)
            if _LATIN.search(word) and not _CYRILLIC.search(word)
        ]
        whole = bool(_CYRILLIC.search(line)) and all(_is_homoglyphic(word) for word in latin)
        lines.append(_LETTERS.sub(partial(_replace_homoglyphs, whole=whole), line))
    return "\n".join(lines)


def _is_homoglyphic(word: str) -> bool:
    return set(_LATIN.findall(word)) <= _HOMOGLYPH_LETTERS


def _replace_homoglyphs(match: re.Match[str], *, whole: bool) -> str:
    word = match.group()
    if not _LATIN.search(word) or not _is_homoglyphic(word):
        return word
    if _CYRILLIC.search(word) or (whole and not _ROMAN.fullmatch(word)):
        return word.translate(HOMOGLYPHS)
    return word


def _first_line(text: str) -> str:
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return first.rstrip(".,;:!?…-") + "..." if first else ""


def _year(value: str | None) -> int | None:
    value = (value or "").strip()
    return int(value) if value.isdigit() else None
