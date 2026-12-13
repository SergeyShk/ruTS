from __future__ import annotations

import re
import string
from bisect import bisect_left
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from math import nan
from typing import TYPE_CHECKING

from anyts.stats import Stats
from anyts.utils import BLANK_LINE, is_document, safe_divide, source_type_error

from .constants import (
    CORE_MESSAGES,
    RHYME_WINDOW,
    VERSE_CLAUSULAS,
    VERSE_MAX_DEVIATIONS,
    VERSE_MAX_MOVED,
    VERSE_METERS,
    VERSE_MIN_MOVED,
    VERSE_MIN_STRESSES,
    VERSE_PROCLITICS,
    VERSE_STATS_DESC,
    VERSE_WEAK_WORDS,
)
from .datasets.stress_dict import StressDict
from .exceptions import SourceError
from .syllables import (
    VOWELS,
    _check_stress_dict,
    _count_vowels,
    _word_stress,
    word_stress as word_stress,
)
from .utils import MARKED, _check_text, _parse_word, get_document, take_marks

if TYPE_CHECKING:
    from anyseg import Document

ACUTE = "\u0301"
WORD_PATTERN = re.compile(r"[а-яё]+(?:-[а-яё]+)*", re.IGNORECASE)
# Фонетический ключ рифмы: ударные гласные и редукция безударных
STRESSED_VOWELS = {
    "а": "а", "я": "а", "о": "о", "ё": "о", "у": "у", "ю": "у", "э": "э", "е": "е", "и": "и", "ы": "и",
}  # fmt: skip
IOTATED = frozenset("еёюя")
DEVOICE = str.maketrans("бвгджз", "пфктшс")
CLUSTER_SIMPLIFICATIONS = (
    ("стн", "сн"),
    ("здн", "зн"),
    ("стл", "сл"),
    ("лнц", "нц"),
    ("рдц", "рц"),
    ("вств", "ств"),
    ("нтск", "нск"),
    ("тч", "ч"),
    ("дч", "ч"),
    ("тц", "ц"),
    ("дц", "ц"),
    ("тс", "ц"),
    ("дс", "ц"),
)
PATTERN_STRESSED = "C"
PATTERN_UNSTRESSED = "c"
SCHEME_LABELS = string.ascii_uppercase + string.ascii_lowercase
# Наречия на -ого с произносимым [г], в отличие от окончаний -ого/-его [ово]/[ево]
HARD_G_ENDINGS = ("много", "строго", "убого", "полого", "отлого", "дорого")


@dataclass(slots=True)
class _Word:
    """Слово стихотворной строки"""

    text: str
    start: int
    end: int
    n_syllables: int
    offset: int
    stress: int | None
    lemma_stress: int | None = None
    certain: bool = False
    marked: bool = False
    unstressed: bool = False
    fixed: bool = False
    result: int = -1
    candidates: list[int] = field(default_factory=list)

    @property
    def stressed_position(self) -> int:
        """Номер ударного слога в строке, -1 у безударного слова"""
        return self.offset + self.result if self.result >= 0 else -1


@dataclass(slots=True)
class _Line:
    """Стихотворная строка"""

    text: str
    words: list[_Word]
    n_syllables: int
    stanza: int
    key: tuple[str, str, int] | None = None


