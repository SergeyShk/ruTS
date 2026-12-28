from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping, Sequence
from functools import cached_property, lru_cache
from math import nan
from typing import TYPE_CHECKING

import anyts.style_stats
import rumorph
from anyts.constants import NAUSEA_TOP_N
from anyts.style_stats import WordFlags
from anyts.utils import (
    check_words,
    fold_form,
    has_words,
    is_document,
    is_punctuation,
    safe_divide,
)

from .constants import (
    CLICHES_BEFORE_GENITIVE,
    CLICHES_NOT_AFTER_POSITION_VERB,
    COMPOUND_PREPOSITIONS,
    CONTEXT_BREAKS,
    CORE_MESSAGES,
    LIGHT_NOUNS,
    OFFICIALESE_CLICHES,
    PARENTHETICALS,
    POSITION_VERBS,
    STOPWORD_POS,
    STYLE_NORMS,
    STYLE_STATS_DESC,
    WATER_POS,
)
from .exceptions import SourceError, SourceTypeError
from .utils import (
    _RUSSIAN,
    _analyze_words,
    _document_analyses,
    _parse_all,
    _parse_word,
    _word_cache,
    document_words,
    is_parenthetical_analysis,
    is_predicative,
    is_pronominal,
    is_verbal_noun,
    normalize_yo,
    with_core_messages,
)

# Слов с каждой стороны вхождения штампа, по которым ruMorph разбирает его соседа
CONTEXT_WINDOW = 4

if TYPE_CHECKING:
    from anyseg import Document

calc_classic_nausea = with_core_messages(anyts.style_stats.calc_classic_nausea)
calc_spam = with_core_messages(anyts.style_stats.calc_spam)


def check_params(top_n: int) -> None:
    """
    Проверка параметров SEO-метрик

    Аргументы:
        top_n (int): Количество самых частых слов

    Исключения:
        ParameterError: Если количество самых частых слов не целое число или меньше единицы
    """
    anyts.style_stats.check_params(top_n, messages=CORE_MESSAGES)


