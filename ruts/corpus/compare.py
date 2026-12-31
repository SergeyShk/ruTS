from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import nan

import anyts.corpus.compare
import pandas as pd
from anyts.corpus.compare import (
    COMPARISON_COLUMNS as COMPARISON_COLUMNS,
    WINDOW_UNSTABLE_DIVERSITY as WINDOW_UNSTABLE_DIVERSITY,
    Features as Features,
)
from anyts.extractors import FixedSentsExtractor, FixedWordsExtractor
from anyts.utils import check_bool, count_words_by_spans

from ..basic_stats import BasicStats, punctuation_profile
from ..cohesion_stats import CohesionStats
from ..constants import (
    CLOSING_MARKS,
    CORE_MESSAGES,
    MORPHOLOGY_STATS_DESC,
    OPENING_MARKS,
    SYMMETRIC_MARKS,
)
from ..diversity_stats import DiversityStats
from ..exceptions import SourceTypeError
from ..lexical_stats import is_number
from ..morph_stats import MorphStats
from ..readability_stats import ReadabilityStats
from ..syntax_stats import SyntaxStats
from ..utils import (
    core_messages,
    iter_text_sents,
    iter_text_words,
    parse_document,
    with_core_messages,
)

# Признаки ядра и доли морфологии, которые монотонно повторяют другие или постоянны
REDUNDANT_FEATURES = anyts.corpus.compare.REDUNDANT_FEATURES | frozenset(
    {
        "morph_gender_Com",
        "morph_mood_Ind",
        "morph_voice_Act",
        "morph_number_Sing",
        "morph_aspect_Imp",
        "morph_animacy_Inan",
        "morph_transitivity_Intr",
        "morph_involvement_Ex",
    }
)

bootstrap_median_diff = with_core_messages(anyts.corpus.compare.bootstrap_median_diff)
calc_cliff_delta = with_core_messages(anyts.corpus.compare.calc_cliff_delta)
calc_cohen_d = with_core_messages(anyts.corpus.compare.calc_cohen_d)
check_comparison_params = with_core_messages(anyts.corpus.compare.check_comparison_params)
compare_features = with_core_messages(anyts.corpus.compare.compare_features)
holm_correction = with_core_messages(anyts.corpus.compare.holm_correction)


def split_windows(
    text: str, *, window: int | None = 1000, min_words: int | None = None
) -> list[str]:
    """
    Разбиение текста на окна по словам

    Описание:
        Текст режется подряд на окна ровно по window слов; неполный остаток в конце
        становится окном, только если в нем не меньше min_words слов. Граница проходит
        перед первым словом окна и открывающими знаками перед ним (кавычки, скобки, тире)

    Аргументы:
        text (str): Строка текста
        window (int): Размер окна в словах; None - текст целиком
        min_words (int): Наименьшее число слов в окне; None - окно целиком,
            при window=None - одно слово

    Вывод:
        list[str]: Окна текста; пустой список для текста без слов или короче min_words

    Исключения:
        SourceTypeError: Если текст не строка
        ParameterError: Если размер окна или min_words меньше единицы или min_words
            больше окна
    """
    return anyts.corpus.compare.split_windows(
        text,
        window=window,
        min_words=min_words,
        tokenize=iter_text_words,
        opening_marks=OPENING_MARKS,
        symmetric_marks=SYMMETRIC_MARKS,
        closing_marks=CLOSING_MARKS,
        messages=CORE_MESSAGES,
    )


