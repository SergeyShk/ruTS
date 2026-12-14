from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from math import floor, isfinite, isinf, isnan, log10, nan
from numbers import Real
from typing import TYPE_CHECKING

import anyts
import anyts.readability_stats
from anyts.utils import check_integer, fold_form, is_document, is_number, safe_divide

from .basic_stats import BasicStats
from .constants import (
    CORE_MESSAGES,
    GRADE_AGE_LEVELS,
    LEVEL_NORM_BANDS,
    LEVEL_NORMS,
    LEVEL_NORMS_DESC,
    POSTGRADUATE_LEVEL,
    READABILITY_GRADE_STATS,
    READABILITY_LEVEL_SCALES,
    READABILITY_PRESETS,
    READABILITY_STATS_DESC,
    READING_EASE_GRADES,
    READING_SPEED_NORMS,
    READING_SPEED_WPM,
    SIS_GRADE_FREQ_STAGES,
    SIS_GRADE_STAGES,
    SMOG_COMPLEX_SYL_FACTOR,
)
from .exceptions import ParameterError, UnknownStatError
from .utils import core_messages, document_words, get_document, with_core_messages

if TYPE_CHECKING:
    from anyseg import Document

scale_level = with_core_messages(anyts.readability_stats.scale_level)
calc_gunning_fog_index = with_core_messages(anyts.readability_stats.calc_gunning_fog_index)
calc_lix = with_core_messages(anyts.readability_stats.calc_lix)
calc_rix = with_core_messages(anyts.readability_stats.calc_rix)


def _check_counts(**counts: int) -> None:
    """Проверка, что количества формулы - целые неотрицательные числа, по их параметрам"""
    for what, count in counts.items():
        check_integer(count, what, message=CORE_MESSAGES["integer_param"])
        if count < 0:
            raise ParameterError(CORE_MESSAGES["negative_param"].format(param=what))


# Ядро возвращает времена в порядке скоростей нормы, а ruTS - при верхней и нижней ее границе
_NORMS_FROM_MAX = {norm: speeds[::-1] for norm, speeds in READING_SPEED_NORMS.items()}