class StyleStats(anyts.style_stats.StyleStats):
    """
    Класс для вычисления SEO-метрик стиля и качества текста

    Описание:
        Расширяет StyleStats ядра anyTS крючками русского языка: стоп-слова, «вода»,
        вводные слова и существительные - по разбору ruMorph в контексте предложения,
        тошнота и водность по словам экстрактора - по первому разбору,
        словосочетания сравниваются без буквы ё и находятся в любой форме глагола,
        нормы сервисов - STYLE_NORMS. Слова - без знаков ударения и точки сокращения

    Пример использования:
        >>> from ruts import StyleStats
        >>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
        >>> ss = StyleStats(text)
        >>> ss.get_stats()
        {'classic_nausea': 1.7320508075688772,
        'academic_nausea': 53.333333333333336,
        'water': 33.333333333333336,
        'spam': 26.666666666666668,
        'zipf_naturalness': 33.333333333333336,
        'verbal_nouns': 0.0,
        'compound_prepositions': 0.0,
        'parentheticals': 0.0,
        'cliches': 0.0}
        >>> ss.keyword_density("когда", "нет а")
        {'когда': 20.0, 'нет а': 13.333333333333334}
        >>> ss.describe("water"), ss.describe("academic_nausea")
        ('высокая водность по Text.ru', 'выше нормы Advego')
        >>> StyleStats("В целях повышения качества в кратчайшие сроки, как правило, проводится проверка").markers()
        {'verbal_nouns': ('повышения',),
        'compound_prepositions': ('в целях',),
        'parentheticals': ('как правило',),
        'cliches': ('в кратчайшие сроки',)}

    Аргументы:
        source (str|Document): Источник данных (строка или Document)
        words_extractor (WordsExtractor): Инструмент для извлечения слов;
            если задан, применяется и к тексту Document
        stopwords (list[str]): Список слов «воды» для водности; если не задан - is_water_word
        top_n (int): Количество самых частых слов для академической тошноты
            и естественности по Ципфу
        cliches (list[str]): Список штампов; если не задан, используется OFFICIALESE_CLICHES
        nausea_stopwords (list[str]): Список стоп-слов для академической тошноты; если
            не задан - is_stopword

    Атрибуты:
        words (tuple[str]): Кортеж извлеченных слов
        forms (tuple[str]): Кортеж словоформ, приведенных fold_form, без фильтрации
        classic_nausea (float): Классическая тошнота
        academic_nausea (float): Академическая тошнота в процентах
        water (float): Водность в процентах
        spam (float): Заспамленность в процентах
        zipf_naturalness (float): Естественность по Ципфу в процентах
        verbal_nouns (float): Доля отглагольных существительных среди существительных в процентах
        compound_prepositions (float): Производных предлогов на 100 слов
        parentheticals (float): Вводных слов на 100 слов
        cliches (float): Штампов на 100 слов

    Методы:
        keyword_density: Плотность ключевых слов и фраз
        nausea_words: Самые частые значимые слова академической тошноты
        markers: Найденные маркеры канцелярита
        describe: Прочтение метрики стиля по нормам SEO-сервисов
        get_stats: Получение вычисленных метрик стиля текста
        to_dataframe: Получение статистик таблицей из одной строки
        by_parts: Получение статистик каждого предложения, строки или абзаца
        print_stats: Отображение вычисленных метрик стиля текста с описанием на экран

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document,
            экстрактор другого типа или список не список строк
        SourceError: Если в источнике данных отсутствуют слова
        ParameterError: Если количество самых частых слов не целое число или меньше единицы
    """

    language = _RUSSIAN
    # Слова разбирают doc_flags и nouns
    annotations = ()
    compound_prepositions_list = COMPOUND_PREPOSITIONS
    parentheticals_list = PARENTHETICALS
    cliches_list = OFFICIALESE_CLICHES
    level_scales = STYLE_NORMS
    stats_desc = STYLE_STATS_DESC
    stats_headers = ("Метрика", "Значение")
    messages = CORE_MESSAGES

    def normalize(self, word: str) -> str:
        """Нижний регистр без буквы ё и знаков ударения (normalize_yo)"""
        return normalize_yo(word)

    def doc_words(self, document: Document) -> tuple[str, ...]:
        """Слова документа (ruts.utils.document_words), приведенные fold_form; номера их
        предложений и знаки между ними нужны штампам в контексте"""
        sentences, breaks = [], []
        pending = False
        for token in document.tokens:
            if has_words(token.text):
                sentences.append(token.sentence.index)
                breaks.append(pending)
                pending = False
            else:
                pending = pending or not CONTEXT_BREAKS.isdisjoint(token.text)
        self._form_sentences, self._form_breaks = tuple(sentences), tuple(breaks)
        self._document: Document | None = document
        return tuple(map(fold_form, document_words(document)))

    def doc_flags(self, document: Document) -> WordFlags:
        """Стоп-слова, «вода» и вводные слова по разборам ruMorph в контексте (_doc_flags)"""
        return _doc_flags(document)

    def is_stopword(self, word: str) -> bool:
        """Стоп-слово академической тошноты по разметке ruMorph (is_stopword)"""
        return is_stopword(word)

    def is_water_word(self, word: str) -> bool:
        """«Вода» по разметке ruMorph (is_water_word)"""
        return is_water_word(word)

    def is_parenthetical(self, word: str) -> bool:
        """Вводное слово по помете Prnt ruMorph или PARENTHETICAL_WORDS (is_parenthetical)"""
        return is_parenthetical(word)

    def expand_phrases(self, text: Sequence[str], phrases: Collection[str]) -> dict[str, str]:
        """Словосочетания с формами их глаголов из текста (expand_phrases)"""
        return expand_phrases(text, phrases)

    def is_phrase_match(self, text: Sequence[str], phrase: str, start: int, end: int) -> bool:
        """Вводное словосочетание - обособленное (_is_set_off), штамп - в своем контексте
        (is_cliche_in_context) по предложениям слов и знакам между ними"""
        if phrase in self.parentheticals_list:
            return _is_set_off(text, start, end, self._form_sentences, self._form_breaks)
        return is_cliche_in_context(
            text, phrase, start, end, sentences=self._form_sentences, breaks=self._form_breaks
        )

    def nouns(self) -> list[tuple[str, str]]:
        """Существительные словоформ по разборам ruMorph в контексте (_document_analyses) с леммами"""
        return list(self._noun_pairs)

    @cached_property
    def _noun_pairs(self) -> tuple[tuple[str, str], ...]:
        """Существительные nouns при первом обращении; документ после этого не хранится"""
        document = self._document
        if document is not None:
            # Сохраняются до удаления документа - для других потоков
            self._noun_pairs = tuple(
                (form, analysis.lemma)
                for form, analysis in zip(self.forms, _document_analyses(document), strict=True)
                if analysis.pos == "NOUN"
            )
            self._document = None
        nouns: tuple[tuple[str, str], ...] = vars(self)["_noun_pairs"]
        return nouns

    def is_verbal_noun(self, lemma: str) -> bool:
        """Отглагольное существительное (ruts.utils.is_verbal_noun)"""
        return is_verbal_noun(lemma)


