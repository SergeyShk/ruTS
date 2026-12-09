from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from math import nan
from statistics import fmean
from typing import TYPE_CHECKING, Any, TypeVar

import anyts.syntax_stats
import anyts.utils
from anyts.constants import SUBJECT_DEPS
from anyts.syntax_stats import get_subtree
from anyts.utils import check_tree_word, fold_form, is_punctuation, unchecked

from .constants import (
    COMPOUND_AS_PREV_WORDS,
    CORE_MESSAGES,
    CORRELATIVE_WORDS,
    HORTATIVE_WORDS,
    INFINITIVE_PERIPHRASES,
    LIGHT_VERBS,
    MODAL_SHORT_ADJECTIVES,
    NEGATION_PARTICLES,
    NON_SUBORDINATING_PREV_PHRASES,
    PRONOUN_MARK_NEXT_WORDS,
    PRONOUN_MARKS,
    REPLICA_BOUNDARIES,
    REPLICA_OPENING_WORDS,
    SPLIT_PREDICATE_NOUNS,
    SUBORDINATING_MARKS,
    SYNTAX_STATS_DESC,
)
from .utils import (
    TREE_WORD_MESSAGE,
    _takes_word,
    _takes_words,
    is_verbal_noun,
    lemmatize,
    normalize_yo,
    parse_all,
    parse_document,
    strip_marks,
    with_core_messages,
)

if TYPE_CHECKING:
    from anyseg import Document
    from anyts.document import TreeWord

calc_edit_distance = with_core_messages(anyts.syntax_stats.calc_edit_distance)
calc_multiset_similarity = with_core_messages(anyts.syntax_stats.calc_multiset_similarity)


def _is_word(word: TreeWord) -> bool:
    """Слово, а не знак препинания"""
    return not is_punctuation(word.form)


def _folded(word: TreeWord) -> str:
    """Форма слова для сравнения со списками: без знаков ударения (strip_marks), fold_form"""
    return fold_form(strip_marks(word.form))


# Функции ядра без проверки слова - для слов, которые класс берет из своего дерева
F = TypeVar("F", bound=Callable[..., Any])


def _checked(function: F) -> F:
    """Функция ядра с русскими сообщениями (with_core_messages) в этом модуле"""
    wrapper = with_core_messages(function)
    wrapper.__module__ = __name__
    return wrapper


base_dep = _checked(anyts.syntax_stats.base_dep)
calc_valency = _checked(anyts.syntax_stats.calc_valency)
count_children = _checked(anyts.syntax_stats.count_children)
count_noun_modifiers = _checked(anyts.syntax_stats.count_noun_modifiers)
get_children = _checked(anyts.syntax_stats.get_children)
has_agent = _checked(anyts.syntax_stats.has_agent)
is_agentless = _checked(anyts.syntax_stats.is_agentless)
is_parenthetical_parataxis = _checked(anyts.syntax_stats.is_parenthetical_parataxis)
is_passive = _checked(anyts.syntax_stats.is_passive)
is_prep_complement = _checked(anyts.syntax_stats.is_prep_complement)
is_root = _checked(anyts.syntax_stats.is_root)
get_phrase = _checked(anyts.syntax_stats.get_phrase)
phrase_len = _checked(anyts.syntax_stats.phrase_len)
subtree_len = _checked(anyts.syntax_stats.subtree_len)
has_feature = _checked(anyts.utils.has_feature)
is_finite_verb = _checked(anyts.utils.is_finite_verb)
is_infinitive = _checked(anyts.utils.is_infinitive)
calc_coordination_chains = _checked(anyts.syntax_stats.calc_coordination_chains)
calc_dependency_distances = _checked(anyts.syntax_stats.calc_dependency_distances)
calc_modifier_chains = _checked(anyts.syntax_stats.calc_modifier_chains)
calc_tree_depth = _checked(anyts.syntax_stats.calc_tree_depth)
dependency_triples = _checked(anyts.syntax_stats.dependency_triples)
get_words = _checked(anyts.syntax_stats.get_words)

_base_dep = unchecked(base_dep)
_get_children = unchecked(get_children)
_get_words = unchecked(get_words)
_has_feature = unchecked(has_feature)
_is_infinitive = unchecked(is_infinitive)
_is_root = unchecked(is_root)
_is_prep_complement = unchecked(is_prep_complement)
_phrase_len = unchecked(phrase_len)
_calc_valency = unchecked(calc_valency)
_calc_modifier_chains = unchecked(calc_modifier_chains)
_get_subtree = unchecked(get_subtree)

SPLIT_PREDICATE_DEPS = ("obj", "nsubj:pass", "nsubj", "iobj", "nmod", "obl")


