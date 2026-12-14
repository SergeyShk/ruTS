import html
import re
from collections.abc import Callable, Generator
from itertools import islice
from pathlib import Path
from typing import Any

from anyts.datasets import Filters

from ..constants import DEFAULT_DATA_DIR, USER_AGENT
from ..exceptions import DataFileError, DatasetNotFoundError, ParameterError
from ..utils import normalize_yo
from .dataset import (
    Dataset,
    check_limit,
    fetch_archive,
    is_complete,
    length_filters,
    name_filter,
    substring_filter,
    to_path,
)

NAME = "russian_literature"
META = {
    "url": "https://github.com/d0rj/RusLit",
    "description": "Собрание русской классической литературы RusLit",
    "author": "d0rj",
    "license": "Общественное достояние (PDDL)",
}
COMMIT = "4509680428729da225a73a22008133660f92bb7e"
DOWNLOAD_URL = f"https://github.com/d0rj/RusLit/archive/{COMMIT}.zip"
ARCHIVE = NAME + ".zip"
ARCHIVE_SHA256 = "76cf8a91353c62b49dad7c282c5a6d42dcc5f8b0ab27f910ebdc8009579c8993"
GENRES = ("prose", "poems", "publicism", "drama")
AUTHORS = {
    "Blok": "Александр Блок",
    "Bryusov": "Валерий Брюсов",
    "Chekhov": "Антон Чехов",
    "Dostoevsky": "Фёдор Достоевский",
    "Gogol": "Николай Гоголь",
    "Gorky": "Максим Горький",
    "Herzen": "Александр Герцен",
    "Lermontov": "Михаил Лермонтов",
    "Nekrasov": "Николай Некрасов",
    "Pushkin": "Александр Пушкин",
    "Tolstoy": "Лев Толстой",
    "Turgenev": "Иван Тургенев",
}
ENCODINGS = ("utf-8", "cp1251")
# Архив закреплен коммитом, неполный набор узнается по числу текстов в папках авторов
TEXT_COUNTS = {
    "prose/Blok": 4,
    "prose/Bryusov": 30,
    "prose/Chekhov": 77,
    "prose/Dostoevsky": 33,
    "prose/Gogol": 16,
    "prose/Gorky": 33,
    "prose/Herzen": 11,
    "prose/Lermontov": 3,
    "prose/Pushkin": 10,
    "prose/Tolstoy": 42,
    "prose/Turgenev": 10,
    "poems/Blok": 10,
    "poems/Lermontov": 18,
    "poems/Nekrasov": 15,
    "poems/Pushkin": 35,
    "publicism/Tolstoy": 26,
}
# В собрании нет info.csv только у стихов Лермонтова
WITHOUT_INFO = ("poems/Lermontov",)
# Пьесы лежат в папках прозы и поэзии собрания
DRAMA = {
    "Chekhov": ("Вишнёвый сад", "Три сестры"),
    "Gogol": ("Ревизор",),
    "Gorky": ("Мещане", "На дне"),
    "Pushkin": (
        "Борис Годунов",
        "Каменный гость",
        "Моцарт и Сальери",
        "Пир во время чумы",
        "Скупой рыцарь",
    ),
}
# Файлы собрания с чужим текстом: произведение идет после строки начала или до строки конца
WORK_BOUNDS = {
    ("Bryusov", "Декадент"): ("ДЕКАДЕНТ", None),
    ("Gorky", "В людях"): ("В ЛЮДЯХ", "МОИ УНИВЕРСИТЕТЫ"),
    ("Pushkin", "Борис Годунов"): (None, "Конец"),
    ("Blok", "Корреспонденция Бальмонта из Мексики"): (
        "КОРРЕСПОНДЕНЦИЯ БАЛЬМОНТА ИЗ МЕКСИКИ",
        None,
    ),
    ("Dostoevsky", "Дневник писателя"): ("Борис Тарасов", None),
    ("Blok", "Стихотворения. Книга первая (1898-1904)"): (
        "3. Распутья (1902-1904) - 65 стихотворений.",
        None,
    ),
    ("Bryusov", "Предсмертный бред Вергилия"): ("I", None),
    ("Tolstoy", "Война и мир. Том 1"): ("Война и мир. Том 1", None),
    ("Tolstoy", "Война и мир. Том 2"): ("ВОЙНА И МИР (1863—1869, 1873) ТОМ ВТОРОЙ", None),
    ("Tolstoy", "Война и мир. Том 3"): ("Война и мир. Том 3", None),
    ("Tolstoy", "Война и мир. Том 4"): (
        "Война и мир. Том 4",
        "Несколько слов по поводу книги «Война и мир»",
    ),
}
# В фигурных скобках этих файлов - авторский текст, а не сноски: снимаются только скобки
AUTHOR_BRACES = frozenset({("Tolstoy", "Хаджи-Мурат")})
# В этих файлах число в скобках через пробел или после знака - метка сноски: «конфидент (4)»
NUMBERED_NOTES = frozenset(
    {
        ("Blok", "Стихотворения. Книга первая (1898-1904)"),
        ("Dostoevsky", "Подросток"),
        ("Pushkin", "История Пугачёва"),
        ("Tolstoy", "Два письма к М.Ганди"),
        ("Tolstoy", "Хаджи-Мурат"),
    }
)
NUMBERED_NOTE = re.compile(r"\(\d{1,3}\)")
_LINE = r"^[^\S\n]*{}[^\S\n]*[.:]?[^\S\n]*$"
APPARATUS = re.compile(
    _LINE.format(
        "(?:примечания(?: к повести)?|комментари[ий]|печатные варианты|другие редакции"
        "|из ранних редакций|о романе|о сборнике|приложение)"
    )
    + r"|^[^\S\n]*(?:[—*][\s*]*)?впервые (?:опубликован|напечатан)",
    re.I | re.M,
)
CONTENTS = re.compile(_LINE.format("(?:содержание|оглавление)"), re.I)
CONTENTS_ENTRY = re.compile(r"^[^\S\n]*#\d+[^\S\n]")
NOTE_LIST = re.compile(r"(?:\s*\(\d+\)[^\n]*)+")
NOTE_BLOCK = re.compile(
    r"^[^\S\n]*-{10,}[^\S\n]*\n(?=[^\S\n]*\(?\d+\)?[^\S\n])(?:[^\S\n]*\S[^\n]*\n?)*", re.M
)
SOURCE_NOTES = re.compile(r"^[^\S\n]*Сверка произведена[^\n]*(?:\n[^\S\n]*\S[^\n]*)*", re.M)
# Примечания к главе - до следующей главы
CHAPTER_NOTES = re.compile(r"\nПримечания к главе [^\W\d_]+\n.*?(?=\nГлава [^\W\d_]+\n|\Z)", re.S)
INSERT = re.compile(r"\[[^\[\]]{1,1000}\]|\{[^{}]+\}")
# Вставка со вложенной вставкой без пометы: «[Истое выражение [не так решительно] (фр.)]»
NESTED_INSERT = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\]){1,1000}\]")
_LANGUAGE_NAMES = r"(?:фр|франц|лат|итал|ит|нем|англ|греч|дат|тюрк)"
_LANGUAGES = rf"{_LANGUAGE_NAMES}\b"
# Открывающая фигурная скобка - опечатка источника вместо круглой: «{от лат, conscriptio)»
_LANGUAGE_MARK = rf"[({{](?:от\.?\s*)?{_LANGUAGES}[^()]*\)"
LANGUAGE_MARK = re.compile(_LANGUAGE_MARK, re.I)
# Вставка в фигурных скобках - всегда сноска, в квадратных - если есть помета: язык,
# в том числе сокращение с точкой («(он фр. mordore)», «Пер. с англ.»), «Ред.» или «Прим.»
INSERT_MARK = re.compile(
    rf"^\{{|{_LANGUAGE_MARK}|[-–—]\s*{_LANGUAGES}\.?\s*[\]}}]$|\b(?:ред|прим|примеч)\."
    rf"|(?<![^\W\d_]){_LANGUAGE_NAMES}\.",
    re.I,
)
# Перевод в круглых или угловых скобках с пометой языка: «Brunnen (источник (нем.))»
GLOSS = re.compile(
    rf"\([^()]{{1,300}}{_LANGUAGE_MARK}\)|<[^<>]{{1,500}}{_LANGUAGE_MARK}>"
    rf"|\([^()]{{1,300}}[-–—][^\S\n]*{_LANGUAGES}\.?\)|<[^<>]{{1,500}}[-–—][^\S\n]*{_LANGUAGES}\.?>",
    re.I,
)
# Строка перевода после стихотворения или главы: «Venena - Яд (лат.).», «1) - Благочестие (лат.)»;
# номер сноски источник иногда заменяет тире, а стих в переводе делит «//»
TRANSLATION_LINE = re.compile(
    r"^[^\S\n]*(?:(?:\*+\d*|\d+\))[^\S\n]*[-–—][^\S\n]*|[-–—'][^\S\n]*"
    rf"|(?![-–—])\S[^\n]*?[^\S\n][-–—][^\S\n]+)(?:[^\n]*//\n)*"
    rf"[^\n]*?{_LANGUAGE_MARK}\.?(?:[^\S\n]+[-–—][^\n]*)?[^\S\n]*(?:\n|$)",
    re.I | re.M,
)
# Сноска со звездочкой в скобках - строка «[*] -- Моя жена!» или «*[Они лелеют...].»
STAR_NOTE = re.compile(r"\n[^\S\n]*(?:\[\*\][^\S\n][^\n]*|\*\[[^\[\]\n]{1,300}\][^\w\n]*(?=\n|$))")
# Примечание после главы: номер, затем до пяти непустых строк с пометой языка или «Прим.»
NOTE_LINES = re.compile(
    rf"^[^\S\n]*\d{{1,3}}(?:[^\S\n]+|[^\S\n]*\n(?:[^\S\n]*\n)*)(?:[^\S\n]*\S[^\n]*\n){{0,4}}?"
    rf"[^\n]*?(?:{_LANGUAGE_MARK}|\(прим(?:еч)?\.[^()]*\))[.)>]*(?:\s*--\s*Ред\.)?[^\S\n]*(?:\n|$)",
    re.I | re.M,
)
# Выражения начинаются с символа сноски, а не с ретроспективной проверки: так в разы быстрее
NOTE_MARKER = re.compile(
    r"\[\*?\d+\]|\[\*\]|\*[^\S\n]*\[[^\[\]\n]{1,300}\]|\{\d+\}|<<\d+>>|\(\*\d{1,3}\)|\((?<=[^\W\d_]\()\d{1,3}\)"
    r"|\*(?<=[a-zа-яёàâçéèêëîïôûùü.,!?;:»\"]\*)(?![*\w])"
)
# Номер сноски после слова, после закрывающей кавычки, после «!» или «?» с кавычкой или без, после «!»
# с пробелом - в конце строки, перед тире или заглавной («Amen! 2 —»); «хорошо! 21 рубль» остается
NOTE_DIGITS = re.compile(
    r"\d(?<=[^\W\d_]{2}\d)\d?(?!\w)|\d(?<=[^\W\d_][!?]\d)\d?(?=\s)|\d(?<=[^\W\d_][»\"]\d)\d?(?!\w)"
    r"|\d(?<=[^\W\d_]\.\d)\d?$|\d(?<=[!?][\"»]\d)\d?(?!\w)|\d(?<=[!?]\d)\d?\*"
    r"|\d(?<=[!?] \d)\d?(?=[^\S\n]*$|[^\S\n]+[-—–A-ZА-ЯЁ])",
    re.M,
)
# Ударение lib.ru - гласная между подчеркиваниями внутри слова («ноч_и_»), выделение - слово между ними
LIBRU_STRESS = re.compile(
    r"_(?<=[^\W\d_]_)([аеёиоуыэюяАЕЁИОУЫЭЮЯ])_|_([аеёиоуыэюяАЕЁИОУЫЭЮЯ])_(?=[^\W\d_])"
)
LIBRU_EMPHASIS = re.compile(r"_(?<![\w_]_)([^\W\d_][^_\n]*?)_(?![\w_])")
# Слово вразрядку через неразрывные пробелы («Ш\xa0у\xa0й\xa0с\xa0к\xa0и\xa0й») от первого пробела:
# выражение с символа, а не с класса букв, в десятки раз быстрее
SPACED_WORD = re.compile(
    r"\xa0(?<=[^\W\d_]\xa0)(?<![^\W\d_]{2}\xa0)[^\W\d_](?:\xa0[^\W\d_])+(?![^\W\d_])"
)
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("texts")