def is_cliche_in_context(
    text: Sequence[str],
    phrase: str,
    start: int,
    end: int,
    *,
    sentences: Sequence[int] | None = None,
    breaks: Sequence[bool] | None = None,
) -> bool:
    """
    Проверка, считается ли вхождение штампа в своем контексте

    Описание:
        Штамп из CLICHES_BEFORE_GENITIVE - только перед словом в родительном падеже, если
        существительное за ним - не источник света и не время суток из LIGHT_NOUNS (в свете
        решений, в свете изложенного, но жить в свете, в свете фонаря); из
        CLICHES_NOT_AFTER_POSITION_VERB - кроме как после глагола положения из POSITION_VERBS,
        перед существительным в родительном падеже и перед «где» (организуются на местах, но
        стояли на местах, на местах боев). Сосед - слово того же предложения без знака из
        CONTEXT_BREAKS между ними; его разбирает ruMorph в окне из CONTEXT_WINDOW слов
        с каждой стороны. Остальные словосочетания считаются всегда

    Аргументы:
        text (list[str]): Слова текста
        phrase (str): Словосочетание списка, которому соответствует вхождение
        start (int): Номер первого слова вхождения
        end (int): Номер слова после него
        sentences (list[int]): Номер предложения каждого слова; без него весь текст -
            одно предложение
        breaks (list[bool]): Стоит ли перед словом знак из CONTEXT_BREAKS; без него знаков нет

    Вывод:
        bool: Результат проверки
    """
    if phrase in CLICHES_BEFORE_GENITIVE:
        if not _adjacent(text, sentences, breaks, end - 1):
            return False
        analyses = _window_analyses(text, sentences, end)
        following = analyses[end]
        if following is None or following.feats.get("Case") != "Gen":
            return False
        noun = _next_noun(analyses, breaks, end)
        return noun is None or normalize_yo(noun.lemma) not in LIGHT_NOUNS
    if phrase in CLICHES_NOT_AFTER_POSITION_VERB:
        if _same_sentence(text, sentences, end - 1, end) and normalize_yo(text[end]) == "где":
            return False
        if _adjacent(text, sentences, breaks, end - 1):
            following = _window_analyses(text, sentences, end)[end]
            if (
                following is not None
                and following.pos in ("NOUN", "PROPN")
                and following.feats.get("Case") == "Gen"
            ):
                return False
        if not _adjacent(text, sentences, breaks, start - 1):
            return True
        previous = _window_analyses(text, sentences, start - 1)[start - 1]
        return previous is None or normalize_yo(previous.lemma) not in POSITION_VERBS
    return True


def _is_set_off(
    text: Sequence[str],
    start: int,
    end: int,
    sentences: Sequence[int] | None,
    breaks: Sequence[bool],
) -> bool:
    """Обособлено ли вхождение: начало предложения или знак из CONTEXT_BREAKS перед ним
    или после него внутри предложения"""
    return (
        not _same_sentence(text, sentences, start - 1, start)
        or breaks[start]
        or (_same_sentence(text, sentences, end - 1, end) and breaks[end])
    )


def _same_sentence(
    text: Sequence[str], sentences: Sequence[int] | None, first: int, second: int
) -> bool:
    """Есть ли оба слова и в одном ли они предложении"""
    if first < 0 or second >= len(text):
        return False
    return sentences is None or sentences[first] == sentences[second]


def _adjacent(
    text: Sequence[str],
    sentences: Sequence[int] | None,
    breaks: Sequence[bool] | None,
    first: int,
) -> bool:
    """Соседи ли слово и следующее: одно предложение без знака из CONTEXT_BREAKS между ними"""
    return _same_sentence(text, sentences, first, first + 1) and not (
        breaks is not None and breaks[first + 1]
    )