class SyntaxStats(anyts.syntax_stats.SyntaxStats):
    """
    Класс для вычисления синтаксических статистик текста

    Описание:
        Расширяет SyntaxStats ядра anyTS правилами русского языка для клауз, причастных
        оборотов, отрицаний и расщепленных сказуемых и своими статистиками: цепочками
        родительных падежей, именными цепочками и деепричастными оборотами. Строку и
        Document без разбора зависимостей разбирают ruMorph и ruSyntax (parse_document),
        Document с разбором читается как есть. Определения признаков следуют работе
        Иванова, Солнышкиной и Соловьёва (2018)

    Ссылки:
        https://universaldependencies.org/u/dep/
        https://dialogue-conf.org/media/4302/ivanovvv.pdf

    Пример использования:
        >>> from ruts import SyntaxStats
        >>> text = "Дом, построенный рабочими в прошлом году, был продан. Хлопнув дверью, он ушел и сказал, что не придет."
        >>> ss = SyntaxStats(text)
        >>> ss.get_stats()
        {'mean_dependency_distance': 2.066666666666667,
        'std_dependency_distance': 1.6110727964792764,
        'max_dependency_distance': 5.0,
        'p_adjacent_dependencies': 0.5333333333333333,
        'tree_depth': 3.5,
        'leaves_per_sent': 4.5,
        'subtrees_per_sent': 4.0,
        'nodes_per_leaf': 1.9,
        'words_before_root': 5.0,
        'verb_valency': 1.6666666666666667,
        'coordination_chains_per_sent': 0.5,
        'mean_coordination_chain_len': 2.0,
        'clauses_per_sent': 2.0,
        'mean_clause_len': 4.25,
        'subordinate_clauses_per_sent': 0.5,
        'p_complex_sents': 0.5,
        'infinitive_clauses_per_sent': 0.0,
        't_units_per_sent': 1.0,
        'mean_t_unit_len': 8.5,
        'clauses_per_t_unit': 1.5,
        'p_complex_t_units': 0.5,
        'verb_phrases_per_t_unit': 2.5,
        'coordinate_phrases_per_clause': 0.3333333333333333,
        'complex_nominals_per_clause': 1.0,
        'modifiers_per_noun': 0.5,
        'prep_chains_per_sent': 0.0,
        'max_prep_chain_len': 0,
        'genitive_chains_per_sent': 0.0,
        'max_genitive_chain_len': 0,
        'nominal_chains_per_sent': 0.0,
        'max_nominal_chain_len': 0,
        'participle_clauses_per_sent': 0.5,
        'mean_participle_clause_len': 5.0,
        'converb_clauses_per_sent': 0.5,
        'mean_converb_clause_len': 2.0,
        'p_passive': 0.3333333333333333,
        'p_agentless_passive': 0.5,
        'infinitives_per_sent': 0.0,
        'negations_per_sent': 0.5,
        'split_predicates_per_sent': 0.0,
        'p_preverbal_subjects': 1.0,
        'p_preverbal_objects': nan,
        'pos_edit_distance': 0.7777777777777778,
        'syntax_similarity': 0.0625,
        'noun_verb_ratio': 0.6666666666666666}
        >>> ss.c_children
        {0: 9, 1: 2, 2: 5, 3: 1}

    Аргументы:
        source (str|Document): Источник данных (строка или Document)

    Атрибуты:
        sents (tuple[tuple[TreeWord, ...], ...]): Слова предложений
        n_sents (int): Количество предложений, содержащих слова
        n_words (int): Количество слов
        n_leaves (int): Количество листьев - слов без зависимых слов
        n_subtrees (int): Количество поддеревьев - слов с зависимыми словами
        n_coordination_chains (int): Количество сочинительных цепочек
        n_clauses (int): Количество клауз
        n_subordinate_clauses (int): Количество придаточных клауз
        n_complex_sents (int): Количество предложений с придаточными
        n_infinitive_clauses (int): Количество инфинитивных клауз
        n_t_units (int): Количество T-единиц
        n_complex_t_units (int): Количество T-единиц с придаточными
        n_l2sca_clauses (int): Количество клауз L2SCA - без однородных сказуемых с общим
            подлежащим и инфинитивных клауз
        n_verb_phrases (int): Количество глагольных групп
        n_coordinate_phrases (int): Количество сочиненных групп
        n_complex_nominals (int): Количество сложных именных групп
        n_nouns (int): Количество существительных
        n_prep_chains (int): Количество предложных цепочек
        n_genitive_chains (int): Количество цепочек родительных падежей
        n_nominal_chains (int): Количество именных цепочек
        n_participle_clauses (int): Количество причастных оборотов
        n_converb_clauses (int): Количество деепричастных оборотов
        n_verbs (int): Количество глагольных форм
        n_passive (int): Количество пассивных глагольных форм
        n_agentless_passive (int): Количество пассивных форм без агенса
        n_infinitives (int): Количество инфинитивов
        n_negations (int): Количество отрицательных частиц
        n_split_predicates (int): Количество расщепленных сказуемых
        n_nominal_subjects (int): Количество именных подлежащих
        n_preverbal_subjects (int): Количество именных подлежащих перед вершиной
        n_nominal_objects (int): Количество именных прямых дополнений
        n_preverbal_objects (int): Количество именных прямых дополнений перед вершиной
        split_predicates (tuple[str]): Кортеж расщепленных сказуемых (глагол и существительное)
        c_children (dict[int, int]): Распределение слов по числу зависимых слов
        c_deps (dict[str, int]): Распределение слов по синтаксическим отношениям
        mean_dependency_distance (float): Средняя длина зависимости
        std_dependency_distance (float): Стандартное отклонение длины зависимости
        max_dependency_distance (float): Среднее по предложениям с зависимостями
            наибольших длин зависимости
        p_adjacent_dependencies (float): Доля смежных связей - зависимостей длины 1
        tree_depth (float): Средняя по предложениям глубина дерева зависимостей
        leaves_per_sent (float): Листьев на предложение
        subtrees_per_sent (float): Поддеревьев на предложение
        nodes_per_leaf (float): Среднее по предложениям отношение числа слов к числу листьев
        words_before_root (float): Среднее число слов до вершины предложения
        verb_valency (float): Среднее число зависимых у финитного глагола
        coordination_chains_per_sent (float): Сочинительных цепочек на предложение
        mean_coordination_chain_len (float): Средняя длина сочинительной цепочки
        clauses_per_sent (float): Клауз на предложение
        mean_clause_len (float): Средняя длина клаузы в словах
        subordinate_clauses_per_sent (float): Придаточных клауз на предложение
        p_complex_sents (float): Доля предложений хотя бы с одной придаточной клаузой
        infinitive_clauses_per_sent (float): Инфинитивных клауз на предложение
        t_units_per_sent (float): T-единиц на предложение
        mean_t_unit_len (float): Средняя длина T-единицы в словах
        clauses_per_t_unit (float): Клауз на T-единицу
        p_complex_t_units (float): Доля T-единиц с придаточными
        verb_phrases_per_t_unit (float): Глагольных групп на T-единицу
        coordinate_phrases_per_clause (float): Сочиненных групп на клаузу
        complex_nominals_per_clause (float): Сложных именных групп на клаузу
        modifiers_per_noun (float): Среднее число модификаторов у существительного
        prep_chains_per_sent (float): Предложных цепочек на предложение
        max_prep_chain_len (int): Длина самой длинной предложной цепочки, 0 без цепочек
        genitive_chains_per_sent (float): Цепочек родительных падежей на предложение
        max_genitive_chain_len (int): Максимальная длина цепочки родительных падежей
        nominal_chains_per_sent (float): Именных цепочек (родительные и предложные звенья)
            на предложение
        max_nominal_chain_len (int): Максимальная длина именной цепочки
        participle_clauses_per_sent (float): Причастных оборотов на предложение
        mean_participle_clause_len (float): Средняя длина причастного оборота в словах
        converb_clauses_per_sent (float): Деепричастных оборотов на предложение
        mean_converb_clause_len (float): Средняя длина деепричастного оборота в словах
        p_passive (float): Доля пассивных форм среди глагольных форм
        p_agentless_passive (float): Доля форм без агенса среди пассивных
        infinitives_per_sent (float): Инфинитивов на предложение
        negations_per_sent (float): Отрицательных частиц на предложение
        split_predicates_per_sent (float): Расщепленных сказуемых на предложение
        p_preverbal_subjects (float): Доля именных подлежащих перед вершиной
        p_preverbal_objects (float): Доля именных прямых дополнений перед вершиной
        pos_edit_distance (float): Среднее редакционное расстояние частей речи соседних
            предложений, деленное на длину большего
        syntax_similarity (float): Средняя схожесть троек зависимостей соседних предложений
        noun_verb_ratio (float): Отношение числа существительных к числу глагольных форм

    Методы:
        get_stats: Получение вычисленных синтаксических статистик текста
        to_dataframe: Получение статистик таблицей из одной строки
        by_parts: Получение статистик каждого предложения, строки или абзаца
        describe: Прочтение статистики по шкале; шкал нет - None
        print_stats: Отображение вычисленных синтаксических статистик текста с описанием на экран

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document
        SourceError: Если в источнике данных нет слов, а в Document с разбором
            зависимостей - частей речи
    """

    subordinating_marks = SUBORDINATING_MARKS
    stats_desc = SYNTAX_STATS_DESC
    stats_headers = ("Статистика", "Значение")
    messages = CORE_MESSAGES

    def __init__(self, source: str | Document):
        super().__init__(source)
        words = [word for sent in self.sents for word in sent]
        genitive_chains = [length for sent in self.sents for length in _calc_genitive_chains(sent)]
        self.n_genitive_chains = len(genitive_chains)
        nominal_chains = [length for sent in self.sents for length in _calc_nominal_chains(sent)]
        self.n_nominal_chains = len(nominal_chains)
        converb_clauses = [_phrase_len(word) for word in words if _is_converb_clause(word)]
        self.n_converb_clauses = len(converb_clauses)
        self.genitive_chains_per_sent = self.n_genitive_chains / self.n_sents
        self.max_genitive_chain_len = max(genitive_chains, default=0)
        self.nominal_chains_per_sent = self.n_nominal_chains / self.n_sents
        self.max_nominal_chain_len = max(nominal_chains, default=0)
        self.converb_clauses_per_sent = self.n_converb_clauses / self.n_sents
        self.mean_converb_clause_len = fmean(converb_clauses) if converb_clauses else nan

    def parse(self, source: str | Document) -> Document:
        """Документ anySeg с разбором ruMorph и ruSyntax (ruts.utils.parse_document)"""
        return parse_document(source)

    def verb_form(self, word: TreeWord) -> str:
        """Форма глагола слова, краткая форма - личная (verb_form)"""
        return _verb_form(word)

    def is_infinitive_periphrasis(self, word: TreeWord) -> bool:
        """Инфинитив или личная форма одной предикации со своим глаголом (is_infinitive_periphrasis)"""
        return _is_infinitive_periphrasis(word)

    def is_subordinating_mark(self, word: TreeWord) -> bool:
        """Подчинительный союз при однородном члене или вставной конструкции (is_subordinating_mark)"""
        return _is_subordinating_mark(word)

    def is_negation(self, word: TreeWord) -> bool:
        """Отрицательная частица (is_negation)"""
        return _is_negation(word)

    def find_split_predicates(self, words: Sequence[TreeWord]) -> list[tuple[TreeWord, TreeWord]]:
        """Расщепленные сказуемые (find_split_predicates)"""
        return _find_split_predicates(words)