class ReadabilityStats(anyts.readability_stats.ReadabilityStats):
    """
    Класс для вычисления основных метрик удобочитаемости текста

    Описание:
        Коэффициенты формул, адаптированных для русского языка, задает пресет:
            plainrussian - проект Plain Russian Language (Бегтин)
            fiction - Оборнева (2005/2006), художественные тексты; тест Флеша-Кинкайда
                выше класса российской школы примерно на четыре класса
            academic - Соловьёв, Иванов, Солнышкина (2018), учебники 5-11 классов
        Пресет задает коэффициенты теста Флеша-Кинкайда и индекса Флеша, коэффициенты
        индексов Колман-Лиау, SMOG и ARI во всех пресетах - из plainrussian

    Пример использования:
        >>> from ruts import ReadabilityStats
        >>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
        >>> rs = ReadabilityStats(text)
        >>> rs.get_stats()
        {'flesch_kincaid_grade': -2.0633333333333326,
        'flesch_reading_ease': 87.16833333333334,
        'coleman_liau_index': 1.1700000000000053,
        'smog_index': 0.05,
        'automated_readability_index': 0.2941666666666656,
        'lix': 28.333333333333336,
        'rix': 2.0,
        'sis_grade': 1.5166666666666675,
        'matskovsky_index': 9.351,
        'tuldava': 1.96015209842613...,
        'dale_chall_index': 4.095000000000001,
        'gunning_fog_index': 6.0,
        'consensus_grade': 1.5,
        'reading_time': 0.08333333333333333}
        >>> rs.describe_grade()
        '1-3-й класс (6-8 лет)'
        >>> rs.describe("flesch_reading_ease"), rs.describe("rix")
        ('6-й класс', '6-й класс')

    Аргументы:
        source (str|Document|BasicStats): Источник данных - строка,
            Document или готовый объект BasicStats, чтобы не считать базовые статистики
            повторно
        sents_extractor (SentsExtractor): Инструмент для извлечения предложений; не
            используется для готового BasicStats
        words_extractor (WordsExtractor): Инструмент для извлечения слов; не используется
            для готового BasicStats
        preset (str): Пресет коэффициентов (plainrussian, fiction, academic); по умолчанию
            default_preset (plainrussian)
        filter_nums (bool): Не считать числа словами; None - атрибут класса filter_nums
            (True), для готового BasicStats - как в нем

    Атрибуты:
        bs (BasicStats): Объект основных статистик текста
        preset (str): Название пресета коэффициентов
        coefficients (dict[str, tuple[float, float, float]]): Коэффициенты формул пресета -
            копия READABILITY_PRESETS, которую можно менять у объекта; формула, которой
            в нем нет, считается с английскими коэффициентами ядра anyTS
        flesch_kincaid_grade (float): Тест Флеша-Кинкайда
        flesch_reading_ease (float): Индекс удобочитаемости Флеша
        coleman_liau_index (float): Индекс Колман-Лиау
        smog_index (float): Индекс SMOG
        automated_readability_index (float): Автоматический индекс удобочитаемости
        lix (float): Индекс удобочитаемости LIX
        rix (float): Индекс удобочитаемости RIX
        sis_grade (float): Формула Соловьёва, Иванова, Солнышкиной (2023)
        matskovsky_index (float): Формула Мацковского
        tuldava (float): Формула Тулдавы
        dale_chall_index (float): Индекс Дейла-Чейла в адаптации plainrussian
        gunning_fog_index (float): Индекс Ганнинга в адаптации plainrussian
        consensus_grade (float): Сводный класс по всем формулам класса и индексу Флеша
        reading_time (float): Время чтения в минутах при скорости 180 слов в минуту
        mu_index (float): Индекс µ ядра anyTS для испанского языка, вне get_stats

    Методы:
        sis_grade_by_stage: Формула Соловьёва, Иванова, Солнышкиной (2023) для ступени обучения
        sis_grade_by_freq: Формула Соловьёва, Иванова, Солнышкиной (2023) с частотностью слов
        describe_grade: Класс школы и возраст читателя для сводного класса или отдельной формулы
        describe_level: Полоса шкалы индекса Флеша, LIX или RIX
        describe: Прочтение любой метрики по ее шкале, None для метрики без шкалы
        reading_time_by_speed: Время чтения при заданной скорости
        reading_time_by_norm: Время чтения в границах нормы из справочника READING_SPEED_NORMS
        get_stats: Получение вычисленных метрик удобочитаемости текста
        to_dataframe: Получение статистик таблицей из одной строки
        by_parts: Получение статистик каждого предложения, строки или абзаца
        print_stats: Отображение вычисленных метрик удобочитаемости текста с описанием на экран

    Исключения:
        SourceTypeError: Если источник данных не строка, не Document
            и не BasicStats ruTS или экстрактор другого типа
        SourceError: Если в источнике данных отсутствуют слова или предложения
        ParameterError: Если пресет коэффициентов не строка или неизвестен, filter_nums
            не bool или расходится с готовым BasicStats
    """

    basic_stats_class = BasicStats
    filter_nums = True
    presets = READABILITY_PRESETS
    grade_stats = READABILITY_GRADE_STATS
    stats_desc = READABILITY_STATS_DESC
    stats_headers = ("Метрика", "Значение")
    smog_complex_syl_factor = SMOG_COMPLEX_SYL_FACTOR
    grade_age_levels = GRADE_AGE_LEVELS
    postgraduate_level = POSTGRADUATE_LEVEL
    level_scales = READABILITY_LEVEL_SCALES
    reading_ease_grades = READING_EASE_GRADES
    reading_speed = READING_SPEED_WPM
    reading_speed_norms = _NORMS_FROM_MAX
    messages = CORE_MESSAGES
    default_preset = "plainrussian"

    @property
    def sis_grade(self) -> float:
        return calc_sis_grade(self._n_word_letters, self.bs.n_words, self.bs.n_sents)

    @property
    def matskovsky_index(self) -> float:
        return calc_matskovsky_index(
            self.bs.count_words_by_syllables(4), self.bs.n_words, self.bs.n_sents
        )

    @property
    def tuldava(self) -> float:
        return calc_tuldava(self.bs.n_syllables, self.bs.n_words, self.bs.n_sents)

    @property
    def dale_chall_index(self) -> float:
        return calc_dale_chall_index(
            self.bs.count_words_by_syllables(self.smog_complex_syl_factor),
            self.bs.n_words,
            self.bs.n_sents,
        )

    @property
    def _n_word_letters(self) -> int:
        """Количество букв в учтенных словах, а не во всем тексте"""
        return sum(n_letters * count for n_letters, count in self.bs.c_letters.items())

    def sis_grade_by_stage(self, stage: str) -> float:
        """
        Вычисление формулы Соловьёва, Иванова, Солнышкиной (2023) для ступени обучения

        Аргументы:
            stage (str): Ступень обучения (2-4, 5-7, 8-11)

        Вывод:
            float: Значение формулы

        Исключения:
            ParameterError: Если указана неизвестная ступень обучения
        """
        _check_stage(stage, SIS_GRADE_STAGES)
        return calc_sis_grade(
            self._n_word_letters,
            self.bs.n_words,
            self.bs.n_sents,
            **dict(zip("abc", SIS_GRADE_STAGES[stage], strict=True)),
        )

    def sis_grade_by_freq(self, mean_ipm: float, *, stage: str | None = None) -> float:
        """
        Вычисление формулы Соловьёва, Иванова, Солнышкиной (2023) с частотностью слов

        Аргументы:
            mean_ipm (float): Средняя частотность знаменательных слов текста по словарю
                Ляшевской и Шарова (FREQ2), например LexicalStats(text).mean_ipm_content
            stage (str): Ступень обучения (2-4, 5-7, 8-11); если не задана,
                используется общая формула

        Вывод:
            float: Значение формулы

        Исключения:
            ParameterError: Если частотность не неотрицательное число или указана
                неизвестная ступень обучения
        """
        number: object = mean_ipm
        # nan (нет знаменательных слов в словаре) дает nan, а не ошибку
        if (
            isinstance(number, bool)
            or not isinstance(number, Real)
            or isinf(mean_ipm)
            or mean_ipm < 0
        ):
            raise ParameterError(
                f"Частотность должна быть неотрицательным числом, а не {mean_ipm!r}"
            )
        if stage is None:
            return calc_sis_grade_freq(
                self._n_word_letters, self.bs.n_words, self.bs.n_sents, mean_ipm
            )
        _check_stage(stage, SIS_GRADE_FREQ_STAGES)
        return calc_sis_grade_freq(
            self._n_word_letters,
            self.bs.n_words,
            self.bs.n_sents,
            mean_ipm,
            **dict(zip("abcd", SIS_GRADE_FREQ_STAGES[stage], strict=True)),
        )