def _next_noun(
    analyses: Mapping[int, rumorph.Analysis | None],
    breaks: Sequence[bool] | None,
    position: int,
) -> rumorph.Analysis | None:
    """Существительное с этого слова через прилагательные, причастия, местоимения
    и числительные окна"""
    index = position
    while (analysis := analyses.get(index)) is not None:
        if analysis.pos in ("NOUN", "PROPN"):
            return analysis
        attribute = analysis.pos in ("ADJ", "DET", "NUM") or (
            analysis.pos == "VERB" and analysis.feats.get("VerbForm") == "Part"
        )
        if not attribute or (breaks is not None and index + 1 < len(breaks) and breaks[index + 1]):
            return None
        index += 1
    return None


def _window_analyses(
    text: Sequence[str], sentences: Sequence[int] | None, position: int
) -> dict[int, rumorph.Analysis | None]:
    """Разборы ruMorph слов окна вокруг слова в его предложении (_analyze_words) по номерам"""
    window = [
        index
        for index in range(
            max(position - CONTEXT_WINDOW, 0), min(position + CONTEXT_WINDOW + 1, len(text))
        )
        if _same_sentence(text, sentences, index, position)
    ]
    words: list[tuple[int, str]] = []
    offset = 0
    for index in window:
        words.append((offset, text[index]))
        offset += len(text[index]) + 1
    analyses = _analyze_words(words, " ".join(text[index] for index in window))
    return dict(zip(window, analyses, strict=True))


@_word_cache(maxsize=65536)
def is_stopword(word: str) -> bool:
    """
    Проверка, является ли слово стоп-словом по части речи

    Описание:
        Стоп-слова по разметке ruMorph: союзы, частицы, предлоги, местоимения,
        определительные местоимения (этот, весь), междометия, предикативы (нет, надо)
        и «бы» - глаголы без формы VerbForm, вводные слова (is_parenthetical: конечно,
        кстати), указательные, вопросительные и относительные наречия (там, где;
        is_pronominal)

    Аргументы:
        word (str): Слово

    Вывод:
        bool: Результат проверки
    """
    return _is_stopword_analysis(_parse_word(word))


@_word_cache(maxsize=65536)
def is_water_word(word: str) -> bool:
    """
    Проверка, является ли слово «водой» по части речи

    Описание:
        «Вода» по разметке ruMorph - союзы, частицы (и «бы»), местоимения-существительные
        (и притяжательные «его», «её», «их» с разбором личного местоимения), междометия
        и вводные слова (is_parenthetical: конечно, кстати); предлоги, определительные местоимения
        и предикативы водой не считаются

    Аргументы:
        word (str): Слово

    Вывод:
        bool: Результат проверки
    """
    return _is_water_analysis(_parse_word(word))


def _is_stopword_analysis(analysis: rumorph.Analysis) -> bool:
    """Стоп-слово по разбору (is_stopword)"""
    return (
        analysis.pos in STOPWORD_POS
        or is_predicative(analysis)
        or is_pronominal(analysis)
        or is_parenthetical_analysis(analysis)
    )


def _is_water_analysis(analysis: rumorph.Analysis) -> bool:
    """«Вода» по разбору (is_water_word)"""
    return (
        analysis.pos in WATER_POS
        or (analysis.pos == "AUX" and "VerbForm" not in analysis.feats)
        or is_parenthetical_analysis(analysis)
        or (
            analysis.feats.get("Poss") == "Yes"
            and any(other.pos == "PRON" for other in _parse_all(analysis.word))
        )
    )


def _doc_flags(document: Document) -> WordFlags:
    """Флаги слов документа по разборам ruMorph в контексте предложения"""
    return _analyses_flags(_document_analyses(document))


def _analyses_flags(analyses: Sequence[rumorph.Analysis]) -> WordFlags:
    """Флаги слов по их разборам ruMorph"""
    return WordFlags(
        stopword=tuple(map(_is_stopword_analysis, analyses)),
        water=tuple(map(_is_water_analysis, analyses)),
        parenthetical=tuple(map(is_parenthetical_analysis, analyses)),
    )