@_takes_word
def is_participle(word: TreeWord) -> bool:
    """
    Проверка, является ли слово полной формой причастия

    Описание:
        Краткие причастия (дом построен) полными не считаются

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    if not _has_feature(word, "VerbForm", "Part"):
        return False
    return not _has_feature(word, "Variant", "Short")


_is_participle = unchecked(is_participle)


@_takes_word
def is_converb(word: TreeWord) -> bool:
    """
    Проверка, является ли слово деепричастием

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _has_feature(word, "VerbForm", "Conv")


_is_converb = unchecked(is_converb)


@_takes_word
def is_negation(word: TreeWord) -> bool:
    """
    Проверка, является ли слово отрицательной частицей

    Описание:
        Частица с признаком Polarity=Neg или частицы не и ни;
        союз ни в конструкции ни... ни отрицанием не считается

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    if word.upos != "PART":
        return False
    return _has_feature(word, "Polarity", "Neg") or _folded(word) in NEGATION_PARTICLES


_is_negation = unchecked(is_negation)


@_takes_word
def is_clause_head(word: TreeWord) -> bool:
    """
    Проверка, является ли слово вершиной клаузы

    Описание:
        Клаузу возглавляет вершина предложения или слово со связью ccomp, advcl, acl,
        csubj и их подтипами, кроме полных причастий, деепричастий, инфинитивов
        при существительном без относительного слова (желание уйти), инфинитива-подлежащего
        при модальном слове одной предикации (нужно уйти), обособленного определения и
        сравнения без своих подлежащего и связки (событий, достойных революции; рассыпались,
        как горох); со связью xcomp - личная форма, кроме перифразы (is_infinitive_periphrasis:
        давай пойдём, пойду посмотрю), или инфинитив своей клаузы
        (is_infinitive_clause: хочет уйти, но не может уйти). Вставная конструкция (parataxis)
        и однородное сказуемое (conj от вершины клаузы) образуют свою клаузу, только если это
        сказуемое (is_predicate; краткая форма - сказуемое по verb_form), поэтому вводное
        наречие (конечно) клаузы не образует, как и вводный глагол без своего союза и
        подлежащего (is_parenthetical_parataxis: кажется); вводное предложение (как сказал министр) -
        клауза. Правило - is_clause_head ядра anyTS с крючками is_infinitive_periphrasis и
        verb_form

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _core_is_clause_head(
        word, is_infinitive_periphrasis=_is_infinitive_periphrasis, verb_form=_verb_form
    )