class VerseStats(Stats):
    """
    Класс для вычисления стиховедческих статистик текста

    Описание:
        Текст делится на строки и строфы (по пустым строкам), в словах расставляются
        ударения по словарю StressDict, затем по алгоритму Барахнина, Кожемякиной
        и Кузнецовой подбирается силлабо-тонический метр - тот из пяти, при котором
        меньше всего ударений многосложных слов попадает на слабые позиции. Оставшуюся
        неоднозначность ударений снимает метр, а у последнего слова строки - еще и рифма.
        Знак ударения в тексте важнее словаря, а сами знаки и мягкие переносы в строки
        не попадают
        Метр не определяется (None) при словарных ударениях многосложных слов меньше
        VERSE_MIN_STRESSES, при доле ударений на слабых позициях после подгонки больше
        VERSE_MAX_DEVIATIONS и при переносе на икт больше доли VERSE_MAX_MOVED
        словарных ударений (от VERSE_MIN_MOVED переносов) - так отсеиваются дольник,
        акцентный стих, силлабика, верлибр и проза. Текст с буквами, но без русских
        слов (латиница) дает пустые статистики: n_lines 0, метр None, доли nan
        Рифма, точная или приблизительная, ищется в окне RHYME_WINDOW строк внутри
        строфы по фонетическому ключу окончания. Схема рифмовки записывается
        буквами по порядку появления (прописные, затем строчные), нерифмованные
        строки - дефисом: ABAB, -A-A

    Ссылки:
        Барахнин В. Б., Кожемякина О. Ю., Кузнецова О. С. Определение стихотворного
        размера по расстановке ударений. CEUR Workshop Proceedings, 2019, т. 2523
        https://ceur-ws.org/Vol-2523/paper27.pdf
        https://github.com/Koziev/Rifma

    Пример использования:
        >>> from ruts import VerseStats
        >>> text = '''Мой дядя самых честных правил,
        ... Когда не в шутку занемог,
        ... Он уважать себя заставил
        ... И лучше выдумать не мог.'''
        >>> vs = VerseStats(text)
        >>> vs.meter, vs.n_feet, vs.p_deviations, vs.rhyme_schemes
        ('ямб', 4, 0.0, ('ABAB',))
        >>> vs.patterns[0], vs.c_clausulas
        ('cCcCcCcCc', {'мужская': 2, 'женская': 2})
        >>> print(vs.accentuate())
        Мой дя́дя са́мых че́стных пра́вил,
        Когда́ не в шу́тку занемо́г,
        Он уважа́ть себя́ заста́вил
        И лу́чше вы́думать не мо́г.

    Аргументы:
        source (str|Document): Источник данных (строка или Document)
        stress_dict (StressDict): Словарь ударений; если не задан, используется StressDict()

    Атрибуты:
        lines (tuple[str]): Строки с русскими словами
        stanzas (tuple[tuple[str, ...], ...]): Строки по строфам
        n_lines (int): Количество строк
        n_stanzas (int): Количество строф
        meter (str|None): Метр - ямб, хорей, дактиль, амфибрахий, анапест или None
        n_feet (int|None): Преобладающее число стоп в строке
        c_feet (dict[int, int]): Распределение строк по числу стоп
        p_deviations (float): Доля ударений многосложных слов на слабых позициях
            (отклонений от метра), nan без метра
        p_pyrrhics (float): Доля иктов без ударения (пиррихии в двусложных метрах)
        stress_profile (tuple[float, ...]): Доля ударных иктов по позициям в строке
        stresses (tuple[tuple[int, ...], ...]): Номера ударных слогов каждой строки
        patterns (tuple[str, ...]): Схемы строк из символов c (безударный слог) и C (ударный)
        rhyme_schemes (tuple[str, ...]): Схемы рифмовки строф
        p_rhymed (float): Доля рифмованных строк
        c_clausulas (dict[str, int]): Распределение окончаний строк по типам
        p_masculine (float): Доля мужских окончаний (ударение на последнем слоге)
        p_feminine (float): Доля женских окончаний (один заударный слог)
        p_dactylic (float): Доля дактилических окончаний (два заударных слога)
        c_stressed_vowels (dict[str, int]): Распределение ударных гласных
        mean_line_len (float): Средняя длина строки в слогах

    Методы:
        get_stats: Получение вычисленных статистик стиха
        to_dataframe: Получение статистик таблицей из одной строки
        by_parts: Получение статистик каждой строфы
        print_stats: Отображение вычисленных статистик стиха с описанием на экран
        describe: Прочтение статистики по шкале; у стиха шкал нет - None
        accentuate: Получение текста с расставленными ударениями

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document
            или словарь ударений не StressDict
        SourceError: Если в источнике данных отсутствуют слова
        DatasetNotFoundError: Если словарь ударений не загружен
    """

    stats_desc = VERSE_STATS_DESC
    stats_headers = ("Статистика", "Значение")
    messages = CORE_MESSAGES
    # Предложения и строки документа не совпадают со строками стиха, строфа - абзац
    part_kinds = ("paragraphs",)

    def __init__(self, source: str | Document, *, stress_dict: StressDict | None = None):
        if is_document(source):
            text = source.text
        elif isinstance(source, str):
            text = source
        else:
            raise source_type_error(source, messages=self.messages)
        _check_stress_dict(stress_dict)
        self.stress_dict = stress_dict if stress_dict is not None else StressDict()
        if not re.search(r"[^\W\d_]", text):
            raise SourceError(self.messages["no_words"])
        text, marked = _take_stress_marks(text)
        lines = _parse_lines(text, self.stress_dict, marked)
        self._lines = lines
        self.lines = tuple(line.text for line in lines)
        n_stanzas = lines[-1].stanza + 1 if lines else 0
        self.stanzas = tuple(
            tuple(line.text for line in lines if line.stanza == number)
            for number in range(n_stanzas)
        )
        self.n_lines = len(lines)
        self.n_stanzas = n_stanzas
        self.mean_line_len = safe_divide(
            sum(line.n_syllables for line in lines), len(lines), default=nan
        )

        meter = _fit_meter(lines)
        n_moved = sum(len(_movable(line, meter)) for line in lines)
        n_fixed = sum(1 for line in lines for word in line.words if word.fixed)
        _assign_stresses(lines, meter)
        p_deviations = _deviations(lines, meter)
        if meter is not None and (
            p_deviations > VERSE_MAX_DEVIATIONS
            or (n_moved >= VERSE_MIN_MOVED and n_moved > VERSE_MAX_MOVED * n_fixed)
        ):
            meter = None
            p_deviations = nan
            _assign_stresses(lines, meter)
        self.meter = meter
        self.p_deviations = p_deviations
        _resolve_by_rhyme(lines)
        self.stresses = tuple(
            tuple(word.stressed_position for word in line.words if word.result >= 0)
            for line in lines
        )
        self.patterns = tuple(
            "".join(
                PATTERN_STRESSED if position in stressed else PATTERN_UNSTRESSED
                for position in range(line.n_syllables)
            )
            for line, stressed in zip(lines, self.stresses, strict=True)
        )

        feet: Counter[int] = Counter()
        n_ictuses = 0
        n_pyrrhics = 0
        profile_hits: Counter[int] = Counter()
        profile_totals: Counter[int] = Counter()
        if meter is not None:
            foot_len, ictus = VERSE_METERS[meter]
            for line, stressed in zip(lines, self.stresses, strict=True):
                ictuses = range(ictus, line.n_syllables, foot_len)
                feet[len(ictuses)] += 1
                for number, position in enumerate(ictuses):
                    n_ictuses += 1
                    profile_totals[number] += 1
                    if position in stressed:
                        profile_hits[number] += 1
                    else:
                        n_pyrrhics += 1
        self.c_feet = dict(sorted(feet.items()))
        self.n_feet = feet.most_common(1)[0][0] if feet else None
        self.p_pyrrhics = safe_divide(n_pyrrhics, n_ictuses, default=nan)
        self.stress_profile = tuple(
            profile_hits[number] / profile_totals[number] for number in sorted(profile_totals)
        )

        clausulas: Counter[str] = Counter()
        for line, stressed in zip(lines, self.stresses, strict=True):
            # Строка без ударений и строка с неизвестным ударением последнего слова
            # не учитываются
            last = _last_word(line)
            if stressed and last is not None and (last.result >= 0 or last.stress is not None):
                tail = line.n_syllables - 1 - stressed[-1]
                clausulas[VERSE_CLAUSULAS[min(tail, len(VERSE_CLAUSULAS) - 1)]] += 1
        self.c_clausulas = {name: clausulas[name] for name in VERSE_CLAUSULAS if clausulas[name]}
        n_clausulas = sum(clausulas.values())
        self.p_masculine = safe_divide(clausulas[VERSE_CLAUSULAS[0]], n_clausulas, default=nan)
        self.p_feminine = safe_divide(clausulas[VERSE_CLAUSULAS[1]], n_clausulas, default=nan)
        self.p_dactylic = safe_divide(clausulas[VERSE_CLAUSULAS[2]], n_clausulas, default=nan)

        schemes = []
        n_rhymed = 0
        for number in range(n_stanzas):
            scheme = _rhyme_scheme([line.key for line in lines if line.stanza == number])
            schemes.append(scheme)
            n_rhymed += sum(letter != "-" for letter in scheme)
        self.rhyme_schemes = tuple(schemes)
        self.p_rhymed = safe_divide(n_rhymed, len(lines), default=nan)

        vowels: Counter[str] = Counter()
        for line in lines:
            for word in line.words:
                if word.result >= 0:
                    vowels[_vowel(word.text, word.result)] += 1
        self.c_stressed_vowels = dict(sorted(vowels.items(), key=lambda item: -item[1]))

    def parse(self, source: str | Document) -> Document:
        """Документ anySeg (ruts.utils.get_document)"""
        return get_document(source)

    def accentuate(self) -> str:
        """
        Получение текста с расставленными ударениями

        Описание:
            После ударной гласной каждого ударного слова ставится знак акута (U+0301);
            безударные слова (клитики, односложные вне икта) и слова без найденного
            ударения остаются без знака. Возвращаются только строки со словами
            (как в lines), строфы разделяются пустой строкой

        Вывод:
            str: Текст с ударениями
        """
        return "\n\n".join(
            "\n".join(_accentuate_line(line) for line in self._lines if line.stanza == number)
            for number in range(self.n_stanzas)
        )