def text_features(text: str, *, syntax: bool = True) -> dict[str, float]:
    """
    Вычисление признаков текста для сравнения корпусов

    Описание:
        Признаки с префиксом по источнику:
            basic_ - доли длинных, сложных, простых, одно- и многосложных слов, букв,
                пробелов и знаков препинания, буквы и слоги на слово (BasicStats)
            readability_ - формулы удобочитаемости и сводный класс (ReadabilityStats)
            diversity_ - меры лексического разнообразия, кроме неустойчивых на окне
                (WINDOW_UNSTABLE_DIVERSITY; DiversityStats)
            morph_ - доли частей речи и значений признаков (MorphStats), например
                morph_pos_NOUN, morph_case_Gen: у частей речи и признаков с одним
                значением (отрицание, краткая форма) - среди всех слов, у остальных -
                среди слов с этим признаком, nan, если его нет в окне
            sents_ - средняя длина предложения, ее разброс и автокорреляция соседних длин
            punct_ - частоты знаков на 1000 слов и доля буквы ё
            cohesion_ - статистики связности, кроме повторов между абзацами (CohesionStats)
            syntax_ - синтаксические статистики разбора ruSyntax (SyntaxStats)
        Признаки, повторяющие другие, отброшены (REDUNDANT_FEATURES). Доли пробелов,
        букв и знаков считаются по символам как есть: верстку издания (отступы,
        двойные пробелы) стоит выровнять заранее

    Аргументы:
        text (str): Строка текста
        syntax (bool): Считать синтаксические признаки; False - без разбора ruSyntax, быстрее

    Вывод:
        dict[str, float]: Признаки; неопределенные значения - nan

    Исключения:
        SourceTypeError: Если текст не строка
        ParameterError: Если syntax не логическое значение
        SourceError: Если в тексте нет слов
    """
    if not isinstance(text, str):
        raise SourceTypeError(f"Ожидается строка текста, а не {type(text).__name__}")
    check_bool(syntax, "syntax", message=CORE_MESSAGES["bool_param"])
    positions = list(iter_text_words(text))
    spans = [(start, stop) for start, stop, sent in iter_text_sents(text) if sent.strip()]
    words = FixedWordsExtractor(tuple(word for _, _, word in positions))
    sents = FixedSentsExtractor(tuple(text[start:stop] for start, stop in spans))
    basic = BasicStats(text, sents_extractor=sents, words_extractor=words, normalize=True)
    features: dict[str, float] = {}
    for key in (
        "p_long_words",
        "p_complex_words",
        "p_simple_words",
        "p_monosyllable_words",
        "p_polysyllable_words",
        "p_letters",
        "p_spaces",
        "p_punctuations",
    ):
        features[f"basic_{key}"] = float(getattr(basic, key))
    features["basic_letters_per_word"] = basic.n_letters / basic.n_words
    features["basic_syllables_per_word"] = basic.n_syllables / basic.n_words
    # Формулы, как ReadabilityStats, не считают чисел, базовые признаки - считают
    unnumbered = BasicStats(
        text, sents_extractor=sents, words_extractor=words, normalize=True, filter_nums=True
    )
    for key, score in ReadabilityStats(unnumbered).get_stats().items():
        features[f"readability_{key}"] = float(score)
    lowered = FixedWordsExtractor(tuple(word.lower() for word in words.words))
    diversity = DiversityStats(text, words_extractor=lowered)
    for key in diversity.stat_names():
        if f"diversity_{key}" not in WINDOW_UNSTABLE_DIVERSITY:
            features[f"diversity_{key}"] = float(getattr(diversity, key))
    morph = MorphStats(text)
    n_words = len(morph.words)
    stats = morph.get_stats(filter_none=True)
    for category, desc in MORPHOLOGY_STATS_DESC.items():
        counts = stats.get(category, {})
        single = category == "pos" or len(desc["values"]) == 1
        denominator = n_words if single else sum(counts.values())
        for label in desc["values"]:
            features[f"morph_{category}_{label}"] = (
                counts.get(label, 0) / denominator if denominator else nan
            )
    features.update(
        sentence_rhythm(count_words_by_spans([start for start, _, _ in positions], spans))
    )
    features.update(
        (f"punct_{key}", float(value))
        for key, value in punctuation_profile(text, n_words=basic.n_words).items()
    )
    features.update(
        (f"cohesion_{key}", float(value))
        for key, value in CohesionStats(text, sents_extractor=sents).get_stats().items()
        if not key.endswith("_para")
    )
    if syntax:
        features.update(
            (f"syntax_{key}", float(value))
            for key, value in SyntaxStats(parse_document(text)).get_stats().items()
        )
    return {key: value for key, value in features.items() if key not in REDUNDANT_FEATURES}


def sentence_rhythm(
    lengths: Sequence[int], *, messages: Mapping[str, str] | None = None
) -> dict[str, float]:
    """
    Вычисление признаков ритма предложений

    Описание:
        Средняя длина предложения в словах, стандартное отклонение, коэффициент
        вариации и автокорреляция лага 1 - связь длин соседних предложений
        (Yule 1939); автокорреляция требует не меньше трех предложений

    Аргументы:
        lengths (list[int]): Длины предложений в словах
        messages (dict[str, str]): Сообщения об ошибках по ключам; None - CORE_MESSAGES

    Вывод:
        dict[str, float]: Признаки sents_mean, sents_std, sents_cv, sents_autocorr

    Исключения:
        SourceTypeError: Если длины не список целых чисел
        SourceError: Если длина отрицательна
    """
    return anyts.corpus.compare.sentence_rhythm(lengths, messages=core_messages(messages))