_core_is_clause_head = unchecked(anyts.syntax_stats.is_clause_head)


@_takes_word
def verb_form(word: TreeWord) -> str:
    """
    Получение формы глагола слова

    Описание:
        Признак VerbForm, а у краткой формы причастия и прилагательного (организован,
        упитаны) - Fin: краткая форма - сказуемое своей клаузы, кроме связи xcomp, где она -
        часть сказуемого вершины без своей формы (оказался прав). По этой форме ядро anyTS судит о
        сказуемых, клаузах и причастных оборотах (predicate_form, is_predicate,
        is_clause_head, is_participle_clause)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        str: Значение VerbForm, пустая строка - у слова нет формы глагола
    """
    if _has_feature(word, "Variant", "Short"):
        return "" if _base_dep(word) == "xcomp" else "Fin"
    return word.feats.get("VerbForm", "").split(",")[0]


_verb_form = unchecked(verb_form)


@_takes_word
def is_predicate(word: TreeWord) -> bool:
    """
    Проверка, может ли слово быть сказуемым своей клаузы

    Описание:
        Глагол, служебный глагол с формой глагола (частица «бы» - нет), краткая форма
        (организован, упитаны; verb_form), слово со своим подлежащим или со связкой:
        is_predicate ядра anyTS с крючком verb_form

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _core_is_predicate(word, verb_form=_verb_form)


_core_is_predicate = unchecked(anyts.syntax_stats.is_predicate)
_predicate_form = unchecked(anyts.syntax_stats.predicate_form)


@_takes_word
def is_infinitive_clause(word: TreeWord) -> bool:
    """
    Проверка, возглавляет ли инфинитив при глаголе свою клаузу

    Описание:
        Инфинитив со связью xcomp (хочет уйти, попросил его уйти), кроме сочетаний
        одной предикации (может уйти; is_infinitive_periphrasis) и инфинитива в обороте
        (решивший уйти, желая уйти; is_clause_head)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _is_infinitive_clause(word, is_infinitive_periphrasis)