def _check_stage(stage: str, stages: Mapping[str, tuple[float, ...]]) -> None:
    """Проверка ступени обучения формулы Соловьёва, Иванова, Солнышкиной"""
    if not isinstance(stage, str) or stage not in stages:
        raise ParameterError(
            f"Неизвестная ступень обучения: {stage!r}. Доступные ступени: {tuple(stages)}"
        )


def calc_flesch_kincaid_grade(
    n_syllables: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 0.318,
    b: float = 14.2,
    c: float = 30.5,
) -> float:
    """
    Вычисление теста Флеша-Кинкайда

    Описание:
        Результат - число лет обучения в американской школе, необходимых для понимания
        текста. Коэффициенты по умолчанию - из проекта Plain Russian Language (Бегтин),
        другие для русского языка:
            Оборнева (2005/2006): 0.5, 8.4, 15.59 - на школьных текстах выше класса
                российской школы примерно на четыре класса
            Соловьёв, Иванов, Солнышкина (2018, FKG_SIS): 0.36, 5.76, 11.97

    Ссылки:
        https://en.wikipedia.org/wiki/Flesch–Kincaid_readability_tests#Flesch–Kincaid_grade_level
        https://github.com/infoculture/plainrussian

    Аргументы:
        n_syllables (int): Количество слогов
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a
        b (float): Коэффициент b
        c (float): Коэффициент c

    Вывод:
        float: Значение теста, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return anyts.readability_stats.calc_flesch_kincaid_grade(
        n_syllables, n_words, n_sents, a=a, b=b, c=c, messages=CORE_MESSAGES
    )


def calc_flesch_reading_ease(
    n_syllables: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 1.3,
    b: float = 60.1,
    c: float = 206.835,
) -> float:
    """
    Вычисление индекса удобочитаемости Флеша

    Описание:
        Чем выше показатель, тем легче текст; шкала номинально от 0 до 100, но простейшие
        тексты выходят выше 100, а сложнейшие - ниже 0; полосы шкалы - READING_EASE_LEVELS
        Коэффициенты по умолчанию - Оборнева (2005/2006, вариант А), вариант Б тех же
        работ: 1.52, 65.14, 206.836

    Ссылки:
        https://ru.wikipedia.org/wiki/Индекс_удобочитаемости
        https://en.wikipedia.org/wiki/Flesch–Kincaid_readability_tests#Flesch_reading_ease

    Аргументы:
        n_syllables (int): Количество слогов
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a
        b (float): Коэффициент b
        c (float): Коэффициент c

    Вывод:
        float: Значение индекса, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return anyts.readability_stats.calc_flesch_reading_ease(
        n_syllables, n_words, n_sents, a=a, b=b, c=c, messages=CORE_MESSAGES
    )