def _vowel(word: str, stress: int) -> str:
    """Ударная гласная слова по номеру слога"""
    vowels = [letter for letter in word if letter in VOWELS]
    return vowels[stress]


def split_stanzas(text: str) -> list[list[str]]:
    """
    Деление текста на строфы и строки

    Описание:
        Строфы разделяются пустыми строками, строки без русских слов (номера,
        звездочки) пропускаются

    Аргументы:
        text (str): Текст стихотворения

    Вывод:
        list[list[str]]: Строки по строфам

    Исключения:
        SourceTypeError: Если текст не строка
    """
    _check_text(text)
    stanzas = []
    for block in BLANK_LINE.split(text.strip()):
        lines = [line.strip() for line in block.split("\n") if WORD_PATTERN.search(line)]
        if lines:
            stanzas.append(lines)
    return stanzas


def _take_stress_marks(text: str) -> tuple[str, list[int | None]]:
    """
    Текст без знаков ударения и мягких переносов и ударения слов по знакам

    Описание:
        Знаки и ударения по ним - как в take_marks; ударный слог каждого слова
        WORD_PATTERN в порядке текста, у слова без знака - None
    """
    if not MARKED.search(text):
        return text, []
    pieces = []
    stressed: set[int] = set()
    length = 0
    for line in text.splitlines(keepends=True):
        if MARKED.search(line):
            line, _, marks = take_marks(line, positions=False)
            stressed.update(length + position for position in marks)
        pieces.append(line)
        length += len(line)
    clean = "".join(pieces)
    positions = sorted(stressed)
    stresses: list[int | None] = []
    for match in WORD_PATTERN.finditer(clean):
        index = bisect_left(positions, match.start())
        if index == len(positions) or positions[index] >= match.end():
            stresses.append(None)
            continue
        vowels = [i for i in range(match.start(), match.end()) if clean[i].lower() in VOWELS]
        marked = [n for n, position in enumerate(vowels) if position in stressed]
        stresses.append(marked[0] if marked else None)
    return clean, stresses