def _is_infinitive_clause(
    word: TreeWord, is_infinitive_periphrasis: Callable[[TreeWord], bool]
) -> bool:
    """is_infinitive_clause с проверкой сочетания одной предикации"""
    return anyts.syntax_stats.is_infinitive_clause(
        word, is_infinitive_periphrasis=is_infinitive_periphrasis, verb_form=_verb_form
    )


@_takes_word
def is_infinitive_periphrasis(word: TreeWord) -> bool:
    """
    Проверка, образует ли инфинитив или личная форма со связью xcomp одну предикацию со
    своим глаголом

    Описание:
        Личная форма без своего подлежащего - всегда (пойду посмотрю, сидит завтракает).
        Иначе вершина - модальное или фазовое слово из INFINITIVE_PERIPHRASES (может уйти,
        начал читать, нужно уйти), краткая форма прилагательного из MODAL_SHORT_ADJECTIVES
        (готов уйти) или побудительная форма из HORTATIVE_WORDS без отрицания (давайте
        играть, давай пойдём, но не давайте детям играть). Однородный инфинитив (conj от
        инфинитива) не судится по первому однородному (хотел бросить все и бежать)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    head = word.head or word
    if _base_dep(word) == "conj" and _is_infinitive(head):
        return False
    if (
        _base_dep(word) == "xcomp"
        and _predicate_form(word, verb_form=_verb_form) == "Fin"
        and not any(_base_dep(child) in SUBJECT_DEPS for child in word.children)
    ):
        return True
    lemmas = _pos_lemmas(head)
    if not lemmas.isdisjoint(INFINITIVE_PERIPHRASES):
        return True
    if not lemmas.isdisjoint(MODAL_SHORT_ADJECTIVES) and _has_feature(head, "Variant", "Short"):
        return True
    return _folded(head) in HORTATIVE_WORDS and not any(
        _is_negation(child) for child in head.children
    )


_is_infinitive_periphrasis = unchecked(is_infinitive_periphrasis)


@_takes_word
def is_subordinate_clause_head(word: TreeWord) -> bool:
    """
    Проверка, является ли слово вершиной придаточной клаузы

    Описание:
        Вершина клаузы (is_clause_head), сказуемое которой не инфинитив, со связью
        ccomp, advcl, acl, csubj и их подтипами, а также однородное сказуемое придаточной
        клаузы и клауза conj или parataxis с подчинительным союзом (ушел, ибо устал;
        is_subordinating_mark) с однородными ей со своим подлежащим, но не с общим.
        Инфинитивные клаузы (хочет уйти, пришел, чтобы помочь) - не придаточные
        (is_infinitive_clause_head)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return anyts.syntax_stats.is_subordinate_clause_head(
        word,
        is_clause_head=is_clause_head,
        verb_form=_verb_form,
        is_subordinating_mark=is_subordinating_mark,
    )