def calc_coleman_liau_index(
    n_letters: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 0.055,
    b: float = 0.35,
    c: float = 20.33,
) -> float:
    """
    Вычисление индекса Колман-Лиау

    Описание:
        Результат - число лет обучения в американской школе, необходимых для понимания
        текста. Коэффициенты по умолчанию - из проекта Plain Russian Language (Бегтин)

    Ссылки:
        https://ru.wikipedia.org/wiki/Индекс_Колман_—_Лиау
        https://en.wikipedia.org/wiki/Coleman–Liau_index

    Аргументы:
        n_letters (int): Количество букв в словах
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a
        b (float): Коэффициент b
        c (float): Коэффициент c

    Вывод:
        float: Значение индекса, nan без слов

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return anyts.readability_stats.calc_coleman_liau_index(
        n_letters, n_words, n_sents, a=a, b=b, c=c, messages=CORE_MESSAGES
    )


def calc_smog_index(
    n_complex: int, n_sents: int, *, a: float = 1.1, b: float = 64.6, c: float = 0.05
) -> float:
    """
    Вычисление индекса SMOG

    Описание:
        Simple Measure of Gobbledygook («Простое измерение разглагольствований»)
        Результат - число лет обучения в американской школе, необходимых для понимания
        текста. Коэффициенты по умолчанию - из проекта Plain Russian Language (Бегтин),
        для сложных слов от 5 слогов, как их считает ReadabilityStats

    Ссылки:
        https://en.wikipedia.org/wiki/SMOG

    Аргументы:
        n_complex (int): Количество сложных слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a
        b (float): Коэффициент b
        c (float): Коэффициент c

    Вывод:
        float: Значение индекса, nan без предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return anyts.readability_stats.calc_smog_index(
        n_complex, n_sents, a=a, b=b, c=c, messages=CORE_MESSAGES
    )


def calc_automated_readability_index(
    n_letters: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 6.26,
    b: float = 0.2805,
    c: float = 31.04,
) -> float:
    """
    Вычисление автоматического индекса удобочитаемости

    Описание:
        Результат - число лет обучения в американской школе, необходимых для понимания
        текста: значение N от 1 до 12 соответствует возрасту N+5 - N+6 лет (1 - 6-7 лет,
        12 - 17-18 лет). Коэффициенты по умолчанию - из проекта Plain Russian Language
        (Бегтин)

    Ссылки:
        https://en.wikipedia.org/wiki/Automated_readability_index
        https://ru.wikipedia.org/wiki/Автоматический_индекс_удобочитаемости

    Аргументы:
        n_letters (int): Количество букв в словах
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a
        b (float): Коэффициент b
        c (float): Коэффициент c

    Вывод:
        float: Значение индекса, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return anyts.readability_stats.calc_automated_readability_index(
        n_letters, n_words, n_sents, a=a, b=b, c=c, messages=CORE_MESSAGES
    )


def calc_sis_grade(
    n_letters: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = -17.5,
    b: float = 0.56,
    c: float = 2.45,
) -> float:
    """
    Вычисление формулы Соловьёва, Иванова, Солнышкиной (2023)

    Описание:
        Формула удобочитаемости русских академических текстов по 154 учебникам для 2-11
        классов (Russian Academic Corpus). Результат - класс школы, средняя ошибка около
        одного класса. Коэффициенты по умолчанию - общей формулы, для ступеней обучения
        (2-4, 5-7 и 8-11 классы) - в справочнике SIS_GRADE_STAGES

    Ссылки:
        http://ftp.pdmi.ras.ru/pub/publicat/znsl/v529/p140.pdf
        https://link.springer.com/article/10.1007/s10958-024-07436-y

    Аргументы:
        n_letters (int): Количество букв в словах
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a (свободный член)
        b (float): Коэффициент b (при средней длине предложения в словах)
        c (float): Коэффициент c (при средней длине слова в буквах)

    Вывод:
        float: Значение формулы, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    _check_counts(n_letters=n_letters, n_words=n_words, n_sents=n_sents)
    return (
        a
        + safe_divide(b * n_words, n_sents, default=nan)
        + safe_divide(c * n_letters, n_words, default=nan)
    )


