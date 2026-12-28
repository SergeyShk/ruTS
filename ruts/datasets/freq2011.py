import anyts.datasets.freq_dict
from anyts.datasets.freq_dict import Entry as Entry

from ..constants import DEFAULT_DATA_DIR
from ..utils import normalize_yo
from .dataset import ArchiveDataset

NAME = "freq2011"
META = {
    "url": "https://dict.ruslang.ru/freq.php",
    "description": "Частотный словарь современного русского языка (на материалах НКРЯ)",
    "author": "Ляшевская О. Н., Шаров С. А.",
    "license": "Лицензия не указана, при использовании просьба ссылаться на первоисточник",
    "citation": (
        "Ляшевская О. Н., Шаров С. А. Частотный словарь современного русского языка "
        "(на материалах Национального корпуса русского языка). М.: Азбуковник, 2009."
    ),
}
DOWNLOAD_URL = "https://dict.ruslang.ru/Freq2011.zip"
ARCHIVE = "Freq2011.zip"
ARCHIVE_SHA256 = "1ae2950966c34c52355e4d5cb91f1cc715f1d50774af71cdf4319223130c7c6e"
FILENAME = "freqrnc2011.csv"
FILENAME_SHA256 = "a3742a5656a54e4ae164e8030769c4242e2ad8f5d73660d8614153e2f3c44f94"
CORPUS_SIZE = 92_000_000
POS_TAGS = (
    "s",
    "v",
    "a",
    "adv",
    "s.PROP",
    "intj",
    "part",
    "advpro",
    "pr",
    "conj",
    "apro",
    "spro",
    "num",
    "anum",
)
DEFAULT_DATASET_DIR = DEFAULT_DATA_DIR.joinpath("dicts")


class FreqDict(ArchiveDataset, anyts.datasets.freq_dict.FreqDict):
    """
    Класс для работы с частотным словарем Ляшевской и Шарова (Freq2011)

    Описание:
        52 138 лемм современного подкорпуса НКРЯ (1950-2007, 92 млн словоупотреблений)
        с частотой ipm, диапазоном R, коэффициентом Жуйана D и числом текстов. Словарь
        загружается с сайта dict.ruslang.ru, лицензия не указана, авторы просят ссылаться
        на первоисточник
        В статьях Entry (их 51 682) лемма нормализована (нижний регистр, ё заменена на е),
        а части речи одной леммы (а - союз, частица, междометие) склеены: ipm суммируется,
        R, D и число текстов берутся максимальные

    Ссылки:
        https://dict.ruslang.ru/freq.php
        https://dict.ruslang.ru/freq.pdf

    Примеры использования:
    Загрузка и информация о словаре:
        >>> from ruts.datasets import FreqDict
        >>> fd = FreqDict()
        >>> fd.download()  # doctest: +SKIP
        >>> fd.info['citation']
        'Ляшевская О. Н., Шаров С. А. Частотный словарь современного русского языка (на материалах Национального корпуса русского языка). М.: Азбуковник, 2009.'

    Поиск леммы:
        >>> fd.lookup('кот')
        Entry(lemma='кот', pos=('s',), ipm=40.3, range=98, dispersion=90, docs=947)
        >>> fd.ipm('котёнок'), fd.ipm('котоведение')
        (14.5, 0.0)

    Итерация по словарю:
        >>> for record in fd.get_records(pos='s', min_ipm=2700, limit=2):
        ...     print(record)
        {'lemma': 'год', 'pos': 's', 'ipm': 3727.5, 'range': 100, 'dispersion': 94, 'docs': 29477}
        {'lemma': 'человек', 'pos': 's', 'ipm': 2723.0, 'range': 100, 'dispersion': 97, 'docs': 20423}

    Аргументы:
        data_dir (str|Path): Путь к директории со словарем

    Атрибуты:
        entries (Mapping[str, Entry]): Справочник статей по нормализованной лемме
        min_ipm (float): Минимальная частота в словаре
        word_ipm (Mapping[str, float]): Частоты статей по нормализованной лемме - эталон keyness

    Методы:
        check_data: Проверка наличия файла словаря
        download: Загрузка словаря из сети
        lookup: Получение статьи по лемме
        ipm: Получение частоты леммы
        get_texts: Получение лемм словаря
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
    pos_tags = POS_TAGS

    @classmethod
    def fold(cls, lemma: str, /) -> str:
        """Нижний регистр, буква ё заменена на е (normalize_yo)"""
        return normalize_yo(lemma)