_is_subordinate_clause_head = unchecked(is_subordinate_clause_head)


@_takes_word
def is_subordinating_mark(word: TreeWord) -> bool:
    """
    Проверка, является ли союз (связь mark) подчинительным

    Описание:
        Союз из SUBORDINATING_MARKS со словами своего составного союза (потому что)
        или «как» после COMPOUND_AS_PREV_WORDS (после того как); не союз после
        NON_SUBORDINATING_PREV_PHRASES (не то что), не союз главной клаузы, у сказуемого
        которой после него есть соотносительное слово из CORRELATIVE_WORDS (когда
        пришел, то...), если между ними нет своего придаточного с союзом, и не
        местоимение или частица из PRONOUN_MARKS: перед PRONOUN_MARK_NEXT_WORDS (что ж)
        и в начале реплики, которая кончается вопросом или восклицанием («А что вы
        сделаете?»)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    words = word.tree.words
    before = [
        _folded(other) for other in words[max(word.index - 2, 0) : word.index] if _is_word(other)
    ]
    if anyts.syntax_stats.is_subordinating_mark(word, subordinating_marks={"как"}):
        return bool(before) and before[-1] in COMPOUND_AS_PREV_WORDS
    if not anyts.syntax_stats.is_subordinating_mark(word, subordinating_marks=SUBORDINATING_MARKS):
        return False
    if " ".join(before) in NON_SUBORDINATING_PREV_PHRASES:
        return False
    head = word.head or word
    if any(_is_correlative(child, word) for child in head.children):
        return False
    if _folded(word) not in PRONOUN_MARKS:
        return True
    following = words[word.index + 1] if word.index + 1 < len(words) else None
    if following is not None and _folded(following) in PRONOUN_MARK_NEXT_WORDS:
        return False
    return not (_opens_replica(word) and _ends_with_question(head))


_is_subordinating_mark = unchecked(is_subordinating_mark)


def _is_correlative(word: TreeWord, mark: TreeWord) -> bool:
    """Соотносительное слово сказуемого после союза, не принадлежащее придаточному между ними
    со своим союзом (что если б..., то было бы)"""
    if word.index < mark.index or _folded(word) not in CORRELATIVE_WORDS:
        return False
    if _base_dep(word) not in ("mark", "advmod"):
        return False
    return not any(
        _base_dep(other) == "advcl"
        and mark.index < other.index < word.index
        and any(_base_dep(child) == "mark" for child in other.children)
        for other in (mark.head or mark).children
    )


def _opens_replica(word: TreeWord) -> bool:
    """Открывает ли слово реплику: перед ним после начала предложения, тире, двоеточия
    или перевода строки - только знаки и начинающие реплику слова (а, и, ну)"""
    tree = word.tree
    before = [other for other in tree.sentences[word.sentence] if other.index < word.index]
    start = 0
    for i, other in enumerate(before):
        if other.form in REPLICA_BOUNDARIES:
            start = i + 1
        elif i and "\n" in tree.text[before[i - 1].end : other.start]:
            start = i
    if before and "\n" in tree.text[before[-1].end : word.start]:
        start = len(before)
    return all(
        not _is_word(other) or _folded(other) in REPLICA_OPENING_WORDS for other in before[start:]
    )


def _ends_with_question(head: TreeWord) -> bool:
    """Кончается ли клауза вопросительным или восклицательным знаком"""
    words = head.tree.words
    end = _get_subtree(head)[-1].index
    marks = [words[end]]
    for word in words[end + 1 :]:
        if _is_word(word):
            break
        marks.append(word)
    return any(char in "?!" for word in marks for char in word.form)


@_takes_word
def is_infinitive_clause_head(word: TreeWord) -> bool:
    """
    Проверка, является ли слово вершиной инфинитивной клаузы при глаголе

    Описание:
        Инфинитив со связью xcomp, ccomp, advcl, acl или csubj, который образует свою
        клаузу (is_clause_head: хочет уйти, пришел, чтобы помочь, трудно сказать),
        а также однородный ему инфинитив

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return anyts.syntax_stats.is_infinitive_clause_head(
        word,
        is_clause_head=is_clause_head,
        verb_form=_verb_form,
        is_subordinating_mark=is_subordinating_mark,
    )


_is_infinitive_clause_head = unchecked(is_infinitive_clause_head)