def calc_sis_grade_freq(
    n_letters: int,
    n_words: int,
    n_sents: int,
    mean_ipm: float,
    *,
    a: float = -14.46,
    b: float = 0.58,
    c: float = 2.15,
    d: float = -0.0026,
) -> float:
    """
    Вычисление формулы Соловьёва, Иванова, Солнышкиной (2023) с частотностью слов

    Описание:
        Общая формула с четвертым признаком FREQ2 - средней частотностью слов (ipm)
        по словарю Ляшевской и Шарова: чем чаще слова, тем ниже класс. FREQ2 статьи
        (200-1000) соответствует частотность знаменательных слов, а не всех слов
        (LexicalStats.mean_ipm_content). Коэффициенты по умолчанию - общей формулы,
        для ступеней обучения (2-4, 5-7 и 8-11 классы) - в справочнике SIS_GRADE_FREQ_STAGES

    Ссылки:
        http://ftp.pdmi.ras.ru/pub/publicat/znsl/v529/p140.pdf

    Аргументы:
        n_letters (int): Количество букв в словах
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        mean_ipm (float): Средняя частотность знаменательных слов (ipm)
        a (float): Коэффициент a (свободный член)
        b (float): Коэффициент b (при средней длине предложения в словах)
        c (float): Коэффициент c (при средней длине слова в буквах)
        d (float): Коэффициент d (при средней частотности)

    Вывод:
        float: Значение формулы, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    return calc_sis_grade(n_letters, n_words, n_sents, a=a, b=b, c=c) + d * mean_ipm


def calc_matskovsky_index(
    n_complex: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 0.62,
    b: float = 0.123,
    c: float = 0.051,
) -> float:
    """
    Вычисление формулы Мацковского

    Описание:
        Первая формула удобочитаемости для русского языка (Мацковский, 1976): чем выше
        показатель, тем сложнее текст. Сложное слово - от 4 слогов, как их считает
        ReadabilityStats

    Ссылки:
        https://dialogue-conf.org/media/4302/ivanovvv.pdf

    Аргументы:
        n_complex (int): Количество сложных слов
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a (при средней длине предложения в словах)
        b (float): Коэффициент b (при доле сложных слов в процентах)
        c (float): Коэффициент c (свободный член)

    Вывод:
        float: Значение формулы, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    _check_counts(n_complex=n_complex, n_words=n_words, n_sents=n_sents)
    return (
        safe_divide(a * n_words, n_sents, default=nan)
        + safe_divide(b * 100 * n_complex, n_words, default=nan)
        + c
    )