def _parse_lines(
    text: str, stress_dict: StressDict, marked: Sequence[int | None] = ()
) -> list[_Line]:
    """Разбор текста на строки со словами и ударениями по знакам или словарю"""
    marks = iter(marked)
    lines = []
    for number, stanza in enumerate(split_stanzas(text)):
        for line_text in stanza:
            words = []
            offset = 0
            for match in WORD_PATTERN.finditer(line_text):
                word_text = match.group().lower()
                n_syllables = _count_vowels(word_text)
                mark = next(marks, None)
                stress = _word_stress(word_text, stress_dict) if mark is None else mark
                word = _Word(word_text, match.start(), match.end(), n_syllables, offset, stress)
                if stress is None and n_syllables > 1:
                    word.lemma_stress = _lemma_stress(word_text, n_syllables, stress_dict)
                word.marked = mark is not None
                word.certain = "ё" in word_text or word.marked
                word.fixed = (
                    n_syllables > 1
                    and stress is not None
                    and word_text not in VERSE_WEAK_WORDS
                    and word_text not in VERSE_PROCLITICS
                )
                words.append(word)
                offset += n_syllables
            # Ударная по знаку проклитика берет ударение слова за ней: на́ сердце, по́ саду
            for proclitic, host in pairwise(words):
                if (
                    proclitic.marked
                    and proclitic.text in VERSE_PROCLITICS
                    and not host.marked
                    and line_text[proclitic.end : host.start].isspace()
                ):
                    host.unstressed = True
                    host.stress = None
                    host.certain = host.fixed = False
            lines.append(_Line(line_text, words, offset, number))
    return lines