@_takes_word
def is_genitive_modifier(word: TreeWord) -> bool:
    """
    Проверка, является ли слово беспредложным определением в родительном падеже

    Описание:
        Слово со связью nmod в родительном падеже без предлога (зависимого case):
        дом отца, но не дом у дороги

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    if _base_dep(word) != "nmod" or not _has_feature(word, "Case", "Gen"):
        return False
    return not any(child.deprel == "case" for child in _get_children(word))


_is_genitive_modifier = unchecked(is_genitive_modifier)


@_takes_words
def calc_genitive_chains(words: Iterable[TreeWord]) -> list[int]:
    """
    Вычисление длин цепочек родительных падежей

    Описание:
        Цепочка - два и более вложенных беспредложных определения в родительном
        падеже: повышение эффективности использования ресурсов (длина 3)
        Цепочка начинается с определения, вершина которого сама не является
        таким определением, длина - число слов в самой длинной ветви

    Аргументы:
        words (list[TreeWord]): Слова дерева документа

    Вывод:
        list[int]: Длины цепочек в порядке слов
    """
    return _calc_modifier_chains(words, _is_genitive_modifier)


_calc_genitive_chains = unchecked(calc_genitive_chains)


@_takes_word
def is_nominal_chain_link(word: TreeWord) -> bool:
    """
    Проверка, является ли слово звеном именной цепочки

    Описание:
        Беспредложное определение в родительном падеже (is_genitive_modifier)
        или дополнение с предлогом (is_prep_complement): ввоз и товаров в «запрет
        на ввоз товаров»

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _is_genitive_modifier(word) or _is_prep_complement(word)


_is_nominal_chain_link = unchecked(is_nominal_chain_link)


@_takes_words
def calc_nominal_chains(words: Iterable[TreeWord]) -> list[int]:
    """
    Вычисление длин именных цепочек

    Описание:
        Цепочка calc_modifier_chains, звенья которой - определения в родительном
        падеже и дополнения с предлогом в любом порядке (is_nominal_chain_link):
        «запрет на ввоз товаров» - длина 2. Предложная группа - сама звено, и при глаголе
        тоже: «сидел во втором ряду кресел» - длина 2, а «второй ряд кресел» - не цепочка

    Аргументы:
        words (list[TreeWord]): Слова дерева документа

    Вывод:
        list[int]: Длины цепочек в порядке слов
    """
    return _calc_modifier_chains(words, _is_nominal_chain_link)


_calc_nominal_chains = unchecked(calc_nominal_chains)


@_takes_word
def is_participle_clause(word: TreeWord) -> bool:
    """
    Проверка, является ли слово вершиной причастного оборота

    Описание:
        Полное причастие (краткое - сказуемое: verb_form) не в вершине предложения и без
        связки, хотя бы с одним зависимым словом, не считая сочинительных и вставных связей
        (Иванов, Солнышкина, Соловьёв 2018), а также предлога и определителя причастия в роли
        существительного (между отмирающим): is_participle_clause ядра anyTS с крючком
        verb_form

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _core_is_participle_clause(word, verb_form=_verb_form)


_core_is_participle_clause = unchecked(anyts.syntax_stats.is_participle_clause)
_is_participle_clause = unchecked(is_participle_clause)


@_takes_word
def is_converb_clause(word: TreeWord) -> bool:
    """
    Проверка, является ли слово вершиной деепричастного оборота

    Описание:
        Деепричастие хотя бы с одним зависимым словом, не считая
        сочинительных и вставных связей

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return _is_converb(word) and _calc_valency(word) > 0


_is_converb_clause = unchecked(is_converb_clause)


@_takes_word
def get_lemma(word: TreeWord) -> str:
    """
    Получение леммы слова в нижнем регистре

    Описание:
        Лемма разбора ruMorph с частью речи слова (lemmatize), а не лемма разметки

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        str: Лемма
    """
    return lemmatize(word.form, pos=word.upos or "")


_get_lemma = unchecked(get_lemma)


def _pos_lemmas(word: TreeWord) -> set[str]:
    """Леммы разборов ruMorph с частью речи слова: у омонимов (стоит - стоять, стоить) - все"""
    lemmas = {analysis.lemma for analysis in parse_all(word.form) if analysis.pos == word.upos}
    return lemmas or {_get_lemma(word)}