def calc_tuldava(n_syllables: int, n_words: int, n_sents: int) -> float:
    """
    Вычисление формулы Тулдавы

    Описание:
        Формула трудности текста Тулдавы (1975): среднее число слогов в слове, умноженное
        на десятичный логарифм средней длины предложения в словах; чем выше, тем сложнее
        текст. Шкалы и перевода в класс у нее нет, в сводный класс она не входит

    Ссылки:
        https://dialogue-conf.org/media/4302/ivanovvv.pdf

    Аргументы:
        n_syllables (int): Количество слогов
        n_words (int): Количество слов
        n_sents (int): Количество предложений

    Вывод:
        float: Значение формулы, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно

    Пример использования:
        >>> from ruts.readability_stats import calc_tuldava
        >>> calc_tuldava(n_syllables=200, n_words=100, n_sents=10)
        2.0
    """
    _check_counts(n_syllables=n_syllables, n_words=n_words, n_sents=n_sents)
    if not n_words or not n_sents:
        return nan
    return n_syllables / n_words * log10(n_words / n_sents)


def calc_dale_chall_index(
    n_complex: int,
    n_words: int,
    n_sents: int,
    *,
    a: float = 0.552,
    b: float = 0.273,
) -> float:
    """
    Вычисление индекса Дейла-Чейла

    Описание:
        Результат - число лет обучения в американской школе, необходимых для понимания
        текста. Адаптация проекта Plain Russian Language (Бегтин): вместо доли слов
        вне списка 3000 знакомых слов - доля сложных слов от 5 слогов, как их считает
        ReadabilityStats. Коэффициенты оригинальной формулы: 0.1579, 0.0496

    Ссылки:
        https://en.wikipedia.org/wiki/Dale–Chall_readability_formula
        https://github.com/infoculture/plainrussian

    Аргументы:
        n_complex (int): Количество сложных слов
        n_words (int): Количество слов
        n_sents (int): Количество предложений
        a (float): Коэффициент a (при доле сложных слов в процентах)
        b (float): Коэффициент b (при средней длине предложения в словах)

    Вывод:
        float: Значение индекса, nan без слов или предложений

    Исключения:
        ParameterError: Если количество не целое число или отрицательно
    """
    _check_counts(n_complex=n_complex, n_words=n_words, n_sents=n_sents)
    return safe_divide(a * 100 * n_complex, n_words, default=nan) + safe_divide(
        b * n_words, n_sents, default=nan
    )


def flesch_reading_ease_to_grade(
    flesch_reading_ease: float,
    *,
    grades: Iterable[tuple[float, float]] = READING_EASE_GRADES,
    below: float = 17,
) -> float:
    """
    Перевод индекса удобочитаемости Флеша в число лет обучения для сводного класса

    Описание:
        Класс первой полосы, нижней границы которой достигает значение, или below ниже
        последней границы; полосы по умолчанию - полосы шкалы READING_EASE_LEVELS:
            от 90 - 5, 80-90 - 6, 70-80 - 7, 60-70 - 8.5 (8-й и 9-й класс),
            50-60 - 10.5 (10-й и 11-й класс), 30-50 - 14 (университет),
            ниже 30 - 17 (выпускник университета)

    Аргументы:
        flesch_reading_ease (float): Значение индекса удобочитаемости Флеша
        grades (list[tuple[float, float]]): Нижние границы и их классы по убыванию границ
        below (float): Класс ниже последней границы

    Вывод:
        float: Число лет обучения

    Исключения:
        ParameterError: Если значение не конечное число
    """
    return anyts.readability_stats.flesch_reading_ease_to_grade(
        flesch_reading_ease, grades=grades, below=below, messages=CORE_MESSAGES
    )


def calc_consensus_grade(
    grades: Iterable[float],
    *,
    flesch_reading_ease: float | None = None,
    to_grade: Callable[[float], float] = flesch_reading_ease_to_grade,
    messages: Mapping[str, str] | None = None,
) -> float:
    """
    Вычисление сводного класса

    Описание:
        Медиана значений формул класса, округленных арифметически, вместе с индексом
        удобочитаемости Флеша, переведенным в число лет обучения функцией to_grade
        и добавленным без округления

    Аргументы:
        grades (list[float]): Значения формул класса
        flesch_reading_ease (float): Значение индекса удобочитаемости Флеша
        to_grade (Callable): Перевод индекса Флеша в число лет обучения
        messages (dict[str, str]): Сообщения об ошибках по ключам; None - CORE_MESSAGES

    Вывод:
        float: Сводный класс

    Исключения:
        SourceTypeError: Если to_grade нельзя вызвать
        ParameterError: Если значений нет или значение не конечное число
    """
    return anyts.readability_stats.calc_consensus_grade(
        grades,
        flesch_reading_ease=flesch_reading_ease,
        to_grade=to_grade,
        messages=core_messages(messages),
    )