def _lemma_stress(word: str, n_syllables: int, stress_dict: StressDict) -> int | None:
    """Ударный слог слова вне словаря по ударению его многосложной леммы ruMorph: основа обычно
    ударна так же (тальяночке - тальяночка); None, если лемма та же или односложна (текут -
    течь), ее нет в словаре или ее ударение дальше конца слова"""
    lemma = _parse_word(word).lemma.lower()
    if lemma == word or _count_vowels(lemma) < 2:
        return None
    stress = _word_stress(lemma, stress_dict)
    return stress if stress is not None and stress < n_syllables else None


def _fit_meter(lines: Sequence[_Line]) -> str | None:
    """
    Подбор метра по словарным ударениям многосложных слов

    Описание:
        Для каждого метра считаются ударения многосложных слов на слабых позициях
        (нарушения) и на иктах; выбирается метр с наименьшим числом нарушений,
        при равенстве - с наибольшим числом ударных иктов, затем первый по порядку
        VERSE_METERS. Ударение в анакрузе - на слогах до первого икта строки -
        нарушением не считается. Если словарных ударений многосложных слов меньше
        VERSE_MIN_STRESSES, метр не определен
    """
    n_fixed = sum(1 for line in lines for word in line.words if word.fixed)
    if n_fixed < VERSE_MIN_STRESSES:
        return None
    best: tuple[tuple[int, int], str] | None = None
    for name, (foot_len, ictus) in VERSE_METERS.items():
        violations = 0
        hits = 0
        for line in lines:
            for word in line.words:
                if not word.fixed or word.stress is None:
                    continue
                position = word.offset + word.stress
                if position % foot_len == ictus:
                    hits += 1
                elif position >= ictus:
                    violations += 1
        score = (violations, -hits)
        if best is None or score < best[0]:
            best = (score, name)
    return best[1] if best is not None else None


def _conflicts(line: _Line, meter: str) -> list[_Word]:
    """
    Многосложные слова строки со словарным ударением на слабой позиции

    Описание:
        Ударение в анакрузе нарушением не считается, как в _fit_meter и _deviations
    """
    foot_len, ictus = VERSE_METERS[meter]
    return [
        word
        for word in line.words
        if word.fixed
        and word.stress is not None
        and word.offset + word.stress >= ictus
        and (word.offset + word.stress) % foot_len != ictus
    ]


def _deviations(lines: Sequence[_Line], meter: str | None) -> float:
    """
    Доля ударений многосложных слов на слабых позициях после подгонки под метр

    Описание:
        Ударения в анакрузе не считаются; без метра - nan
    """
    if meter is None:
        return nan
    foot_len, ictus = VERSE_METERS[meter]
    total = 0
    deviations = 0
    for line in lines:
        for word in line.words:
            if word.n_syllables > 1 and word.result >= 0:
                total += 1
                position = word.stressed_position
                deviations += position >= ictus and position % foot_len != ictus
    return safe_divide(deviations, total, default=nan)