@_takes_word
def is_light_verb(word: TreeWord) -> bool:
    """
    Проверка, является ли слово легким глаголом

    Описание:
        Глагол с леммой из LIGHT_VERBS (осуществлять, оказывать, принимать), который
        в расщепленном сказуемом несет только грамматическое значение; возвратный пассив
        (проводиться) входит в список отдельными леммами. Лемма берется из разбора
        ruMorph с частью речи слова (get_lemma) и как глагола (lemmatize)

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    return word.upos == "VERB" and not _verb_lemmas(word).isdisjoint(LIGHT_VERBS)


_is_light_verb = unchecked(is_light_verb)


def _verb_lemmas(word: TreeWord) -> set[str]:
    """Леммы глагола по ruMorph: с частью речи слова и как глагола"""
    return {normalize_yo(_get_lemma(word)), normalize_yo(lemmatize(word.form, pos="VERB"))}


@_takes_word
def is_reflexive(word: TreeWord) -> bool:
    """
    Проверка, является ли слово возвратным или пассивным глаголом

    Описание:
        Глагол с леммой на -ся или -сь либо с залогом Voice=Mid или Voice=Pass

    Аргументы:
        word (TreeWord): Слово дерева документа

    Вывод:
        bool: Результат проверки
    """
    if word.upos != "VERB":
        return False
    return (
        _get_lemma(word).endswith(("ся", "сь"))
        or _has_feature(word, "Voice", "Mid")
        or _has_feature(word, "Voice", "Pass")
    )


_is_reflexive = unchecked(is_reflexive)


@_takes_word
def is_split_predicate_noun(word: TreeWord, *, verb: TreeWord | None = None) -> bool:
    """
    Проверка, может ли слово быть именной частью расщепленного сказуемого

    Описание:
        Существительное с отглагольной леммой (is_verbal_noun: проверка) - при любом
        легком глаголе - или с леммой из SPLIT_PREDICATE_NOUNS (помощь, работа) - только
        при глаголе своего оборота: оказать помощь, но не получить работу

    Аргументы:
        word (TreeWord): Слово дерева документа
        verb (TreeWord): Легкий глагол; если не задан, оборот не проверяется

    Вывод:
        bool: Результат проверки
    """
    if verb is not None:
        check_tree_word(verb, message=TREE_WORD_MESSAGE)
    if word.upos != "NOUN":
        return False
    lemma = normalize_yo(_get_lemma(word))
    if is_verbal_noun(lemma):
        return True
    if lemma not in SPLIT_PREDICATE_NOUNS:
        return False
    if verb is None:
        return True
    verb_lemmas = _verb_lemmas(verb)
    verb_lemmas |= {verb_lemma.removesuffix("ся").removesuffix("сь") for verb_lemma in verb_lemmas}
    return not verb_lemmas.isdisjoint(SPLIT_PREDICATE_NOUNS[lemma])


_is_split_predicate_noun = unchecked(is_split_predicate_noun)


@_takes_words
def find_split_predicates(words: Iterable[TreeWord]) -> list[tuple[TreeWord, TreeWord]]:
    """
    Поиск расщепленных сказуемых

    Описание:
        Легкий глагол (is_light_verb) с зависимой именной частью (is_split_predicate_noun):
        осуществлять проверку, принято решение. У глагола берется не больше одной
        именной части, в порядке предпочтения obj, nsubj:pass, nsubj (только
        у возвратного или пассивного глагола: проверка проводится), iobj, nmod, obl;
        предложные обстоятельства (obl с зависимым case) и агенс пассива (obl:agent,
        творительный obl при пассивном или возвратном глаголе) не учитываются

    Аргументы:
        words (list[TreeWord]): Слова дерева документа

    Вывод:
        list[tuple[TreeWord, TreeWord]]: Пары глагол - существительное в порядке слов
    """
    pairs = []
    for verb in _get_words(words):
        if not _is_light_verb(verb):
            continue
        candidates = [
            child
            for child in _get_children(verb)
            if _is_split_predicate_noun(child, verb=verb) and _is_nominal_part(child, verb)
        ]
        if candidates:
            pairs.append((verb, min(candidates, key=_nominal_part_rank)))
    return pairs


_find_split_predicates = unchecked(find_split_predicates)


def _nominal_part_dep(child: TreeWord) -> str:
    return child.deprel if child.deprel == "nsubj:pass" else _base_dep(child)


def _is_nominal_part(child: TreeWord, verb: TreeWord) -> bool:
    dep = _nominal_part_dep(child)
    if dep not in SPLIT_PREDICATE_DEPS:
        return False
    if dep == "nsubj":
        return _is_reflexive(verb)
    if dep != "obl":
        return True
    if child.deprel == "obl:agent" or any(
        grandchild.deprel == "case" for grandchild in _get_children(child)
    ):
        return False
    return not (_is_reflexive(verb) and _has_feature(child, "Case", "Ins"))


def _nominal_part_rank(child: TreeWord) -> int:
    return SPLIT_PREDICATE_DEPS.index(_nominal_part_dep(child))