def is_parenthetical(word: str) -> bool:
    """
    Проверка, является ли слово вводным: помета Prnt ruMorph или лемма из PARENTHETICAL_WORDS

    Аргументы:
        word (str): Слово

    Вывод:
        bool: Результат проверки
    """
    return is_parenthetical_analysis(_parse_word(word))


def calc_academic_nausea(
    text: Sequence[str],
    *,
    top_n: int = NAUSEA_TOP_N,
    stopwords: Collection[str] | None = None,
) -> float:
    """
    Вычисление академической тошноты

    Описание:
        Суммарная частота top_n самых частых слов без стоп-слов (find_nausea_words),
        деленная на количество всех слов, в процентах (Advego); норма Advego - 5-15%,
        полосы - STYLE_NORMS

    Ссылки:
        https://advego.com/text/seo/

    Аргументы:
        text (list[str]): Список слов
        top_n (int): Количество самых частых слов
        stopwords (list[str]): Список стоп-слов; если не задан - is_stopword

    Вывод:
        float: Значение тошноты в процентах
    """
    return anyts.style_stats.calc_academic_nausea(
        text,
        top_n=top_n,
        stopwords=stopwords,
        is_stopword=is_stopword,
        normalize=normalize_yo,
        messages=CORE_MESSAGES,
    )


def find_nausea_words(
    text: Sequence[str],
    *,
    top_n: int = NAUSEA_TOP_N,
    stopwords: Collection[str] | None = None,
) -> dict[str, int]:
    """
    Поиск самых частых значимых слов академической тошноты

    Описание:
        top_n самых частых слов без стоп-слов (переданного списка без учета регистра
        и буквы ё или is_stopword) с количеством вхождений, по убыванию частоты

    Аргументы:
        text (list[str]): Список слов
        top_n (int): Количество самых частых слов
        stopwords (list[str]): Список стоп-слов; если не задан - is_stopword

    Вывод:
        dict[str, int]: Количество вхождений каждого слова

    Пример использования:
        >>> from ruts.style_stats import find_nausea_words
        >>> find_nausea_words(["кот", "и", "кот", "и", "пес"], top_n=1)
        {'кот': 2}
    """
    return anyts.style_stats.find_nausea_words(
        text,
        top_n=top_n,
        stopwords=stopwords,
        is_stopword=is_stopword,
        normalize=normalize_yo,
        messages=CORE_MESSAGES,
    )


def calc_water(text: Sequence[str], *, stopwords: Collection[str] | None = None) -> float:
    """
    Вычисление водности

    Описание:
        Доля «воды» в тексте в процентах (Text.ru): слов is_water_word или слов
        из переданного списка без учета регистра и буквы ё. Нормы Text.ru: до 15% -
        естественное содержание, 15-30% - избыточное, больше 30% - высокое;
        полосы - STYLE_NORMS

    Ссылки:
        https://text.ru/seo

    Аргументы:
        text (list[str]): Список слов
        stopwords (list[str]): Список слов «воды»; если не задан - is_water_word

    Вывод:
        float: Значение водности в процентах
    """
    return anyts.style_stats.calc_water(
        text,
        stopwords=stopwords,
        is_water_word=is_water_word,
        normalize=normalize_yo,
        messages=CORE_MESSAGES,
    )


def calc_zipf_naturalness(text: Sequence[str], *, top_n: int = NAUSEA_TOP_N) -> float:
    """
    Вычисление естественности текста по закону Ципфа

    Описание:
        100 · (1 - среднее относительное отклонение частот от идеальных f_r = f_1 / r)
        по рангам от 2 до min(top_n, V, f_1); отрицательные значения обрезаются до 0

    Ссылки:
        https://en.wikipedia.org/wiki/Zipf's_law

    Аргументы:
        text (list[str]): Список слов
        top_n (int): Количество самых частых слов

    Вывод:
        float: Значение естественности в процентах; nan, если рангов для сравнения нет
            (все слова - гапаксы, одна лексема или top_n меньше 2)
    """
    return anyts.style_stats.calc_zipf_naturalness(text, top_n=top_n, messages=CORE_MESSAGES)