def _assign_stresses(lines: Sequence[_Line], meter: str | None) -> None:
    """
    Расстановка ударений в словах по метру

    Описание:
        Ударение по знаку ставится как есть, слово через пробел после ударной по знаку
        проклитики и клитики безударны, односложные слова ударны на икте, служебные -
        если словарное ударение попадает на икт; у остальных слов словарное ударение
        сохраняется или переносится на икт (_movable). Слово без словарного ударения
        получает икт, при нескольких иктах - ударение своей леммы, если оно на икте,
        иначе последний. Кандидаты-икты слова без словарного ударения и слова со
        словарным ударением на слабой позиции запоминаются для снятия по рифме. Без
        метра ставится словарное ударение или ударение леммы, служебные слова безударны,
        кроме последнего слова строки
    """
    for line in lines:
        movable = _movable(line, meter)
        last = _last_word(line) if meter is None else None
        for word in line.words:
            candidates = _ictuses(word, meter)
            weak = word.text in VERSE_WEAK_WORDS and word is not last
            if word.unstressed or not word.n_syllables:
                word.result = -1
            elif word.marked:
                word.result = word.stress if word.stress is not None else -1
            elif word.text in VERSE_PROCLITICS:
                word.result = -1
            elif word.n_syllables == 1:
                word.result = 0 if candidates or (meter is None and not weak) else -1
            elif weak and word.stress is not None:
                word.result = word.stress if word.stress in candidates else -1
            elif word.stress is not None:
                word.result = candidates[0] if word in movable else word.stress
            elif len(candidates) == 1:
                word.result = candidates[0]
            elif candidates:
                word.result = (
                    word.lemma_stress if word.lemma_stress in candidates else candidates[-1]
                )
            else:
                word.result = -1 if word.lemma_stress is None else word.lemma_stress
            uncertain = word.stress is None or (word.stress not in candidates and not word.certain)
            word.candidates = (
                candidates if uncertain and not word.unstressed and len(candidates) > 1 else []
            )
        _set_ending(line)


def _movable(line: _Line, meter: str | None) -> list[_Word]:
    """
    Слова строки, чье словарное ударение переносится на икт

    Описание:
        Переносятся ударения слов на слабой позиции с единственным иктом в слове,
        если такое слово в строке одно или все они двусложные (формы с подвижным
        ударением: воды́ - во́ды), и только когда после переноса в строке
        не остается нарушений. Ударение по букве ё или знаку ударения и ударение
        в анакрузе не переносятся
    """
    if meter is None:
        return []
    conflicts = _conflicts(line, meter)
    movable = [
        word
        for word in conflicts
        if not word.certain
        and len(_ictuses(word, meter)) == 1
        and (len(conflicts) == 1 or word.n_syllables == 2)
    ]
    return movable if len(movable) == len(conflicts) else []


def _ictuses(word: _Word, meter: str | None) -> list[int]:
    """Номера слогов слова, попадающих на икты метра"""
    if meter is None:
        return []
    foot_len, ictus = VERSE_METERS[meter]
    return [
        syllable
        for syllable in range(word.n_syllables)
        if (word.offset + syllable) % foot_len == ictus
    ]


def _set_ending(line: _Line) -> None:
    """Фонетический ключ окончания строки от последнего ударного слова"""
    tail: list[str] = []
    stress = None
    for word in reversed(line.words):
        if not word.n_syllables:
            continue
        tail.insert(0, word.text.replace("-", ""))
        if word.result >= 0:
            stress = word.result
            break
    line.key = _ending_key("".join(tail), stress) if stress is not None else None


def _resolve_by_rhyme(lines: Sequence[_Line]) -> None:
    """
    Снятие неоднозначности ударения последнего слова строки по рифме

    Описание:
        Если у последнего слова строки несколько кандидатов (икты в слове без
        словарного ударения или со словарным ударением на слабой позиции),
        выбирается тот, при котором строка рифмуется с соседней в окне RHYME_WINDOW
        той же строфы
    """
    for number, line in enumerate(lines):
        last = _last_word(line)
        if last is None or not last.candidates:
            continue
        neighbours = [
            other.key
            for other in lines[max(0, number - RHYME_WINDOW) : number + RHYME_WINDOW + 1]
            if other is not line and other.stanza == line.stanza and not _ambiguous(other)
        ]
        for candidate in last.candidates:
            key = _ending_key(last.text.replace("-", ""), candidate)
            if any(_rhymes(key, other) for other in neighbours):
                last.result = candidate
                line.key = key
                break
        last.candidates = []


