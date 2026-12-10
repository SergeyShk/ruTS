from __future__ import annotations

from collections.abc import Mapping
from re import Pattern
from typing import TYPE_CHECKING

import anyts
import anyts.basic_stats
from anyts.utils import check_integer, is_document

from .constants import (
    BASIC_STATS_DESC,
    COMPLEX_SYL_FACTOR,
    CORE_MESSAGES,
    LONG_WORD_LETTER_FACTOR,
)
from .exceptions import ParameterError
from .extractors import NUMBER_PATTERN, WordsExtractor
from .syllables import count_syllables
from .utils import (
    core_messages,
    document_words,
    get_document,
    strip_document_marks,
    strip_marks,
    with_core_messages,
)

if TYPE_CHECKING:
    from anyseg import Document

dash_pattern = with_core_messages(anyts.basic_stats.dash_pattern)

PUNCTUATION_MARKS = {**anyts.basic_stats.PUNCTUATION_MARKS, "„": "quotes"}
DASH_PATTERN = dash_pattern(conjunctions=("и", "или", "либо"), hanging_before_comma=True)


class BasicStats(anyts.basic_stats.BasicStats):
    """
    Класс для вычисления основных статистик текста

    Пример использования:
        >>> from ruts import BasicStats
        >>> text = "Существуют три вида лжи: ложь, наглая ложь и статистика"
        >>> bs = BasicStats(text)
        >>> bs.get_stats()
        {'c_letters': {1: 1, 3: 2, 4: 3, 6: 1, 10: 2},
         'c_syllables': {1: 5, 2: 1, 3: 1, 4: 2},
         'n_sents': 1,
         'n_words': 9,
         'n_unique_words': 8,
         'n_long_words': 3,
         'n_complex_words': 2,
         'n_simple_words': 7,
         'n_monosyllable_words': 5,
         'n_polysyllable_words': 4,
         'n_chars': 55,
         'n_letters': 45,
         'n_spaces': 8,
         'n_syllables': 18,
         'n_punctuations': 2,
         'letters_entropy': 2.19715972342414...,
         'syllables_entropy': 1.65774272650488...,
         'c_punctuations': {'comma': 1,
                            'period': 0,
                            'question': 0,
                            'exclamation': 0,
                            'ellipsis': 0,
                            'colon': 1,
                            'semicolon': 0,
                            'dash': 0,
                            'hyphen': 0,
                            'angle_quotes': 0,
                            'quotes': 0,
                            'parentheses': 0,
                            'other': 0}}

    Аргументы:
        source (str|Document): Источник данных (строка или Document);
            у Document слова - токены, предложения - его; знаки ударения и мягкие переносы не считаются (strip_marks)
        sents_extractor (SentsExtractor): Инструмент для извлечения предложений;
            если задан, применяется и к тексту Document
        words_extractor (WordsExtractor): Инструмент для извлечения слов;
            если задан, применяется и к тексту Document
        normalize (bool): Вычислять нормализованные статистики
        complex_syl_factor (int): Минимальное количество слогов в сложном слове
        long_word_letter_factor (int): Минимальное количество букв в длинном слове
        filter_nums (bool): Не считать числа (NUMBER_PATTERN) словами

    Атрибуты:
        c_letters (dict[int, int]): Распределение слов по количеству букв
        c_syllables (dict[int, int]): Распределение слов по количеству слогов
        n_sents (int): Количество предложений со словами
        n_words (int): Количество слов
        n_unique_words (int): Количество уникальных слов
        n_long_words (int): Количество длинных слов
        n_complex_words (int): Количество сложных слов
        n_simple_words (int): Количество простых слов
        n_monosyllable_words (int): Количество односложных слов
        n_polysyllable_words (int): Количество многосложных слов
        n_chars (int): Количество символов
        n_letters (int): Количество букв
        n_spaces (int): Количество пробелов
        n_syllables (int): Количество слогов
        n_punctuations (int): Количество знаков препинания
        letters_entropy (float): Энтропия Шеннона в битах распределения слов по количеству букв
        syllables_entropy (float): Энтропия Шеннона в битах распределения слов по количеству слогов
        c_punctuations (dict[str, int]): Распределение знаков препинания по типам
        p_unique_words (float): Нормализованное количество уникальных слов
        p_long_words (float): Нормализованное количество длинных слов
        p_complex_words (float): Нормализованное количество сложных слов
        p_simple_words (float): Нормализованное количество простых слов
        p_monosyllable_words (float): Нормализованное количество односложных слов
        p_polysyllable_words (float): Нормализованное количество многосложных слов
        p_letters (float): Нормализованное количество букв
        p_spaces (float): Нормализованное количество пробелов
        p_punctuations (float): Нормализованное количество знаков препинания

    Методы:
        count_syllables: Количество слогов слова по правилам русского языка
        count_punctuations: Количество знаков препинания текста по типам
        count_words_by_syllables: Количество слов с заданным минимальным числом слогов
        count_words_by_letters: Количество слов с заданным минимальным числом букв
        get_stats: Получение вычисленных статистик текста
        to_dataframe: Получение статистик таблицей из одной строки
        by_parts: Получение статистик каждого предложения, строки или абзаца
        describe: Прочтение статистики по шкале; шкал нет - None
        print_stats: Отображение вычисленных статистик текста с описанием на экран

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document
            или экстрактор другого типа
        SourceError: Если в источнике данных отсутствуют слова
        ParameterError: Если порог не целое число или меньше 1 или filter_nums не bool
    """

    stats_desc = BASIC_STATS_DESC
    number_pattern = NUMBER_PATTERN
    stats_headers = ("Статистика", "Значение")
    messages = CORE_MESSAGES

    def __init__(
        self,
        source: str | Document,
        *,
        sents_extractor: anyts.SentsExtractor | None = None,
        words_extractor: anyts.WordsExtractor | None = None,
        normalize: bool = False,
        complex_syl_factor: int = COMPLEX_SYL_FACTOR,
        long_word_letter_factor: int = LONG_WORD_LETTER_FACTOR,
        filter_nums: bool = False,
    ):
        if isinstance(source, str):
            source = strip_marks(source)
        elif is_document(source):
            source = strip_document_marks(get_document(source))
        super().__init__(
            source,
            sents_extractor=sents_extractor,
            words_extractor=words_extractor,
            normalize=normalize,
            complex_syl_factor=complex_syl_factor,
            long_word_letter_factor=long_word_letter_factor,
            filter_nums=filter_nums,
        )

    def parse(self, source: str | Document) -> Document:
        """Документ anySeg (ruts.utils.get_document)"""
        return get_document(source)

    def doc_words(self, document: Document) -> tuple[str, ...]:
        """Слова документа без знаков ударения и точки сокращения (ruts.utils.document_words)"""
        return document_words(document)

    def count_syllables(self, word: str) -> int:
        """
        Подсчет слогов слова по правилам русского языка

        Аргументы:
            word (str): Слово

        Вывод:
            int: Количество слогов
        """
        return count_syllables(word)

    def count_punctuations(self, text: str) -> dict[str, int]:
        """
        Подсчет знаков препинания текста по типам (count_punctuations)

        Аргументы:
            text (str): Строка текста

        Вывод:
            dict[str, int]: Число знаков каждого типа в порядке PUNCTUATION_TYPES
        """
        return count_punctuations(text)