def calc_keyword_density(text: Sequence[str], keywords: Collection[str]) -> dict[str, float]:
    """
    Вычисление плотности ключевых слов

    Описание:
        Частота каждого ключевого слова на 100 слов текста (Text.ru); ключевая фраза
        из нескольких слов через пробел ищется как последовательность слов, вхождения
        могут пересекаться; слова сравниваются в нижнем регистре без буквы ё

    Ссылки:
        https://text.ru/seo

    Аргументы:
        text (list[str]): Список слов
        keywords (list[str]): Ключевые слова или фразы

    Вывод:
        dict[str, float]: Плотность каждого ключевого слова в процентах
    """
    return anyts.style_stats.calc_keyword_density(
        text, keywords, normalize=normalize_yo, messages=CORE_MESSAGES
    )


def calc_verbal_nouns(nouns: Sequence[str]) -> float:
    """
    Вычисление доли отглагольных существительных

    Описание:
        Доля отглагольных существительных (is_verbal_noun) среди лемм существительных
        в процентах; nan без существительных. Передаются леммы слов с частью речи NOUN
        (noun_lemmas), а не слова: существительное и форма глагола пишутся одинаково
        (стали)

    Аргументы:
        nouns (list[str]): Леммы существительных

    Вывод:
        float: Доля в процентах

    Исключения:
        SourceTypeError: Если леммы - не список строк

    Пример использования:
        >>> from ruts.style_stats import calc_verbal_nouns
        >>> calc_verbal_nouns(["решение", "вопрос", "производство", "кот"])
        50.0
    """
    check_words(nouns, "nouns", message=CORE_MESSAGES["words_param"])
    verbal = sum(1 for lemma in nouns if is_verbal_noun(lemma))
    return safe_divide(verbal, len(nouns), default=nan) * 100


def noun_lemmas(doc: Document) -> list[str]:
    """
    Получение лемм существительных документа

    Аргументы:
        doc (Document): Документ

    Вывод:
        list[str]: Леммы слов с частью речи NOUN

    Исключения:
        SourceTypeError: Если источник не Document
        SourceError: Если в документе нет частей речи или лемм

    Пример использования:
        >>> from ruts.style_stats import noun_lemmas
        >>> from ruts.utils import parse_document
        >>> noun_lemmas(parse_document("Мост сделан из стали."))
        ['мост', 'сталь']
    """
    if not is_document(doc):
        raise SourceTypeError(CORE_MESSAGES["tree_document_type"].format(type=type(doc).__name__))
    words = [word for word in doc.words if not is_punctuation(word.form)]
    if not any(word.upos for word in words) and (words or not any(doc.column("upos"))):
        raise SourceError(CORE_MESSAGES["no_pos"])
    if not any(doc.column("lemma")):
        raise SourceError(CORE_MESSAGES["no_lemmas"])
    return [word.lemma or "" for word in words if word.upos == "NOUN"]


def find_verbal_nouns(text: Sequence[str]) -> list[tuple[int, int]]:
    """
    Поиск отглагольных существительных

    Описание:
        Существительные по первому разбору ruMorph с леммой is_verbal_noun

    Аргументы:
        text (list[str]): Список слов

    Вывод:
        list[tuple[int, int]]: Границы найденных слов как срезы text

    Пример использования:
        >>> from ruts.style_stats import find_verbal_nouns
        >>> find_verbal_nouns(["организация", "работы", "и", "решение", "вопросов"])
        [(0, 1), (3, 4)]
    """
    check_words(text, "text", message=CORE_MESSAGES["words_param"])
    return [
        (position, position + 1)
        for position, analysis in _iter_nouns(text)
        if is_verbal_noun(analysis.lemma)
    ]


def _iter_nouns(text: Sequence[str]) -> Iterator[tuple[int, rumorph.Analysis]]:
    """Позиции и первые разборы нарицательных существительных (NOUN)"""
    for position, analysis in enumerate(map(_parse_word, text)):
        if analysis.pos == "NOUN":
            yield position, analysis


def calc_phrase_density(text: Sequence[str], phrases: Collection[str]) -> float:
    """
    Вычисление плотности словосочетаний из списка

    Описание:
        Число вхождений словосочетаний (find_phrases) на 100 слов; словосочетание,
        начинающееся с инфинитива, находится в любой форме глагола (expand_phrases),
        штамп - в своем контексте (is_cliche_in_context), весь текст - одно предложение

    Аргументы:
        text (list[str]): Список слов
        phrases (list[str]): Словосочетания через пробел

    Вывод:
        float: Вхождений на 100 слов
    """
    return anyts.style_stats.calc_phrase_density(
        text,
        phrases,
        expand=expand_phrases,
        normalize=normalize_yo,
        is_match=is_cliche_in_context,
        messages=CORE_MESSAGES,
    )