def _last_word(line: _Line) -> _Word | None:
    """Последнее слово строки со слогами"""
    return next((word for word in reversed(line.words) if word.n_syllables), None)


def _ambiguous(line: _Line) -> bool:
    """Проверка, что ударение последнего слова строки еще не снято"""
    last = _last_word(line)
    return last is not None and bool(last.candidates)


def _ending_key(tail: str, stress: int) -> tuple[str, str, int] | None:
    """
    Фонетический ключ окончания

    Описание:
        Ключ - ударная гласная (я/а, ё/о, ю/у, ы/и сведены, е сохраняется), группа
        согласных после нее без ь и ъ, с оглушением, упрощением непроизносимых
        сочетаний (стн - сн, тс - ц), стяжением двойных и заменой -ого/-его на -ово/-ево
        (кроме наречий HARD_G_ENDINGS: мно́го), и число заударных слогов; йотированная
        гласная сразу после ударной дает согласный й

    Аргументы:
        tail (str): Хвост строки от последнего ударного слова без дефисов
        stress (int): Номер ударного слога в хвосте

    Вывод:
        tuple[str, str, int]|None: Ключ окончания, None если слог вне хвоста
    """
    positions = [i for i, letter in enumerate(tail) if letter in VOWELS]
    if stress < 0 or stress >= len(positions):
        return None
    position = positions[stress]
    vowel = STRESSED_VOWELS[tail[position]]
    rest = tail[position + 1 :]
    if not tail.endswith(HARD_G_ENDINGS):
        if tail[position] in "ое" and rest == "го":
            rest = "во"
        elif rest.endswith(("ого", "его")):
            rest = rest[:-2] + "во"
    rest = re.sub(r"ть?ся$", "ца", rest)
    n_after = _count_vowels(rest)
    match = re.match(r"[^аеёиоуыэюя]*", rest)
    cluster = match.group().replace("ь", "").replace("ъ", "") if match else ""
    if not cluster and rest and rest[0] in IOTATED:
        cluster = "й"
    cluster = cluster.translate(DEVOICE)
    for sequence, simplified in CLUSTER_SIMPLIFICATIONS:
        cluster = cluster.replace(sequence.translate(DEVOICE), simplified.translate(DEVOICE))
    cluster = re.sub(r"(.)\1", r"\1", cluster)
    return vowel, cluster, n_after


def _rhymes(first: tuple[str, str, int] | None, second: tuple[str, str, int] | None) -> bool:
    """Проверка рифмы двух окончаний по ключам"""
    if first is None or second is None:
        return False
    vowel_1, cluster_1, n_after_1 = first
    vowel_2, cluster_2, n_after_2 = second
    if n_after_1 != n_after_2 or cluster_1 != cluster_2:
        return False
    return vowel_1 == vowel_2 or (
        "е" in (vowel_1, vowel_2) and {vowel_1, vowel_2} <= {"е", "о", "э"}
    )


def _rhyme_scheme(keys: Sequence[tuple[str, str, int] | None]) -> str:
    """
    Схема рифмовки строфы по ключам окончаний

    Описание:
        Каждая строка сравнивается с предыдущими в окне RHYME_WINDOW; рифмующиеся
        строки получают одну букву по порядку появления, нерифмованные - дефис
    """
    groups: list[int | None] = [None] * len(keys)
    n_groups = 0
    for number, key in enumerate(keys):
        for previous in range(number - 1, max(-1, number - 1 - RHYME_WINDOW), -1):
            if _rhymes(key, keys[previous]):
                if groups[previous] is None:
                    groups[previous] = n_groups
                    n_groups += 1
                groups[number] = groups[previous]
                break
    return "".join(_group_labels(groups))