def _only_numbers(window: str) -> bool:
    """Для окон числа - слова, а для удобочитаемости - нет"""
    return all(
        is_number(word) or not any(map(str.isalpha, word)) for *_, word in iter_text_words(window)
    )


def corpus_features(
    texts: Sequence[str],
    *,
    window: int | None = 1000,
    features: Features = text_features,
    min_words: int | None = None,
) -> pd.DataFrame:
    """
    Вычисление признаков окон корпуса

    Описание:
        Каждый текст режется на окна (split_windows), для каждого окна считаются
        признаки; строки - окна с индексом (номер текста, номер окна), столбцы -
        признаки. Тексты без слов, кроме чисел, и окна короче min_words пропускаются

    Аргументы:
        texts (list[str]): Тексты корпуса
        window (int): Размер окна в словах; None - тексты целиком
        features (callable): Функция признаков текста; по умолчанию text_features
        min_words (int): Наименьшее число слов в окне; None - окно целиком,
            при window=None - одно слово

    Вывод:
        DataFrame: Признаки окон

    Исключения:
        SourceError: Если в корпусе нет окна из min_words и более слов
        ParameterError: Если размер окна или min_words меньше единицы или min_words
            больше окна
    """
    return anyts.corpus.compare.corpus_features(
        texts,
        features,
        window=window,
        min_words=min_words,
        split=split_windows,
        skip=_only_numbers,
        messages=CORE_MESSAGES,
    )


def compare_corpora(
    a: Sequence[str],
    b: Sequence[str],
    *,
    window: int | None = 1000,
    features: Features | None = None,
    labels: tuple[str, str] = ("A", "B"),
    n_bootstrap: int = 1000,
    seed: int | None = 0,
    min_words: int | None = None,
) -> pd.DataFrame:
    """
    Сравнение двух корпусов по всем признакам текста

    Описание:
        Тексты обоих корпусов режутся на окна одного размера; по значениям признака
        в окнах A и B считаются средние и медианы, разность медиан с перцентильным
        бутстрэп-интервалом 95%, d Коэна, дельта Клиффа, AUC признака как одиночного
        классификатора (доля пар окон, где значение в A больше, чем в B, ничьи
        за половину; дельта Клиффа равна 2·AUC − 1), U-критерий Манна-Уитни
        с двусторонним p-значением и поправкой Холма на число признаков.
        Неопределенные и бесконечные значения отбрасываются, при менее чем двух
        значениях на стороне статистики признака - nan. Строки отсортированы
        по убыванию модуля дельты Клиффа, сначала признаки с p_holm меньше 0,05,
        признаки без статистик - в конце. Для
        отдельных слов - keyness

    Ссылки:
        https://doi.org/10.1037/0033-2909.114.3.494
        https://en.wikipedia.org/wiki/Mann–Whitney_U_test

    Аргументы:
        a (list[str]): Тексты первого корпуса
        b (list[str]): Тексты второго корпуса
        window (int): Размер окна в словах; None - тексты целиком
        features (callable): Функция признаков текста; None - text_features
        labels (tuple[str, str]): Имена корпусов для столбцов (mean_<a>, ...)
        n_bootstrap (int): Число выборок бутстрэпа
        seed (int): Зерно генератора случайных чисел; None - случайное
        min_words (int): Наименьшее число слов в окне; None - окно целиком,
            при window=None - одно слово

    Вывод:
        DataFrame: Признаки × статистики сравнения (COMPARISON_COLUMNS
            с именами корпусов в столбцах)

    Исключения:
        SourceError: Если в одном из корпусов нет окна из min_words и более слов
        ParameterError: Если размер окна или min_words меньше единицы или min_words
            больше окна
        ParameterError: Если число выборок меньше единицы
    """
    return anyts.corpus.compare.compare_corpora(
        a,
        b,
        text_features if features is None else features,
        window=window,
        min_words=min_words,
        labels=labels,
        n_bootstrap=n_bootstrap,
        seed=seed,
        split=split_windows,
        skip=_only_numbers,
        messages=CORE_MESSAGES,
    )