def count_punctuations(
    text: str,
    *,
    marks: Mapping[str, str] = PUNCTUATION_MARKS,
    dash_pattern: Pattern[str] = DASH_PATTERN,
    messages: Mapping[str, str] | None = None,
) -> dict[str, int]:
    """
    Подсчет знаков препинания по типам

    Описание:
        Типы из PUNCTUATION_TYPES: запятые, точки, вопросительные и восклицательные
        знаки, многоточия («Кто там?..» - вопрос и многоточие), двоеточия, точки
        с запятой, тире (и дефис на месте тире: «- Ушли, - сказал он»), дефисы в словах
        и висячие дефисы («двух- и трёхкомнатные»), кавычки-ёлочки, прямые кавычки
        и лапки, скобки и прочие знаки

    Аргументы:
        text (str): Строка текста
        marks (dict[str, str]): Тип каждого знака
        dash_pattern (Pattern): Тире, набранные дефисами
        messages (dict[str, str]): Сообщения об ошибках по ключам; None - CORE_MESSAGES

    Вывод:
        dict[str, int]: Число знаков каждого типа в порядке PUNCTUATION_TYPES

    Исключения:
        SourceTypeError: Если текст не строка, знаки не словарь или тире
            не скомпилированное регулярное выражение
        ParameterError: Если знак не один символ или его тип неизвестен

    Пример использования:
        >>> from ruts.basic_stats import count_punctuations
        >>> counts = count_punctuations("- Кто там?.. - спросил он. „Никого“")
        >>> {kind: count for kind, count in counts.items() if count}
        {'period': 1, 'question': 1, 'ellipsis': 1, 'dash': 2, 'quotes': 2}
    """
    return anyts.basic_stats.count_punctuations(
        text, marks=marks, dash_pattern=dash_pattern, messages=core_messages(messages)
    )


def punctuation_profile(text: str, *, n_words: int | None = None) -> dict[str, float]:
    """
    Вычисление профиля пунктуации - частот знаков по типам на 1000 слов

    Описание:
        Частоты типов count_punctuations на 1000 слов и доля буквы ё среди букв е и ё
        (yo_share). Профиль зависит от оформления текста (типографские кавычки и тире,
        буква ё), его стоит смотреть отдельно от лингвистических признаков. Знаки
        ударения и мягкие переносы снимаются (strip_marks): ѐ считается буквой е

    Аргументы:
        text (str): Строка текста
        n_words (int): Число слов; если не задано, слова извлекаются WordsExtractor

    Вывод:
        dict[str, float]: Частоты типов на 1000 слов и yo_share; частоты - nan без слов,
            yo_share - без букв е и ё

    Исключения:
        SourceTypeError: Если текст не строка
        ParameterError: Если число слов не целое или отрицательно
    """
    if n_words is not None:
        check_integer(n_words, "n_words", message=CORE_MESSAGES["integer_param"])
        if n_words < 0:
            raise ParameterError("Число слов не может быть отрицательным")
    if isinstance(text, str):
        text = strip_marks(text)
    counts = count_punctuations(text)
    if n_words is None:
        n_words = len(WordsExtractor().extract(text))
    profile = {
        kind: count / n_words * 1000 if n_words else float("nan") for kind, count in counts.items()
    }
    lowered = text.lower()
    n_ye = lowered.count("е") + lowered.count("ё")
    profile["yo_share"] = lowered.count("ё") / n_ye if n_ye else float("nan")
    return profile