def _group_labels(groups: Sequence[int | None]) -> list[str]:
    """
    Буквы групп рифм по порядку появления, дефис у нерифмованных строк

    Описание:
        Буквы берутся из SCHEME_LABELS (прописные, затем строчные); когда они
        кончаются, повторно используется буква закрытой группы - той, к которой
        в окне RHYME_WINDOW уже не может присоединиться ни одна строка
    """
    last_lines = {group: number for number, group in enumerate(groups) if group is not None}
    labels: dict[int, str] = {}
    used: dict[str, int] = {}
    scheme = []
    for number, group in enumerate(groups):
        if group is None:
            scheme.append("-")
            continue
        if group not in labels:
            free = [label for label in SCHEME_LABELS if label not in used]
            closed = [
                label for label, other in used.items() if last_lines[other] < number - RHYME_WINDOW
            ]
            label = (
                free[0]
                if free
                else min(closed, default=SCHEME_LABELS[len(labels) % len(SCHEME_LABELS)])
            )
            labels[group] = label
            used[label] = group
        scheme.append(labels[group])
    return scheme


def _accentuate_line(line: _Line) -> str:
    """Строка с акутами после ударных гласных"""
    text = line.text
    pieces = []
    position = 0
    for word in line.words:
        if word.result < 0:
            continue
        vowel = [i for i, letter in enumerate(word.text) if letter in VOWELS][word.result]
        cut = word.start + vowel + 1
        pieces.append(text[position:cut] + ACUTE)
        position = cut
    pieces.append(text[position:])
    return "".join(pieces)


def accentuate(text: str, *, stress_dict: StressDict | None = None) -> str:
    """
    Расстановка ударений в тексте по словарю

    Описание:
        После ударной гласной каждого слова ставится знак акута (U+0301) по word_stress,
        мягкие переносы снимаются. Односложные предлоги, союзы и частицы
        (VERSE_PROCLITICS) и слова без найденного ударения остаются без знака. Метр
        не учитывается, ударения по метру ставит VerseStats.accentuate

    Аргументы:
        text (str): Текст
        stress_dict (StressDict): Словарь ударений; если не задан, используется StressDict()

    Вывод:
        str: Текст с ударениями

    Исключения:
        SourceTypeError: Если текст не строка или словарь ударений не StressDict
        DatasetNotFoundError: Если словарь ударений не загружен
    """
    _check_text(text)
    _check_stress_dict(stress_dict)
    if stress_dict is None:
        stress_dict = StressDict()
    text, marked = _take_stress_marks(text)
    marks = iter(marked)
    proclitic_end = -1

    def mark(match: re.Match[str]) -> str:
        nonlocal proclitic_end
        word = match.group()
        stress = next(marks, None)
        gap = text[proclitic_end : match.start()]
        unstressed = stress is None and proclitic_end >= 0 and gap.isspace() and "\n" not in gap
        proclitic_end = (
            match.end() if stress is not None and word.lower() in VERSE_PROCLITICS else -1
        )
        if stress is None and not unstressed and word.lower() not in VERSE_PROCLITICS:
            stress = _word_stress(word.lower(), stress_dict)
        if stress is None:
            return word
        vowel = [i for i, letter in enumerate(word.lower()) if letter in VOWELS][stress]
        return word[: vowel + 1] + ACUTE + word[vowel + 1 :]

    return WORD_PATTERN.sub(mark, text)


def detect_meter(text: str, *, stress_dict: StressDict | None = None) -> str | None:
    """
    Определение метра стихотворения

    Аргументы:
        text (str): Текст стихотворения
        stress_dict (StressDict): Словарь ударений; если не задан, используется StressDict()

    Вывод:
        str|None: Метр - ямб, хорей, дактиль, амфибрахий, анапест; None, если
            силлабо-тонический метр не подобран
    """
    return VerseStats(text, stress_dict=stress_dict).meter


def rhyme_scheme(text: str, *, stress_dict: StressDict | None = None) -> str:
    """
    Определение схемы рифмовки стихотворения

    Аргументы:
        text (str): Текст стихотворения
        stress_dict (StressDict): Словарь ударений; если не задан, используется StressDict()

    Вывод:
        str: Схемы строф через пробел, нерифмованные строки обозначены дефисом:
            ABAB, -A-A, AABB CC
    """
    return " ".join(VerseStats(text, stress_dict=stress_dict).rhyme_schemes)