def grade_to_age(
    grade: float,
    *,
    levels: tuple[tuple[int, int, str, str], ...] = GRADE_AGE_LEVELS,
    above: tuple[str, str] = POSTGRADUATE_LEVEL,
) -> str:
    """
    Получение класса школы и возраста читателя по значению формулы класса

    Описание:
        Соответствие взято из таблицы GRADE_TEXT проекта Plain Russian Language:
            1-3 - 1-3-й класс, 6-8 лет
            4-6 - 4-6-й класс, 9-11 лет
            7-9 - 7-9-й класс, 12-14 лет
            10-11 - 10-11-й класс, 15-16 лет
            12-14 - 1-3-й курс вуза, 17-19 лет
            15-17 - 4-6-й курс вуза, 20-22 года
            больше 17 - аспирантура, старше 22 лет
        Значение округляется арифметически, значения меньше 1 относятся к 1-3-му классу
        Применимо к формулам, результат которых - класс, и к сводному классу

    Ссылки:
        https://github.com/infoculture/plainrussian

    Аргументы:
        grade (float): Значение формулы класса
        levels (list[tuple[int, int, str, str]]): Ступени - первый и последний год,
            ступень и возраст - по возрастанию
        above (tuple[str, str]): Ступень и возраст после последней ступени

    Вывод:
        str: Класс школы и возраст читателя

    Исключения:
        ParameterError: Если значение не конечное число
    """
    return anyts.readability_stats.grade_to_age(
        grade, levels=levels, above=above, messages=CORE_MESSAGES
    )


def calc_reading_time(
    n_words: int,
    *,
    wpm: float = READING_SPEED_WPM,
    messages: Mapping[str, str] = CORE_MESSAGES,
) -> float:
    """
    Вычисление времени чтения текста

    Описание:
        Нормы скорости - в справочнике READING_SPEED_NORMS: про себя для взрослого -
        120-180 слов в минуту (Кузнецов и Хромов, 1991), вслух по ФГОС - от 25-40
        в 1-м классе до 90-110 в 4-м

    Аргументы:
        n_words (int): Количество слов
        wpm (float): Скорость чтения, слов в минуту
        messages (dict[str, str]): Сообщения об ошибках по ключам (CORE_MESSAGES)

    Вывод:
        float: Время чтения в минутах

    Исключения:
        ParameterError: Если скорость чтения не положительное число
    """
    return anyts.readability_stats.calc_reading_time(
        n_words, wpm=wpm, messages=core_messages(messages)
    )


def level_features(source: str | Document) -> dict[str, float]:
    """
    Признаки текста, для которых есть нормы ступеней обучения (LEVEL_NORMS)

    Описание:
        Слов в предложении, букв в слове, доля слов от пяти слогов (сложные слова SMOG),
        лексическое разнообразие MTLD и сводный класс - без чисел, как у формул
        удобочитаемости и норм (describe_level_norm). Признаки Document считаются
        по его тексту

    Аргументы:
        source (str|Document): Источник данных - строка или Document

    Вывод:
        dict[str, float]: Признаки по ключам LEVEL_NORMS_DESC

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document
        SourceError: Если в источнике данных отсутствуют слова или предложения

    Пример использования:
        >>> from ruts.readability_stats import level_features
        >>> features = level_features("Ног нет, а хожу. Рта нет, а скажу: когда спать, когда вставать.")
        >>> {stat: round(value, 2) for stat, value in features.items()}
        {'words_per_sent': 6.0, 'letters_per_word': 3.83, 'p_smog_complex_words': 0.0, 'mtld': 13.44, 'consensus_grade': -2.5}
    """
    document = get_document(source.text if is_document(source) else source)
    bs = BasicStats(document, filter_nums=True)
    n_words = bs.n_words
    words = [
        fold_form(word)
        for word in document_words(document)
        if not is_number(word, pattern=bs.number_pattern)
    ]
    return {
        "words_per_sent": n_words / bs.n_sents,
        "letters_per_word": sum(n * count for n, count in bs.c_letters.items()) / n_words,
        "p_smog_complex_words": bs.count_words_by_syllables(SMOG_COMPLEX_SYL_FACTOR) / n_words,
        "mtld": anyts.DiversityStats(words).mtld,
        "consensus_grade": ReadabilityStats(bs).consensus_grade,
    }