class RussianLiterature(Dataset):
    """
    Класс для работы с собранием русской классической литературы RusLit

    Описание:
        373 произведения 12 авторов XIX - начала XX века (37 млн символов): проза
        (264, от рассказов до романов), поэзия (73), публицистика Толстого (26)
        и драма (10). Год написания взят из файлов info.csv собрания, у 27
        произведений его нет; заголовок с именем автора и названием в начале текста
        срезается (strip_header), аппарат издания удаляется (clean_text)
        Тексты в общественном достоянии (на Kaggle - лицензия PDDL), собраны с сайтов
        LitLib, Wikisource и Ilibrary. Подходит для атрибуции авторства и сравнения жанров

    Ссылки:
        https://github.com/d0rj/RusLit
        https://www.kaggle.com/datasets/d0rj3228/russian-literature

    Примеры использования:
    Информация о наборе данных:
        >>> from pprint import pprint
        >>> from ruts.datasets import RussianLiterature
        >>> rl = RussianLiterature()
        >>> pprint(rl.info)
        {'author': 'd0rj',
         'description': 'Собрание русской классической литературы RusLit',
         'license': 'Общественное достояние (PDDL)',
         'url': 'https://github.com/d0rj/RusLit',
         'Наименование': 'russian_literature'}

    Итерация по набору данных:
        >>> for record in rl.get_records(genre='poems', author='Пушкин', limit=1):
        ...     pprint(record)
        {'author': 'Александр Пушкин',
         'file': ...Path('.../texts/russian_literature/poems/Pushkin/19 октября.txt'),
         'genre': 'poems',
         'id': 'poems/Pushkin/19 октября.txt',
         'text': 'Роняет лес багряный свой убор,...',
         'title': '19 октября',
         'year_from': 1825,
         'year_to': 1825}

    Аргументы:
        data_dir (str|Path): Путь к директории с набором данных

    Атрибуты:
        genres (tuple[str]): Кортеж жанров
        authors (dict[str, str]): Русские имена авторов по названиям папок

    Методы:
        check_data: Проверка наличия всех необходимых директорий и файлов в наборе данных
        download: Загрузка набора данных из сети
        get_texts: Получение текстов (без заголовков) из набора данных
        get_records: Получение записей (с заголовками) из набора данных
    """

    def __init__(self, *, data_dir: str | Path = DEFAULT_DATASET_DIR) -> None:
        super().__init__(NAME, meta=META)
        self.data_dir = to_path(data_dir).resolve()
        self.genres = GENRES
        self.authors = AUTHORS
        self._filepath = self.data_dir.joinpath(ARCHIVE)
        self._dirpath = self.data_dir.joinpath(NAME)

    @property
    def filepath(self) -> str | None:
        """
        Путь к каталогу текстов набора данных; None, пока набор не загружен
        """
        return str(self._dirpath) if self.__is_complete() else None

    def check_data(self) -> bool:
        """
        Проверка наличия всех необходимых директорий и файлов в наборе данных

        Вывод:
            bool: Результат проверки

        Исключения:
            DatasetNotFoundError: Если набор данных не обнаружен или неполон
        """
        if not self.__is_complete():
            msg = (
                f"Набор данных {NAME} не обнаружен или неполон\n"
                "Загрузите его, выполнив команды:\n"
                ">>> rl = RussianLiterature()\n"
                ">>> rl.download()"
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
        missing = not self.__is_complete()
        fetch_archive(
            DOWNLOAD_URL,
            self._filepath,
            ARCHIVE_SHA256,
            missing,
            force=force,
            user_agent=USER_AGENT,
        )
        self.check_data()

    def __is_complete(self) -> bool:
        """
        Проверка, что в папке каждого автора есть все тексты и info.csv

        Вывод:
            bool: Результат проверки
        """
        return is_complete(
            self._dirpath, TEXT_COUNTS, is_record=lambda path: path.suffix == ".txt"
        ) and all(
            self._dirpath.joinpath(author, "info.csv").is_file()
            for author in TEXT_COUNTS
            if author not in WITHOUT_INFO
        )

    def get_texts(
        self,
        *,
        genre: str | None = None,
        author: str | None = None,
        title: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[str, None, None]:
        """
        Получение текстов (без заголовков) из набора данных

        Аргументы:
            genre (str): Жанр из GENRES - prose, poems, publicism или drama
            author (str): Автор (слова русского имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[str]: Генератор текстов
        """
        fields, lengths = self.__get_filters(
            genre, author, title, year_from, year_to, min_len, max_len
        )
        check_limit(limit)
        for record in islice(self.__filtered_iter(fields, lengths), limit):
            yield record["text"]

    def get_records(
        self,
        *,
        genre: str | None = None,
        author: str | None = None,
        title: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        limit: int | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """
        Получение записей (с заголовками) из набора данных

        Аргументы:
            genre (str): Жанр из GENRES - prose, poems, publicism или drama
            author (str): Автор (слова русского имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)
            limit (int): Количество текстов

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        fields, lengths = self.__get_filters(
            genre, author, title, year_from, year_to, min_len, max_len
        )
        check_limit(limit)
        yield from islice(self.__filtered_iter(fields, lengths), limit)

    def __iter__(self) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по набору данных

        Описание:
            Жанры в порядке GENRES, внутри - папки авторов и файлы по алфавиту

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        return self.__iter_records([])

    def __iter_records(self, fields: Filters) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по записям, прошедшим фильтры полей

        Аргументы:
            fields (Filters): Фильтры-предикаты по полям записи без текста

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        self.check_data()
        for genre in self.genres:
            for author_dir, filepaths in self.__genre_files(genre):
                years = {
                    _title_key(title): value
                    for title, value in load_years(author_dir.joinpath("info.csv")).items()
                }
                author = self.authors.get(author_dir.name, author_dir.name)
                for filepath in filepaths:
                    year_from, year_to = years.get(_title_key(filepath.stem), (None, None))
                    record = {
                        "genre": genre,
                        "author": author,
                        "title": filepath.stem,
                        "year_from": year_from,
                        "year_to": year_to,
                    }
                    if all(filter_(record) for filter_ in fields):
                        key = (author_dir.name, filepath.stem)
                        raw = read_text(filepath)
                        if key in AUTHOR_BRACES:
                            raw = raw.replace("{", "").replace("}", "")
                        text = clean_text(raw)
                        if key in NUMBERED_NOTES:
                            text = _remove(NUMBERED_NOTE, text)
                        start, end = WORK_BOUNDS.get(key, (None, None))
                        text = trim_work(text, start=start, end=end)
                        text = strip_header(text, author, filepath.stem)
                        path = filepath.relative_to(self._dirpath).as_posix()
                        yield {"id": path, **record, "text": text, "file": filepath}

    def __genre_files(self, genre: str) -> Generator[tuple[Path, list[Path]], None, None]:
        """
        Папки авторов и файлы произведений жанра

        Аргументы:
            genre (str): Жанр из GENRES

        Вывод:
            generator[tuple[Path, list[Path]]]: Папка автора и файлы по алфавиту
        """
        for folder in ("prose", "poems") if genre == "drama" else (genre,):
            for author_dir in sorted(
                path for path in self._dirpath.joinpath(folder).iterdir() if path.is_dir()
            ):
                plays = DRAMA.get(author_dir.name, ())
                filepaths = [
                    path
                    for path in sorted(author_dir.glob("*.txt"))
                    if (path.stem in plays) == (genre == "drama")
                ]
                if filepaths:
                    yield author_dir, filepaths

    def __filtered_iter(
        self, fields: Filters, lengths: Filters
    ) -> Generator[dict[str, Any], None, None]:
        """
        Итерация по набору данных с учетом фильтров

        Аргументы:
            fields (Filters): Фильтры-предикаты по полям записи - до чтения текста
            lengths (Filters): Фильтры-предикаты по длине текста

        Вывод:
            generator[dict[str, object]]: Генератор записей
        """
        for record in self.__iter_records(fields):
            if all(filter_(record) for filter_ in lengths):
                yield record

    @staticmethod
    def __get_filters(
        genre: str | None,
        author: str | None,
        title: str | None,
        year_from: int | None,
        year_to: int | None,
        min_len: int | None,
        max_len: int | None,
    ) -> tuple[Filters, Filters]:
        """
        Получение фильтров по полям записи и по длине текста

        Описание:
            Произведения без года не проходят фильтры по годам

        Аргументы:
            genre (str): Жанр из GENRES
            author (str): Автор (слова русского имени или имя с инициалами, без учета регистра и буквы ё)
            title (str): Название (подстрока без учета регистра, буквы ё и пунктуации)
            year_from (int): Наименьший год написания
            year_to (int): Наибольший год написания
            min_len (int): Минимальная длина текста (в символах)
            max_len (int): Максимальная длина текста (в символах)

        Вывод:
            tuple[Filters, Filters]: Фильтры-предикаты по полям и по длине текста

        Исключения:
            ParameterError: Если некорректно выбран жанр
            ParameterError: Если наименьший год больше наибольшего
            ParameterError: Если минимальная длина текста не больше 0
            ParameterError: Если максимальная длина текста не больше 0
            ParameterError: Если минимальная длина текста больше максимальной
        """
        filters: Filters = []
        if genre is not None:
            if genre not in GENRES:
                raise ParameterError(f"Некорректно выбран жанр {GENRES} - {genre}")
            filters.append(lambda record: record["genre"] == genre)
        if author is not None:
            filters.append(name_filter("author", author))
        if title is not None:
            filters.append(substring_filter("title", title))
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
        return filters, length_filters(min_len, max_len)


def load_years(filepath: str | Path) -> dict[str, tuple[int | None, int | None]]:
    """
    Чтение годов написания произведений из файла info.csv

    Описание:
        Строки вида «название,год», год - 1825 или 1824-1825; отсутствующий файл
        дает пустой справочник

    Аргументы:
        filepath (str|Path): Путь к файлу info.csv

    Вывод:
        dict[str, tuple[int|None, int|None]]: Первый и последний год по названию
    """
    path = to_path(filepath)
    if not path.is_file():
        return {}
    years = {}
    for line in read_text(path).splitlines()[1:]:
        if "," not in line:
            continue
        title, _, value = line.rpartition(",")
        years[title.strip().strip('"')] = parse_years(value)
    return years


def parse_years(value: str) -> tuple[int | None, int | None]:
    """
    Разбор года написания из info.csv

    Аргументы:
        value (str): Год или диапазон годов через дефис

    Вывод:
        tuple[int|None, int|None]: Первый и последний год, None без года
    """
    match = re.fullmatch(r"\s*(\d{4})(?:\s*-\s*(\d{4}))?\s*", value)
    if not match:
        return None, None
    first = int(match.group(1))
    return first, int(match.group(2)) if match.group(2) else first


def strip_header(text: str, author: str, title: str) -> str:
    """
    Удаление заголовка с автором и названием из начала текста

    Описание:
        Первая строка срезается, если это имя автора записи (в том числе с отчеством,
        инициалами или фамилией впереди: «Л.Н.Толстой», «Горький Максим») отдельно
        или с названием записи («Валерий Брюсов. Бемоль»); следующая непустая строка,
        совпадающая с названием, тоже отбрасывается, повторенный заголовок срезается
        еще раз. Сравнение без учета регистра и буквы ё; заголовки в других формах
        остаются в тексте

    Аргументы:
        text (str): Текст файла
        author (str): Автор записи в виде «Имя Фамилия»
        title (str): Название записи

    Вывод:
        str: Текст без заголовка
    """
    lines = text.split("\n")
    name, surname = normalize_yo(author).split()[0], normalize_yo(author).split()[-1]
    given = rf"(?:{re.escape(name)}(?:\s+[^\W\d_]+)?|{re.escape(name[0])}\.\s*(?:[^\W\d_]\.)?)"
    header = re.compile(
        rf"^\s*(?:{given}\s*{re.escape(surname)}|{re.escape(surname)}\s+{given})"
        rf"\.?(?:\s+(?P<title>.+?))?\s*$"
    )
    while lines:
        match = header.match(normalize_yo(lines[0]))
        if not match:
            break
        remainder = _title_key(match.group("title") or "")
        if remainder and remainder != _title_key(title):
            break
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
        if lines and _title_key(lines[0]) == _title_key(title):
            lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    return "\n".join(lines).strip()


def clean_text(text: str) -> str:
    """
    Удаление аппарата издания из текста

    Описание:
        Удаляются примечания и сноски, в том числе авторские, комментарии и статьи
        издания, варианты, оглавления и переводы; HTML-коды раскодируются

    Аргументы:
        text (str): Текст файла

    Вывод:
        str: Текст без аппарата издания
    """
    text = SPACED_WORD.sub(lambda match: match.group().replace("\xa0", ""), html.unescape(text))
    text = LIBRU_STRESS.sub(lambda match: (match.group(1) or match.group(2)) + "\u0301", text)
    text = LIBRU_EMPHASIS.sub(r"\1", text)
    while match := APPARATUS.search(text):
        block = NOTE_LIST.match(text, match.end())
        if not block:
            text = text[: match.start()]
            break
        text = text[: match.start()] + text[block.end() :]
    text = _strip_contents(text)
    text = SOURCE_NOTES.sub("", text)
    text = CHAPTER_NOTES.sub("", text)
    text = NOTE_BLOCK.sub("", text)
    text = _until_stable(lambda text: _remove(INSERT, text, INSERT_MARK.search), text)
    text = _remove(NESTED_INSERT, text, INSERT_MARK.search)
    text = STAR_NOTE.sub("", NOTE_LINES.sub("", text))
    text = _remove_translation_lines(_remove(GLOSS, text))
    return _until_stable(
        lambda text: _remove(NOTE_DIGITS, _remove(NOTE_MARKER, text)), text
    ).strip()


def _remove_translation_lines(text: str) -> str:
    """Удаление строк перевода: поиск от пометы языка, а не от начала каждой строки"""
    parts = []
    last = 0
    for mark in LANGUAGE_MARK.finditer(text):
        start = text.rfind("\n", 0, mark.start()) + 1
        while start > 1 and text.endswith("//", 0, start - 1):
            start = text.rfind("\n", 0, start - 1) + 1
        if start >= last and (line := TRANSLATION_LINE.match(text, start)):
            parts.append(text[last:start])
            last = line.end()
    parts.append(text[last:])
    return "".join(parts)


def _until_stable(step: Callable[[str], str], text: str) -> str:
    """Повтор шага, пока текст меняется: вставка в вставке и метка за меткой сноски"""
    while (cleaned := step(text)) != text:
        text = cleaned
    return text


def _remove(pattern: re.Pattern[str], text: str, condition: Any = None) -> str:
    """
    Удаление совпадений вместе с пробелами перед ними

    Аргументы:
        pattern (re.Pattern): Выражение
        text (str): Текст
        condition (callable): Предикат строки совпадения; все совпадения по умолчанию

    Вывод:
        str: Текст без совпадений
    """
    parts = []
    last = 0
    for match in pattern.finditer(text):
        if condition is None or condition(match.group()):
            parts.append(text[last : match.start()].rstrip(" \t\xa0"))
            last = match.end()
    parts.append(text[last:])
    return "".join(parts)


def trim_work(text: str, *, start: str | None = None, end: str | None = None) -> str:
    """
    Выделение произведения из файла с чужим текстом

    Аргументы:
        text (str): Текст файла
        start (str): Строка перед началом произведения; без нее - текст с начала
        end (str): Строка после конца произведения; без нее - текст до конца

    Вывод:
        str: Текст произведения
    """
    lines = text.split("\n")
    keys = [line.strip() for line in lines]
    first = keys.index(start) + 1 if start in keys else 0
    last = keys.index(end, first) if end in keys[first:] else len(lines)
    return "\n".join(lines[first:last]).strip()


def _strip_contents(text: str) -> str:
    """
    Удаление оглавлений

    Аргументы:
        text (str): Текст

    Вывод:
        str: Текст без оглавлений
    """
    lines = text.split("\n")
    kept = []
    i = 0
    while i < len(lines):
        if CONTENTS.match(lines[i]):
            first: list[str] = []
            for j in range(i + 1, len(lines)):
                key = _entry_key(lines[j])
                if key in first:
                    i = j
                    break
                if key and len(first) < 3:
                    first.append(key)
            else:
                kept.append(lines[i])
                i += 1
            continue
        if not CONTENTS_ENTRY.match(lines[i]):
            kept.append(lines[i])
        i += 1
    return "\n".join(kept)


def _entry_key(line: str) -> str:
    return normalize_yo(re.sub(r"[\W\d_]", "", line).lower())


def _title_key(value: str) -> str:
    return normalize_yo(value.strip().strip('"«»').strip().rstrip(".?!…"))


def read_text(filepath: str | Path) -> str:
    """
    Чтение текстового файла набора данных

    Описание:
        Кодировки из ENCODINGS (UTF-8, затем cp1251) пробуются по порядку

    Аргументы:
        filepath (str|Path): Путь к файлу

    Вывод:
        str: Текст файла

    Исключения:
        DataFileError: Если файл не удалось прочитать ни в одной из кодировок
    """
    data = to_path(filepath).read_bytes()
    for encoding in ENCODINGS:
        try:
            return data.decode(encoding).lstrip("﻿").strip()
        except UnicodeDecodeError:
            continue
    raise DataFileError(f"Не удалось прочитать файл {filepath}")