def expand_phrases(text: Sequence[str], phrases: Collection[str]) -> dict[str, str]:
    """
    Дополнение словосочетаний формами их глаголов из текста

    Описание:
        Словосочетание с инфинитивом в начале (или после «не») дополняется
        вариантами с формами этого глагола из текста, включая причастия
        и деепричастия: довел до сведения, доведено до сведения

    Аргументы:
        text (list[str]): Список слов
        phrases (list[str]): Словосочетания через пробел

    Вывод:
        dict[str, str]: Словосочетания и их варианты со словосочетанием из списка

    Пример использования:
        >>> from ruts.style_stats import expand_phrases
        >>> expand_phrases(["он", "довел", "до", "сведения"], ["довести до сведения"])
        {'довести до сведения': 'довести до сведения', 'довел до сведения': 'довести до сведения'}
    """
    check_words(text, "text", message=CORE_MESSAGES["words_param"])
    check_words(phrases, "phrases", ordered=False, message=CORE_MESSAGES["words_param"])
    phrases = tuple(phrases)
    expanded = dict(zip(phrases, phrases, strict=True))
    if verbal := _verbal_phrases(phrases):
        words = set(map(normalize_yo, text))
        for phrase, parts, head, forms in verbal:
            for form in sorted(forms & words):
                expanded.setdefault(" ".join([*parts[:head], form, *parts[head + 1 :]]), phrase)
    return expanded


@lru_cache(maxsize=64)
def _verbal_phrases(
    phrases: tuple[str, ...],
) -> tuple[tuple[str, tuple[str, ...], int, frozenset[str]], ...]:
    """Словосочетания с глаголом в начале: их слова, место глагола и его формы (_verb_forms)"""
    verbal = []
    for phrase in phrases:
        parts = tuple(normalize_yo(phrase).split())
        head = 1 if len(parts) > 1 and parts[0] == "не" else 0
        if len(parts) > head and (forms := _verb_forms(parts[head])):
            verbal.append((phrase, parts, head, forms))
    return tuple(verbal)


@lru_cache(maxsize=4096)
def _verb_forms(word: str) -> frozenset[str]:
    """Формы глагола по всем лексемам ruMorph, где слово - инфинитив, иначе пустое множество"""
    return frozenset(
        normalize_yo(form.word)
        for analysis in _parse_all(word)
        if analysis.feats.get("VerbForm") == "Inf" and normalize_yo(analysis.lemma) == word
        for form in analysis.forms()
    )


def calc_parentheticals(text: Sequence[str]) -> float:
    """
    Вычисление плотности вводных слов

    Описание:
        Вводные словосочетания и слова find_parentheticals на 100 слов

    Аргументы:
        text (list[str]): Список слов

    Вывод:
        float: Вводных слов на 100 слов
    """
    return anyts.style_stats.calc_parentheticals(
        text,
        phrases=PARENTHETICALS,
        is_parenthetical=is_parenthetical,
        expand=expand_phrases,
        normalize=normalize_yo,
        messages=CORE_MESSAGES,
    )


def find_parentheticals(text: Sequence[str]) -> list[tuple[int, int]]:
    """
    Поиск вводных слов и словосочетаний

    Описание:
        Вводные словосочетания из PARENTHETICALS (как правило) в любой форме глагола
        (expand_phrases) и одиночные вводные слова is_parenthetical (конечно) вне
        найденных словосочетаний; слова сравниваются без буквы ё

    Аргументы:
        text (list[str]): Список слов

    Вывод:
        list[tuple[int, int]]: Границы найденных слов и словосочетаний как срезы text,
            по порядку

    Пример использования:
        >>> from ruts.style_stats import find_parentheticals
        >>> find_parentheticals(["таким", "образом", "мы", "конечно", "правы"])
        [(0, 2), (3, 4)]
    """
    return anyts.style_stats.find_parentheticals(
        text,
        phrases=PARENTHETICALS,
        is_parenthetical=is_parenthetical,
        expand=expand_phrases,
        normalize=normalize_yo,
        messages=CORE_MESSAGES,
    )