def level_norms(grade: float, *, genre: str = "fiction") -> dict[str, tuple[float, float]] | None:
    """
    Нормы признаков ступени обучения, к которой относится класс

    Описание:
        Класс относится к ступени GRADE_AGE_LEVELS, как в grade_to_age. Нормы - квартили
        q1-q3 признаков level_features у текстов жанра из LEVEL_NORMS: fiction -
        художественные тексты, ступени 1-3, 4-6 и 10-11-й класс; textbook - учебные,
        ступени 1-11-го класса. Результат - копия, справочник он не меняет

    Аргументы:
        grade (float): Класс читателя
        genre (str): Жанр норм (fiction, textbook)

    Вывод:
        dict[str, tuple[float, float]]|None: Обычный диапазон каждого признака
            по ключам LEVEL_NORMS_DESC; None для ступени без норм

    Исключения:
        ParameterError: Если класс не конечное число или жанр неизвестен

    Пример использования:
        >>> from ruts.readability_stats import level_norms
        >>> level_norms(2)["words_per_sent"], level_norms(8)
        ((7.4, 10.3), None)
        >>> level_norms(5, genre="textbook")["consensus_grade"]
        (6.5, 9.0)
    """
    number: object = grade
    if isinstance(number, bool) or not isinstance(number, Real) or not isfinite(grade):
        raise ParameterError(f"Класс должен быть конечным числом, а не {grade!r}")
    if not isinstance(genre, str) or genre not in LEVEL_NORMS:
        raise ParameterError(
            f"Неизвестный жанр норм: {genre!r}. Доступные жанры: {tuple(LEVEL_NORMS)}"
        )
    year = max(floor(grade + 0.5), GRADE_AGE_LEVELS[0][0])
    for low, high, _, _ in GRADE_AGE_LEVELS:
        if year <= high:
            norms = LEVEL_NORMS[genre].get(low)
            return None if norms is None else dict(norms)
    return None


def describe_level_norm(
    stat: str, value: float, grade: float, *, genre: str = "fiction"
) -> str | None:
    """
    Прочтение признака текста по нормам ступени обучения

    Описание:
        Значение признака level_features сравнивается с квартилями признака у текстов
        жанра и ступени класса (level_norms): ниже нижнего, между ними или выше
        верхнего - полосы LEVEL_NORM_BANDS

    Аргументы:
        stat (str): Название признака из LEVEL_NORMS_DESC
        value (float): Значение признака
        grade (float): Класс читателя
        genre (str): Жанр норм (fiction, textbook)

    Вывод:
        str|None: Полоса нормы; None для ступени без норм или неопределенного значения

    Исключения:
        UnknownStatError: Если признака нет в LEVEL_NORMS_DESC
        ParameterError: Если значение не число, класс не конечное число или жанр
            неизвестен

    Пример использования:
        >>> from ruts.readability_stats import describe_level_norm
        >>> describe_level_norm("words_per_sent", 6.0, 2), describe_level_norm("words_per_sent", 12, 5)
        ('ниже нормы ступени', 'в норме ступени')
        >>> describe_level_norm("consensus_grade", 8.0, 5), describe_level_norm(
        ...     "consensus_grade", 8.0, 5, genre="textbook"
        ... )
        ('выше нормы ступени', 'в норме ступени')
    """
    if not isinstance(stat, str) or stat not in LEVEL_NORMS_DESC:
        raise UnknownStatError(
            CORE_MESSAGES["unknown_stat"].format(stat=stat, stats=tuple(LEVEL_NORMS_DESC))
        )
    number: object = value
    if isinstance(number, bool) or not isinstance(number, Real):
        raise ParameterError(f"Значение признака должно быть числом, а не {type(value).__name__}")
    norms = level_norms(grade, genre=genre)
    if norms is None or isnan(value):
        return None
    low, high = norms[stat]
    below, within, above = LEVEL_NORM_BANDS
    return below if value < low else above if value > high else within
