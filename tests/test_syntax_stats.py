import re
import unicodedata
from math import isnan
from statistics import pstdev

import pytest
from anyseg import Document
from anyts.document import get_tree

from ruts import SyntaxStats
from ruts.constants import SYNTAX_STATS_DESC
from ruts.exceptions import SourceError, SourceTypeError
from ruts.syntax_stats import (
    calc_genitive_chains,
    calc_nominal_chains,
    calc_valency,
    count_noun_modifiers,
    find_split_predicates,
    get_lemma,
    is_agentless,
    is_clause_head,
    is_converb,
    is_converb_clause,
    is_finite_verb,
    is_genitive_modifier,
    is_infinitive_clause,
    is_infinitive_clause_head,
    is_infinitive_periphrasis,
    is_light_verb,
    is_negation,
    is_nominal_chain_link,
    is_parenthetical_parataxis,
    is_participle,
    is_participle_clause,
    is_passive,
    is_predicate,
    is_reflexive,
    is_split_predicate_noun,
    is_subordinate_clause_head,
    is_subordinating_mark,
    subtree_len,
    verb_form,
)
from ruts.utils import document_words, get_document, parse_document
from ruts.visualizers import highlight


def tree_words(source):
    """Слова дерева документа или разбора строки"""
    return get_tree(parse_document(source)).words


def tree_sents(source):
    """Слова предложений дерева документа или разбора строки"""
    return get_tree(parse_document(source)).sentences


text = (
    "Тезаурусы - особый класс лексикографических ресурсов, для которых характерны следующие черты: полнота значений\
    словарного состава языка или какого-либо его сегмента; тематический, или идеографический способ упорядочения\
    значений слов. Отличительной особенностью тезаурусов по сравнению с формальными онтологиями является выход в сферу\
    лексических значений, установление связей не только между значениями и выражающими их словами, а также между самими\
    значениями (регистрация различных семантических отношений внутри словаря)."
)

SENTENCES = [
    (
        "Дом , построенный рабочими , был продан .",
        [7, 3, 1, 3, 3, 7, 0, 7],
        ["nsubj:pass", "punct", "acl", "obl:agent", "punct", "aux:pass", "root", "punct"],
        ["NOUN", "PUNCT", "VERB", "NOUN", "PUNCT", "AUX", "VERB", "PUNCT"],
        [
            "Case=Nom",
            "",
            "VerbForm=Part|Voice=Pass",
            "Case=Ins",
            "",
            "VerbForm=Fin",
            "Variant=Short|VerbForm=Part|Voice=Pass",
            "",
        ],
    ),
    (
        "Он сказал , что не придёт , и ушёл .",
        [2, 0, 6, 6, 6, 2, 9, 9, 2, 2],
        ["nsubj", "root", "punct", "mark", "advmod", "ccomp", "punct", "cc", "conj", "punct"],
        ["PRON", "VERB", "PUNCT", "SCONJ", "PART", "VERB", "PUNCT", "CCONJ", "VERB", "PUNCT"],
        [
            "Case=Nom",
            "VerbForm=Fin",
            "",
            "",
            "Polarity=Neg",
            "VerbForm=Fin",
            "",
            "",
            "VerbForm=Fin",
            "",
        ],
    ),
    (
        "Повышение эффективности использования ресурсов обсуждалось .",
        [5, 1, 2, 3, 0, 5],
        ["nsubj:pass", "nmod", "nmod", "nmod", "root", "punct"],
        ["NOUN", "NOUN", "NOUN", "NOUN", "VERB", "PUNCT"],
        ["Case=Nom", "Case=Gen", "Case=Gen", "Case=Gen", "VerbForm=Fin|Voice=Pass", ""],
    ),
    (
        "Ночь .",
        [0, 1],
        ["root", "punct"],
        ["NOUN", "PUNCT"],
        ["Case=Nom", ""],
    ),
    (
        "Ни один из них не хотел уйти , хлопнув дверью .",
        [2, 6, 4, 2, 6, 0, 6, 9, 6, 9, 6],
        [
            "advmod",
            "nsubj",
            "case",
            "nmod",
            "advmod",
            "root",
            "xcomp",
            "punct",
            "advcl",
            "obj",
            "punct",
        ],
        ["PART", "NUM", "ADP", "PRON", "PART", "VERB", "VERB", "PUNCT", "VERB", "NOUN", "PUNCT"],
        [
            "Polarity=Neg",
            "Case=Nom",
            "",
            "Case=Gen",
            "Polarity=Neg",
            "VerbForm=Fin",
            "VerbForm=Inf",
            "",
            "VerbForm=Conv",
            "Case=Ins",
            "",
        ],
    ),
]
DISTANCES = [[4, 1, 1, 1], [1, 2, 1, 3, 1, 5], [4, 1, 1, 1], [], [1, 4, 1, 2, 1, 1, 2, 1]]


def build_document(sentences):
    """Документ из предложений с разметкой: вершина - номер слова в предложении с 1, у корня 0"""
    text = " ".join(sentence[0] for sentence in sentences)
    spans = [match.span() for match in re.finditer(r"\S+", text)]
    sentence_starts, heads, deps, pos, feats = [], [], [], [], []
    for _, sent_heads, sent_deps, sent_pos, sent_feats in sentences:
        sentence_starts.append(len(heads))
        heads.extend(sent_heads)
        deps.extend(sent_deps)
        pos.extend(sent_pos)
        feats.extend(value or None for value in sent_feats)
    document = Document.from_tokens(
        text,
        [start for start, _ in spans],
        [end for _, end in spans],
        sentence_starts=sentence_starts,
    )
    document.set_columns(upos=pos, feats=feats, head=heads, deprel=deps)
    return document


@pytest.fixture(scope="module")
def document():
    return build_document(SENTENCES)


@pytest.fixture(scope="module")
def sents(document):
    return list(tree_sents(document))


@pytest.fixture(scope="module")
def ss(document):
    return SyntaxStats(document)


def test_init_value_error():
    with pytest.raises(SourceError, match="отсутствуют слова"):
        SyntaxStats("... !!! ...")
    with pytest.raises(SourceError, match="отсутствуют слова"):
        SyntaxStats(
            build_document(
                [(". . .", [0, 1, 1], ["root", "punct", "punct"], ["PUNCT"] * 3, [""] * 3)]
            )
        )
    unknown_pos = Document.from_tokens("Кот спит", [0, 4], [3, 8])
    unknown_pos.set_columns(head=[2, 0], deprel=["nsubj", "root"])
    with pytest.raises(SourceError, match="отсутствуют части речи"):
        SyntaxStats(unknown_pos)


@pytest.mark.parametrize("source", [666, ["a", "b"], {"a": "b"}])
def test_init_type_error(source):
    with pytest.raises(TypeError):
        SyntaxStats(source)


def test_init_string():
    """Строку и документ без разбора разбирают ruMorph и ruSyntax, как parse_document"""
    stats = repr(SyntaxStats(text).get_stats())
    assert repr(SyntaxStats(get_document(text)).get_stats()) == stats
    assert repr(SyntaxStats(parse_document(text)).get_stats()) == stats


def test_counts(ss):
    assert ss.n_sents == 5
    assert ss.n_words == 27
    assert ss.n_leaves == 13
    assert ss.n_subtrees == 14
    assert ss.n_coordination_chains == 1
    assert ss.n_clauses == 8
    assert ss.n_subordinate_clauses == 1
    assert ss.n_complex_sents == 1
    assert ss.n_infinitive_clauses == 1
    assert ss.n_nouns == 8
    assert ss.n_genitive_chains == 1
    assert ss.n_participle_clauses == 1
    assert ss.n_converb_clauses == 1
    assert ss.n_verbs == 9
    assert ss.n_passive == 3
    assert ss.n_agentless_passive == 2
    assert ss.n_infinitives == 1
    assert ss.n_negations == 3


def test_distributions(ss):
    assert ss.c_children == {0: 13, 1: 9, 2: 3, 3: 1, 4: 1}
    assert sum(ss.c_deps.values()) == 27
    assert ss.c_deps["root"] == 5
    assert ss.c_deps["nmod"] == 4
    assert "punct" not in ss.c_deps


def test_dependency_distances(ss):
    all_distances = [distance for sent in DISTANCES for distance in sent]
    assert ss.mean_dependency_distance == pytest.approx(40 / 22)
    assert ss.std_dependency_distance == pytest.approx(pstdev(all_distances))
    assert ss.max_dependency_distance == pytest.approx(17 / 4)
    assert ss.p_adjacent_dependencies == pytest.approx(14 / 22)


def test_tree_shape(ss):
    assert ss.tree_depth == pytest.approx(12 / 5)
    assert ss.leaves_per_sent == pytest.approx(13 / 5)
    assert ss.subtrees_per_sent == pytest.approx(14 / 5)
    assert ss.nodes_per_leaf == pytest.approx((2.5 + 1.75 + 5 + 1 + 1.8) / 5)
    assert ss.verb_valency == pytest.approx(9 / 5)


def test_clauses(ss):
    assert ss.coordination_chains_per_sent == pytest.approx(1 / 5)
    assert ss.mean_coordination_chain_len == 2
    assert ss.clauses_per_sent == pytest.approx(8 / 5)
    assert ss.mean_clause_len == pytest.approx(27 / 8)
    assert ss.subordinate_clauses_per_sent == pytest.approx(1 / 5)
    assert ss.p_complex_sents == pytest.approx(1 / 5)
    assert ss.infinitive_clauses_per_sent == pytest.approx(1 / 5)


def test_constructions(ss):
    assert ss.modifiers_per_noun == pytest.approx(4 / 8)
    assert ss.genitive_chains_per_sent == pytest.approx(1 / 5)
    assert ss.max_genitive_chain_len == 3
    assert ss.participle_clauses_per_sent == pytest.approx(1 / 5)
    assert ss.mean_participle_clause_len == 2
    assert ss.converb_clauses_per_sent == pytest.approx(1 / 5)
    assert ss.mean_converb_clause_len == 2
    assert ss.p_passive == pytest.approx(3 / 9)
    assert ss.p_agentless_passive == pytest.approx(2 / 3)
    assert ss.infinitives_per_sent == pytest.approx(1 / 5)
    assert ss.negations_per_sent == pytest.approx(3 / 5)
    assert ss.split_predicates_per_sent == 0
    assert ss.split_predicates == ()
    assert ss.noun_verb_ratio == pytest.approx(8 / 9)


def test_split_predicates():
    document = build_document(
        [
            (
                "Комиссия осуществляет проверку документов и оказывает помощь .",
                [2, 0, 2, 3, 6, 2, 6, 2],
                ["nsubj", "root", "obj", "nmod", "cc", "conj", "obj", "punct"],
                ["NOUN", "VERB", "NOUN", "NOUN", "CCONJ", "VERB", "NOUN", "PUNCT"],
                [
                    "Case=Nom",
                    "VerbForm=Fin",
                    "Case=Acc",
                    "Case=Gen",
                    "",
                    "VerbForm=Fin",
                    "Case=Acc",
                    "",
                ],
            ),
            (
                "Было принято решение уехать .",
                [2, 0, 2, 2, 2],
                ["aux:pass", "root", "nsubj:pass", "xcomp", "punct"],
                ["AUX", "VERB", "NOUN", "VERB", "PUNCT"],
                [
                    "VerbForm=Fin",
                    "Variant=Short|VerbForm=Part|Voice=Pass",
                    "Case=Nom",
                    "VerbForm=Inf",
                    "",
                ],
            ),
            (
                "Он читает книгу и проводит время .",
                [2, 0, 2, 5, 2, 5, 2],
                ["nsubj", "root", "obj", "cc", "conj", "obj", "punct"],
                ["PRON", "VERB", "NOUN", "CCONJ", "VERB", "NOUN", "PUNCT"],
                ["Case=Nom", "VerbForm=Fin", "Case=Acc", "", "VerbForm=Fin", "Case=Acc", ""],
            ),
            (
                "Проверка проведена комиссией в присутствии руководства .",
                [2, 0, 2, 5, 2, 5, 2],
                ["nsubj:pass", "root", "obl:agent", "case", "obl", "nmod", "punct"],
                ["NOUN", "VERB", "NOUN", "ADP", "NOUN", "NOUN", "PUNCT"],
                [
                    "Case=Nom",
                    "Variant=Short|VerbForm=Part|Voice=Pass",
                    "Case=Ins",
                    "",
                    "Case=Loc",
                    "Case=Gen",
                    "",
                ],
            ),
            # Творительный obl при возвратном глаголе - агенс, а не именная часть
            (
                "Работа проводится инспекцией .",
                [2, 0, 2, 2],
                ["nsubj", "root", "obl", "punct"],
                ["NOUN", "VERB", "NOUN", "PUNCT"],
                ["Case=Nom", "VerbForm=Fin|Voice=Mid", "Case=Ins", ""],
            ),
        ]
    )
    words = tree_words(document)
    pairs = find_split_predicates(words)
    assert [(verb.form, noun.form) for verb, noun in pairs] == [
        ("осуществляет", "проверку"),
        ("оказывает", "помощь"),
        ("принято", "решение"),
        ("проведена", "Проверка"),
        ("проводится", "Работа"),
    ]
    assert is_light_verb(words[1]) and is_light_verb(words[5]) and not is_light_verb(words[14])
    assert is_split_predicate_noun(words[2]) and is_split_predicate_noun(words[6])
    assert not is_split_predicate_noun(words[3]) and not is_split_predicate_noun(words[15])
    assert get_lemma(words[2]) == "проверка"
    assert get_lemma(words[1]) == "осуществлять"
    ss = SyntaxStats(document)
    assert ss.n_split_predicates == 5
    assert ss.split_predicates == (
        "осуществляет проверку",
        "оказывает помощь",
        "принято решение",
        "проведена Проверка",
        "проводится Работа",
    )
    assert ss.split_predicates_per_sent == 1
    assert ss.noun_verb_ratio == pytest.approx(13 / 8)


def test_split_predicate_is_not_an_aside():
    """Пояснение после тире - не именная часть сказуемого"""
    sentence = (
        "Комиссия провела день - проверка .",
        [2, 0, 2, 5, 2, 2],
        ["nsubj", "root", "obj", "punct", "parataxis", "punct"],
        ["NOUN", "VERB", "NOUN", "PUNCT", "NOUN", "PUNCT"],
        ["Case=Nom", "VerbForm=Fin", "Case=Acc", "", "Case=Nom", ""],
    )
    assert find_split_predicates(tree_words(build_document([sentence]))) == []


def test_single_word_sentence():
    ss = SyntaxStats(build_document(SENTENCES[3:4]))
    assert isnan(ss.mean_dependency_distance)
    assert isnan(ss.std_dependency_distance)
    assert isnan(ss.p_adjacent_dependencies)
    assert isnan(ss.max_dependency_distance)
    assert ss.tree_depth == 0
    assert ss.nodes_per_leaf == 1
    assert ss.clauses_per_sent == 1
    assert ss.mean_clause_len == 1
    assert isnan(ss.verb_valency)
    assert isnan(ss.mean_coordination_chain_len)
    assert ss.modifiers_per_noun == 0
    assert isnan(ss.p_passive)
    assert isnan(ss.p_agentless_passive)
    assert isnan(ss.mean_participle_clause_len)
    assert isnan(ss.mean_converb_clause_len)


def test_no_nouns():
    ss = SyntaxStats(build_document(SENTENCES[1:2]))
    assert isnan(ss.modifiers_per_noun)
    assert ss.p_passive == 0
    assert isnan(ss.p_agentless_passive)


# Рост цен на нефть замедлился; он говорил о повышении эффективности работы отдела
NOMINAL_SENTENCES = [
    (
        "Рост цен на нефть замедлился .",
        [5, 1, 4, 2, 0, 5],
        ["nsubj", "nmod", "case", "nmod", "root", "punct"],
        ["NOUN", "NOUN", "ADP", "NOUN", "VERB", "PUNCT"],
        ["Case=Nom", "Case=Gen", "", "Case=Acc", "VerbForm=Fin", ""],
    ),
    (
        "Он говорил о повышении эффективности работы отдела .",
        [2, 0, 4, 2, 4, 5, 6, 2],
        ["nsubj", "root", "case", "obl", "nmod", "nmod", "nmod", "punct"],
        ["PRON", "VERB", "ADP", "NOUN", "NOUN", "NOUN", "NOUN", "PUNCT"],
        ["Case=Nom", "VerbForm=Fin", "", "Case=Loc", "Case=Gen", "Case=Gen", "Case=Gen", ""],
    ),
]


def test_nominal_chains(document):
    """Именная цепочка - родительные и предложные звенья вперемешку"""
    nominal = build_document(NOMINAL_SENTENCES)
    first, second = tree_sents(nominal)
    assert [token.form for token in first if is_nominal_chain_link(token)] == ["цен", "нефть"]
    assert (calc_nominal_chains(first), calc_genitive_chains(first)) == ([2], [])
    assert (calc_nominal_chains(second), calc_genitive_chains(second)) == ([4], [3])
    ss = SyntaxStats(nominal)
    assert (ss.n_nominal_chains, ss.nominal_chains_per_sent, ss.max_nominal_chain_len) == (2, 1, 4)
    assert ss.max_prep_chain_len == 0
    # Цепочка родительных - частный случай именной
    words = tree_words(document)
    assert calc_nominal_chains(words) == calc_genitive_chains(words) == [3]


def test_calc_genitive_chains(document, sents):
    assert [calc_genitive_chains(sent) for sent in sents] == [[], [], [3], [], []]
    assert calc_genitive_chains(tree_words(document)) == [3]
    assert [is_genitive_modifier(token) for token in sents[2]] == [
        False,
        True,
        True,
        True,
        False,
        False,
    ]
    assert not is_genitive_modifier(sents[4][3])


def test_clause_heads(sents):
    assert [token.form for sent in sents for token in sent if is_clause_head(token)] == [
        "продан",
        "сказал",
        "придёт",
        "ушёл",
        "обсуждалось",
        "Ночь",
        "хотел",
        "уйти",
    ]
    assert [
        token.form for sent in sents for token in sent if is_subordinate_clause_head(token)
    ] == ["придёт"]
    assert [
        token.form for sent in sents for token in sent if is_infinitive_clause_head(token)
    ] == ["уйти"]


@pytest.mark.parametrize(
    ("source", "clauses", "infinitive", "periphrasis"),
    [
        ("Он может уйти.", ["может"], [], True),
        ("Она должна была прийти.", ["должна"], [], True),
        ("Он начал читать и писать.", ["начал"], [], True),
        ("Он перестал курить.", ["перестал"], [], True),
        ("Давайте играть.", ["Давайте"], [], True),
        ("Давай пойдём.", ["Давай"], [], True),
        ("Не давайте детям играть.", ["давайте", "играть"], ["играть"], False),
        ("Он хочет уйти.", ["хочет", "уйти"], ["уйти"], False),
        ("Я попросил его уйти.", ["попросил", "уйти"], ["уйти"], False),
        ("Он решил уехать.", ["решил", "уехать"], ["уехать"], False),
        # Инфинитив дополняет слово выше неличных xcomp
        (
            build_document(
                [
                    (
                        "Он оказался способным понять .",
                        [2, 0, 2, 3, 2],
                        ["nsubj", "root", "xcomp", "xcomp", "punct"],
                        ["PRON", "VERB", "ADJ", "VERB", "PUNCT"],
                        ["Case=Nom", "VerbForm=Fin", "Case=Ins", "VerbForm=Inf", ""],
                    )
                ]
            ),
            ["оказался", "понять"],
            ["понять"],
            False,
        ),
        # Глагол с леммой краткой формы - не модальное прилагательное
        ("Его вынудили уйти.", ["вынудили", "уйти"], ["уйти"], False),
        ("Он продолжал пытаться уйти.", ["продолжал", "уйти"], ["уйти"], True),
        # Инфинитив в обороте принадлежит обороту
        ("Желая уйти, он встал.", ["встал"], [], False),
        ("Человек, решивший уйти, встал.", ["встал"], [], False),
    ],
)
def test_infinitive_clauses(source, clauses, infinitive, periphrasis):
    """Инфинитив при глаголе - своя клауза, но не придаточная, кроме сочетаний одной предикации"""
    document = parse_document(source)
    words = tree_words(document)
    assert [token.form for token in words if is_clause_head(token)] == clauses
    assert not any(is_subordinate_clause_head(token) for token in words)
    assert [token.form for token in words if is_infinitive_clause_head(token)] == infinitive
    ss = SyntaxStats(document)
    assert (ss.n_clauses, ss.n_subordinate_clauses) == (len(clauses), 0)
    assert ss.n_infinitive_clauses == len(infinitive)
    assert [token.form for token in words if is_infinitive_clause(token)] == infinitive
    xcomp = next(token for token in words if token.deprel == "xcomp")
    assert ss.is_infinitive_periphrasis(xcomp) is is_infinitive_periphrasis(xcomp) is periphrasis


@pytest.mark.parametrize("text", ["Он хочет уйти и спать.", "Он хотел бросить все и бежать."])
def test_infinitive_conjuncts(text):
    """Однородный инфинитив не судится по лемме первого однородного («бросить» - фазовый глагол)"""
    ss = SyntaxStats(text)
    assert (ss.n_clauses, ss.n_infinitive_clauses) == (3, 2)


def test_infinitive_conjunct_of_modal_word():
    """Инфинитив, который модель повесила через conj на модальное слово, - перифраза"""
    document = build_document(
        [
            (
                "Нужно встать и идти .",
                [0, 1, 4, 1, 1],
                ["root", "csubj", "cc", "conj", "punct"],
                ["ADJ", "VERB", "CCONJ", "VERB", "PUNCT"],
                ["Variant=Short", "VerbForm=Inf", "", "VerbForm=Inf", ""],
            )
        ]
    )
    words = tree_words(document)
    assert is_infinitive_periphrasis(words[3]) and not is_clause_head(words[3])


@pytest.mark.parametrize(
    "source",
    [unicodedata.normalize("NFD", "Давай пойдём."), "Дава\u0301й пойдём."],
    ids=["nfd", "stress"],
)
def test_hortative_folded(source):
    """Побудительная форма в NFD и со знаком ударения - перифраза, как «Давай пойдём.»"""
    ss = SyntaxStats(source)
    assert (ss.n_clauses, ss.n_subordinate_clauses) == (1, 0)


def test_infinitive_periphrasis_hook():
    """Крючок подкласса меняет и клаузы, и придаточные"""

    class Wishes(SyntaxStats):
        def is_infinitive_periphrasis(self, token):
            return get_lemma(token.head) == "хотеть" or super().is_infinitive_periphrasis(token)

    document = parse_document("Он хочет уйти, но может остаться.")
    ss, wishes = SyntaxStats(document), Wishes(document)
    assert (ss.n_clauses, ss.n_infinitive_clauses) == (3, 1)
    assert (wishes.n_clauses, wishes.n_infinitive_clauses) == (2, 0)


@pytest.mark.parametrize(
    "text",
    [
        "Мне нужно уйти.",
        "Мне надо уйти.",
        "Можно войти?",
        "Нельзя курить.",
        "Необходимо проверить данные.",
        "Вам следует уйти.",
        "Пора идти домой.",
        "Он взялся читать.",
        "Он кинулся бежать.",
        "Мне пришлось уйти.",
        "Мне приходится уходить.",
        "Стоит отметить это.",
        # Модальные краткие прилагательные во всех формах; полная форма - своя клауза (выше)
        *(
            f"{subject} {adjective} {verb}."
            for adjective_forms, verb in (
                (("готов", "готова", "готовы"), "уйти"),
                (("рад", "рада", "рады"), "помочь"),
                (("намерен", "намерена", "намерены"), "уехать"),
                (("обязан", "обязана", "обязаны"), "прийти"),
                (("способен", "способна", "способны"), "решить"),
                (("склонен", "склонна", "склонны"), "преувеличивать"),
                (("вынужден", "вынуждена", "вынуждены"), "уйти"),
            )
            for subject, adjective in zip(("Он", "Она", "Они"), adjective_forms, strict=True)
        ),
    ],
)
def test_periphrases_of_one_clause(text):
    """Инфинитив-подлежащее модального слова и инфинитив при «взяться», «кинуться» -
    одна предикация"""
    ss = SyntaxStats(text)
    assert (ss.n_clauses, ss.n_subordinate_clauses, ss.n_infinitive_clauses) == (1, 0, 0)


def test_finite_xcomp():
    """Личная форма со связью xcomp и своим подлежащим - клауза (прямая речь), кроме
    перифразы («давай пойдём»)"""
    document = build_document(
        [
            (
                "Он сказал , мы пойдём .",
                [2, 0, 5, 5, 2, 2],
                ["nsubj", "root", "punct", "nsubj", "xcomp", "punct"],
                ["PRON", "VERB", "PUNCT", "PRON", "VERB", "PUNCT"],
                ["", "VerbForm=Fin", "", "", "VerbForm=Fin", ""],
            ),
            (
                "Давай пойдём .",
                [0, 1, 1],
                ["root", "xcomp", "punct"],
                ["VERB", "VERB", "PUNCT"],
                ["VerbForm=Fin", "VerbForm=Fin", ""],
            ),
        ]
    )
    words = tree_words(document)
    assert is_clause_head(words[4]) and not is_clause_head(words[7])


@pytest.mark.parametrize(
    ("text", "n_clauses"),
    [
        ("Бабуся, я пойду покормлю цыплят.", 1),
        ("Пойду посмотрю, что там.", 2),
        ("Старик сидит завтракает.", 1),
        ("Давай пойдём домой.", 1),
    ],
)
def test_serial_verbs(text, n_clauses):
    """Личная форма под xcomp без своего подлежащего - часть сказуемого вершины"""
    assert SyntaxStats(text).n_clauses == n_clauses


def test_short_form_is_a_predicate():
    """Краткая форма - сказуемое своей клаузы и не причастный оборот (verb_form)"""
    document = build_document(
        [
            (
                "Они бегают и упитаны , дом построен в лесу .",
                [2, 0, 4, 2, 2, 7, 2, 9, 7, 2],
                [
                    "nsubj",
                    "root",
                    "cc",
                    "conj",
                    "punct",
                    "nsubj:pass",
                    "parataxis",
                    "case",
                    "obl",
                    "punct",
                ],
                ["PRON", "VERB", "CCONJ", "ADJ", "PUNCT", "NOUN", "VERB", "ADP", "NOUN", "PUNCT"],
                [
                    "",
                    "VerbForm=Fin",
                    "",
                    "Variant=Short",
                    "",
                    "",
                    "Variant=Short|VerbForm=Part",
                    "",
                    "",
                    "",
                ],
            )
        ]
    )
    words = tree_words(document)
    assert [verb_form(words[i]) for i in (1, 3, 6, 7)] == ["Fin", "Fin", "Fin", ""]
    assert is_predicate(words[3]) and is_clause_head(words[3])
    assert is_clause_head(words[6]) and not is_participle_clause(words[6])


def test_short_participle_under_xcomp():
    """Краткое причастие под xcomp - часть сказуемого вершины, не клауза и не оборот"""
    document = build_document(
        [
            (
                "Проект оказался заморожен на год .",
                [2, 0, 2, 5, 3, 2],
                ["nsubj", "root", "xcomp", "case", "obl", "punct"],
                ["NOUN", "VERB", "VERB", "ADP", "NOUN", "PUNCT"],
                ["", "VerbForm=Fin", "Variant=Short|VerbForm=Part", "", "", ""],
            )
        ]
    )
    words = tree_words(document)
    assert verb_form(words[2]) == ""
    assert not is_clause_head(words[2]) and not is_participle_clause(words[2])
    stats = SyntaxStats(document)
    assert (stats.n_clauses, stats.n_participle_clauses) == (1, 0)


def test_subordinate_conj():
    document = build_document(
        [
            (
                "Он знал , что она придёт и уйдёт .",
                [2, 0, 6, 6, 6, 2, 8, 6, 2],
                ["nsubj", "root", "punct", "mark", "nsubj", "ccomp", "cc", "conj", "punct"],
                ["PRON", "VERB", "PUNCT", "SCONJ", "PRON", "VERB", "CCONJ", "VERB", "PUNCT"],
                ["", "VerbForm=Fin", "", "", "", "VerbForm=Fin", "", "VerbForm=Fin", ""],
            )
        ]
    )
    assert [token.form for token in tree_words(document) if is_subordinate_clause_head(token)] == [
        "придёт",
        "уйдёт",
    ]
    ss = SyntaxStats(document)
    assert ss.n_clauses == 3
    assert ss.n_subordinate_clauses == 2


def test_parataxis():
    document = build_document(
        [
            (
                "Во-первых , он не пришёл .",
                [5, 5, 5, 5, 0, 5],
                ["parataxis", "punct", "nsubj", "advmod", "root", "punct"],
                ["ADV", "PUNCT", "PRON", "PART", "VERB", "PUNCT"],
                ["", "", "Case=Nom", "Polarity=Neg", "VerbForm=Fin", ""],
            ),
            (
                "Он сказал : уходи .",
                [2, 0, 2, 2, 2],
                ["nsubj", "root", "punct", "parataxis", "punct"],
                ["PRON", "VERB", "PUNCT", "VERB", "PUNCT"],
                ["Case=Nom", "VerbForm=Fin", "", "Mood=Imp|VerbForm=Fin", ""],
            ),
            (
                "Она думала , что он умён .",
                [2, 0, 6, 6, 6, 2, 2],
                ["nsubj", "root", "punct", "mark", "nsubj", "ccomp", "punct"],
                ["PRON", "VERB", "PUNCT", "SCONJ", "PRON", "ADJ", "PUNCT"],
                ["Case=Nom", "VerbForm=Fin", "", "", "Case=Nom", "Variant=Short", ""],
            ),
        ]
    )
    assert [token.form for token in tree_words(document) if is_clause_head(token)] == [
        "пришёл",
        "сказал",
        "уходи",
        "думала",
        "умён",
    ]
    assert not is_predicate(tree_words(document)[0])
    assert is_predicate(tree_words(document)[9])
    assert is_predicate(tree_words(document)[16])
    ss = SyntaxStats(document)
    assert ss.n_clauses == 5
    assert ss.n_subordinate_clauses == 1


def test_max_dependency_distance_skips_sents_without_dependencies():
    ss = SyntaxStats(build_document([SENTENCES[3], SENTENCES[1]]))
    assert ss.max_dependency_distance == 5
    assert ss.mean_dependency_distance == pytest.approx(13 / 6)


def test_token_predicates(sents):
    first, second, _, _, last = sents
    assert is_participle(first[2])
    assert not is_participle(first[6]) and not is_participle(first[0])
    assert is_participle_clause(first[2])
    assert not is_participle_clause(first[6])
    assert subtree_len(first[2]) == 2
    assert is_passive(first[2]) and not is_agentless(first[2])
    assert is_passive(first[6]) and is_agentless(first[6])
    assert not is_passive(second[1])
    assert not is_finite_verb(first[5])
    assert is_finite_verb(second[1])
    assert [calc_valency(token) for token in (second[1], second[5], second[8])] == [2, 2, 0]
    assert is_negation(second[4]) and is_negation(last[0]) and not is_negation(last[1])
    assert is_converb_clause(last[8])
    assert not is_converb_clause(last[6])


def test_count_noun_modifiers(sents):
    assert [count_noun_modifiers(token) for token in sents[2]] == [1, 1, 1, 0, 0, 0]
    assert count_noun_modifiers(sents[0][0]) == 1


def test_get_stats(ss):
    stats = ss.get_stats()
    assert list(stats) == list(SYNTAX_STATS_DESC)
    for key in SYNTAX_STATS_DESC:
        assert stats[key] == getattr(ss, key)


def test_print_stats(ss, capsys):
    ss.print_stats()
    captured = capsys.readouterr().out
    for value in SYNTAX_STATS_DESC.values():
        assert value in captured


def test_text():
    document = parse_document(text)
    ss = SyntaxStats(document)
    assert ss.n_sents == len(document.sentences)
    assert ss.n_words == len(document_words(document))
    assert ss.n_leaves + ss.n_subtrees == ss.n_words
    assert ss.n_clauses >= ss.n_sents
    assert ss.n_subordinate_clauses <= ss.n_clauses
    assert ss.n_passive <= ss.n_verbs
    assert 0 <= ss.p_adjacent_dependencies <= 1
    assert ss.tree_depth >= 1
    assert ss.max_dependency_distance >= 1
    assert ss.n_coordination_chains >= 1
    assert ss.n_genitive_chains >= 1
    # «выражающими их словами»
    assert ss.n_participle_clauses == 1
    assert ss.n_converb_clauses == ss.n_passive == 0


@pytest.mark.parametrize(
    ("hyphenated", "plain"),
    [
        ("Затем я понял кое-что и другое.", "Затем я понял всё и другое."),
        (
            "В углу стоял диван-кровать, который купили вчера.",
            "В углу стоял диван, который купили вчера.",
        ),
        ("Он занял кресло вице-губернатора области.", "Он занял кресло губернатора области."),
        ("Он вице-губернатор.", "Он губернатор."),
    ],
)
def test_hyphenated_words(hyphenated, plain):
    # Дефисное слово - одно слово дерева, деревья пар одинаковые
    first, second = SyntaxStats(hyphenated), SyntaxStats(plain)
    for name in (
        "mean_dependency_distance",
        "max_dependency_distance",
        "tree_depth",
        "n_coordination_chains",
        "n_leaves",
        "c_children",
        "c_deps",
        "n_clauses",
        "n_genitive_chains",
    ):
        assert getattr(first, name) == getattr(second, name), name


def test_parenthetical_parataxis():
    """Вводное слово со связью parataxis клаузы не образует"""
    ss = SyntaxStats("Во-первых, он не пришёл. Он, например, не пришёл. Он, конечно, не пришёл.")
    assert ss.n_clauses == 3
    assert isnan(ss.p_agentless_passive)


def test_text_split_predicates():
    ss = SyntaxStats(
        "Комиссия осуществляет проверку документов и оказывает содействие участникам. "
        "Было принято решение о проведении консультаций. Он читает книгу."
    )
    assert ss.split_predicates == (
        "осуществляет проверку",
        "оказывает содействие",
        "принято решение",
    )
    assert ss.split_predicates_per_sent == 1
    assert ss.noun_verb_ratio == pytest.approx(9 / 4)


def test_is_split_predicate_noun_verb():
    words = tree_words("Провели работу. Получили работу. Получили разрешение.")
    assert is_split_predicate_noun(words[1], verb=words[0])
    assert not is_split_predicate_noun(words[4], verb=words[3])
    assert is_split_predicate_noun(words[4])
    assert is_split_predicate_noun(words[7], verb=words[6])


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Проверка проводится комиссией.", [("проводится", "Проверка")]),
        ("Меры принимаются руководством.", [("принимаются", "Меры")]),
        ("Контроль осуществляется ежедневно.", [("осуществляется", "Контроль")]),
        ("Работа ведётся постоянно.", [("ведётся", "Работа")]),
        (
            "Проверка была проведена инспекцией в присутствии руководства.",
            [("проведена", "Проверка")],
        ),
        ("Решение принято комиссией с учетом замечаний.", [("принято", "Решение")]),
        ("Он предпринял шаг навстречу при поддержке друзей.", [("предпринял", "шаг")]),
        ("Он сделал шаг назад.", []),
        ("Он получил работу на заводе.", []),
        ("Он получил место учителя.", []),
        ("Эпидемия приняла массовый характер.", [("приняла", "характер")]),
        ("Образцы подвергли тщательному анализу.", [("подвергли", "анализу")]),
        ("По этому факту ведётся проверка.", [("ведётся", "проверка")]),
        ("Он совершил попытку побега.", [("совершил", "попытку")]),
        ("Помощь была оказана вовремя.", [("оказана", "Помощь")]),
        ("Ошибка получилась случайно.", []),
        ("Комиссия осуществляет функции контроля.", [("осуществляет", "функции")]),
        ("Камень получил название лунного.", [("получил", "название")]),
        ("Съезд принял резолюцию.", [("принял", "резолюцию")]),
        ("Он имел звание камер-юнкера.", []),
        ("Он носит платье.", []),
        ("Кот имеет хвост.", []),
    ],
)
def test_split_predicates_cases(text, expected):
    pairs = find_split_predicates(tree_words(text))
    assert [(verb.form, noun.form) for verb, noun in pairs] == expected


def test_is_reflexive():
    words = tree_words("Проверка проводится, отчет сдан, кот спит.")
    assert is_reflexive(words[1])
    assert is_reflexive(words[4])
    assert not is_reflexive(words[7])
    assert not is_reflexive(words[0])


def test_text_constructions():
    ss = SyntaxStats(
        "Дом, построенный рабочими в прошлом году, был продан. Он ушёл, хлопнув дверью."
    )
    assert ss.n_participle_clauses == 1
    assert ss.mean_participle_clause_len == 5
    assert ss.n_converb_clauses == 1
    assert ss.mean_converb_clause_len == 2
    assert ss.n_passive == 2
    assert ss.n_agentless_passive == 1


def test_negation_stress_mark():
    """Частица «не» со знаком ударения без признака Polarity - тоже отрицание"""
    document = Document.from_tokens("не́ НЕ", [0, 4], [3, 6])
    document.set_columns(upos=["PART", "PART"])
    assert [is_negation(token) for token in get_tree(document).words] == [True, True]


def test_clause_head_conj_loop():
    """Однородные, зацикленные разбором через conj, - не клауза, а не RecursionError"""
    document = build_document(
        [
            (
                "Он пришел ушел спал",
                [2, 0, 4, 3],
                ["nsubj", "root", "conj", "conj"],
                ["PRON", "VERB", "VERB", "VERB"],
                [""] * 4,
            )
        ]
    )
    assert not is_clause_head(tree_words(document)[2])
    assert SyntaxStats(document).n_clauses == 1


def test_pickle():
    """Объект синтаксических статистик сериализуется вместе со словами предложений"""
    import copy
    import pickle

    stats = SyntaxStats("Дом, построенный рабочими, был продан. Он ушёл, хлопнув дверью.")
    for clone in (pickle.loads(pickle.dumps(stats)), copy.deepcopy(stats)):
        assert repr(clone.get_stats()) == repr(stats.get_stats())
        assert [token.form for token in clone.sents[1]] == ["Он", "ушёл", "хлопнув", "дверью"]


# Вводное слово и вводное предложение со своими союзом и подлежащим
PARENTHETICALS = (
    "Он , кажется , ушел , как сказал доцент .",
    [5, 3, 5, 3, 0, 8, 8, 5, 8, 5],
    [
        "nsubj", "punct", "parataxis:discourse", "punct", "root", "punct", "mark",
        "parataxis:discourse", "nsubj", "punct",
    ],
    ["PRON", "PUNCT", "VERB", "PUNCT", "VERB", "PUNCT", "SCONJ", "VERB", "NOUN", "PUNCT"],
    ["Case=Nom", "", "VerbForm=Fin", "", "VerbForm=Fin", "", "", "VerbForm=Fin", "", ""],
)  # fmt: skip


def test_parenthetical_is_no_clause():
    """Вводный глагол без своих союза и подлежащего - не клауза, вводное предложение - клауза"""
    words = tree_words(build_document([PARENTHETICALS]))
    assert [word.form for word in words if is_parenthetical_parataxis(word)] == ["кажется"]
    assert [word.form for word in words if is_clause_head(word)] == ["ушел", "сказал"]


# Разборы, которых ruSyntax не дает: союз однородной или вставной клаузы, «что» со связью mark
BECAUSE_CONJ = (
    "Он ушел , ибо устал .",
    [2, 0, 5, 5, 2, 2],
    ["nsubj", "root", "punct", "mark", "conj", "punct"],
    ["PRON", "VERB", "PUNCT", "SCONJ", "VERB", "PUNCT"],
    ["Case=Nom", "VerbForm=Fin", "", "", "VerbForm=Fin", ""],
)
# «что ж» - частица и без вопросительного знака
WHAT_PARTICLE = (
    "Ну и что ж ты бы мог сделать .",
    [7, 7, 7, 7, 7, 7, 0, 7, 7],
    ["discourse", "cc", "mark", "discourse", "nsubj", "aux", "root", "xcomp", "punct"],
    ["PART", "CCONJ", "SCONJ", "PART", "PRON", "AUX", "VERB", "VERB", "PUNCT"],
    ["", "", "", "", "Case=Nom", "", "VerbForm=Fin", "VerbForm=Inf", ""],
)
# Вопрос реплики посреди предложения (SovChLit)
REPLICA_QUESTION = (
    "— А что вы теперь с нашими письмами сделаете ? — спрашивает Тима .",
    [9, 9, 9, 9, 9, 8, 8, 9, 12, 9, 12, 0, 12, 12],
    [
        "punct", "cc", "mark", "nsubj", "advmod", "case", "det", "obl", "parataxis", "punct",
        "punct", "root", "nsubj", "punct",
    ],
    [
        "PUNCT", "CCONJ", "SCONJ", "PRON", "ADV", "ADP", "DET", "NOUN", "VERB", "PUNCT",
        "PUNCT", "VERB", "PROPN", "PUNCT",
    ],
    [""] * 8 + ["VerbForm=Fin", "", "", "VerbForm=Fin", "", ""],
)  # fmt: skip
COLON_QUESTION = (
    "Любопытно стало Ваське : что это с ним сделалось ?",
    [2, 0, 2, 9, 9, 9, 8, 9, 2, 2],
    ["advmod", "root", "iobj", "punct", "mark", "nsubj", "case", "obl", "parataxis", "punct"],
    ["ADV", "VERB", "PROPN", "PUNCT", "SCONJ", "PRON", "ADP", "PRON", "VERB", "PUNCT"],
    ["", "VerbForm=Fin", "", "", "", "", "", "", "VerbForm=Fin", ""],
)
LINE_BREAK_QUESTION = (
    "Он сказал\nчто вы сделаете ?",
    [2, 0, 5, 5, 2, 2],
    ["nsubj", "root", "mark", "nsubj", "ccomp", "punct"],
    ["PRON", "VERB", "SCONJ", "PRON", "VERB", "PUNCT"],
    ["", "VerbForm=Fin", "", "", "VerbForm=Fin", ""],
)
# Без вопросительного знака «что» после перевода строки - союз
LINE_BREAK_STATEMENT = (LINE_BREAK_QUESTION[0].replace("?", "."), *LINE_BREAK_QUESTION[1:])
CORRELATIVE_THEN = (
    "Пел он громко , и так как мать молчала , то Васька решил .",
    [0, 1, 1, 13, 13, 13, 6, 9, 13, 9, 13, 13, 1, 1],
    [
        "root", "nsubj", "advmod", "punct", "cc", "mark", "fixed", "nsubj", "advcl", "punct",
        "advmod", "nsubj", "conj", "punct",
    ],
    [
        "VERB", "PRON", "ADV", "PUNCT", "CCONJ", "ADV", "SCONJ", "NOUN", "VERB", "PUNCT", "PART",
        "PROPN", "VERB", "PUNCT",
    ],
    [
        "VerbForm=Fin", "Case=Nom", "", "", "", "", "", "Case=Nom", "VerbForm=Fin", "", "",
        "Case=Nom", "VerbForm=Fin", "",
    ],
)  # fmt: skip
PARENTHETICAL_WHAT = (
    "Петля не петля , а вышла , что называется , штука хорошая .",
    [3, 3, 0, 6, 6, 3, 9, 9, 6, 12, 12, 3, 3],
    [
        "nsubj", "advmod", "root", "punct", "cc", "conj", "punct", "mark", "parataxis", "punct",
        "nsubj", "conj", "punct",
    ],
    [
        "NOUN", "PART", "NOUN", "PUNCT", "CCONJ", "VERB", "PUNCT", "SCONJ", "VERB", "PUNCT",
        "NOUN", "ADJ", "PUNCT",
    ],
    [
        "Case=Nom", "", "Case=Nom", "", "", "VerbForm=Fin", "", "", "VerbForm=Fin", "",
        "Case=Nom", "Case=Nom", "",
    ],
)  # fmt: skip
# «Не то чтобы» - частица (Чехов)
NOT_THAT = (
    "Полюбила меня … или нет , не то чтобы полюбила …",
    [0, 1, 1, 5, 1, 10, 10, 7, 10, 1, 1],
    ["root", "obj", "punct", "cc", "conj", "punct", "advmod", "fixed", "mark", "conj", "punct"],
    ["VERB", "PRON", "PUNCT", "CCONJ", "PART", "PUNCT", "PART", "PRON", "SCONJ", "VERB", "PUNCT"],
    ["VerbForm=Fin", "", "", "", "", "", "", "", "", "VerbForm=Fin", ""],
)


@pytest.mark.parametrize(
    ("source", "word", "expected"),
    [
        (build_document([BECAUSE_CONJ]), "ибо", True),
        ("Он ушел, после того как все легли.", "как", True),
        ("Он бежал быстро, как бегают зайцы.", "как", False),
        ("Он молчит, тогда как все кричат.", "тогда", True),
        ("Петля не петля, а вышла, что называется, штука хорошая.", "что", False),
        (build_document([WHAT_PARTICLE]), "что", False),
        (build_document([REPLICA_QUESTION]), "что", False),
        ("Он сказал, что придет.", "что", True),
        ("Когда у тебя заболел живот, то я к тебе зашёл.", "то", False),
        (build_document([COLON_QUESTION]), "что", False),
        (build_document([LINE_BREAK_QUESTION]), "что", False),
        (build_document([LINE_BREAK_STATEMENT]), "что", True),
        # «То» - подлежащее придаточного, а не соотносительное слово союза
        ("Если случится то, мы уйдем.", "если", True),
    ],
)
def test_is_subordinating_mark(source, word, expected):
    """Подчинительный союз - по списку и контексту: составной «после того как», не «то»
    главной клаузы и не местоимение «что»"""
    document = parse_document(source)
    words = tree_words(document)
    marks = [token for token in words if token.deprel == "mark" and token.form.lower() == word]
    assert marks and is_subordinating_mark(marks[0]) is expected
    stats = SyntaxStats(document)
    assert stats.is_subordinating_mark(marks[0]) is expected
    # Модульные проверки клауз - с тем же правилом союза
    marked = [
        token
        for token in words
        if token.deprel in ("conj", "parataxis") and marks[0] in token.children
    ]
    for head in marked:
        assert is_subordinate_clause_head(head) == stats.is_subordinate_clause_head(head)


@pytest.mark.parametrize("sentence", [NOT_THAT, REPLICA_QUESTION])
def test_marks_of_particles_and_replicas(sentence):
    """Союз после «не то» и местоимение в начале реплики с вопросом или восклицанием -
    не подчинительные союзы"""
    assert SyntaxStats(build_document([sentence])).n_subordinate_clauses == 0


def test_conjuncts_of_a_marked_clause():
    """Однородные помеченной клаузы с общим подлежащим - сказуемые главной, которые разбор
    повесил на придаточное, а не придаточные"""
    document = build_document(
        [
            (
                "Королевна одумалась , что сказала слово , заплакала и воротилась домой .",
                [2, 0, 5, 5, 2, 5, 8, 5, 10, 5, 10, 2],
                [
                    "nsubj", "root", "punct", "mark", "conj", "obj", "punct", "conj", "cc", "conj",
                    "advmod", "punct",
                ],
                [
                    "NOUN", "VERB", "PUNCT", "SCONJ", "VERB", "NOUN", "PUNCT", "VERB", "CCONJ",
                    "VERB", "ADV", "PUNCT",
                ],
                [
                    "Case=Nom", "VerbForm=Fin", "", "", "VerbForm=Fin", "Case=Acc", "",
                    "VerbForm=Fin", "", "VerbForm=Fin", "", "",
                ],
            )
        ]
    )  # fmt: skip
    stats = SyntaxStats(document)
    heads = {token.form: token for token in tree_words(document)}
    assert stats.is_subordinate_clause_head(heads["сказала"])
    assert not any(
        stats.is_subordinate_clause_head(heads[word]) for word in ("заплакала", "воротилась")
    )
    assert stats.n_t_units == 1


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Вчера вечером кот спал.", {"words_before_root": 3.0}),
        ("Кот спит. Спит собака.", {"p_preverbal_subjects": 0.5}),
        (
            "Книга лежит на столе в комнате у окна.",
            {"prep_chains_per_sent": 1.0, "max_prep_chain_len": 2},
        ),
        (
            "Я знаю, что он придёт. Мы уйдём.",
            {"t_units_per_sent": 1.0, "clauses_per_t_unit": 1.5, "p_complex_t_units": 0.5},
        ),
        # Русское сочетание одной предикации - одна клауза; инфинитивная клауза - не клауза L2SCA
        ("Он может уйти.", {"clauses_per_sent": 1.0, "clauses_per_t_unit": 1.0}),
        ("Он хочет уйти.", {"clauses_per_sent": 2.0, "clauses_per_t_unit": 1.0}),
        ("Невозможно описать.", {"clauses_per_sent": 1.0}),
        # Причастие-определение - не глагольная группа, однородное сказуемое - не клауза L2SCA
        ("Читающий мальчик сидел у окна.", {"verb_phrases_per_t_unit": 1.0}),
        (
            "Он взял ведро и пошел за водой.",
            {"clauses_per_t_unit": 1.0, "coordinate_phrases_per_clause": 1.0},
        ),
        # Инфинитив с «чтобы» и при предикативе - инфинитивная клауза, а не придаточная
        (
            "Он пришел, чтобы помочь.",
            {"subordinate_clauses_per_sent": 0.0, "infinitive_clauses_per_sent": 1.0},
        ),
        ("Трудно сказать.", {"p_complex_sents": 0.0, "infinitive_clauses_per_sent": 1.0}),
        # Инфинитив при однородном инфинитиве перифразы сохраняет свою клаузу
        (
            "Мы все готовы придти к вам и помочь вам жить.",
            {"clauses_per_sent": 2.0, "infinitive_clauses_per_sent": 1.0},
        ),
        # Клауза conj с «ибо» - придаточная; «то» после «если» - соотносительное слово
        (
            build_document([BECAUSE_CONJ]),
            {
                "t_units_per_sent": 1.0,
                "subordinate_clauses_per_sent": 1.0,
                "p_complex_t_units": 1.0,
            },
        ),
        (
            "Он ушёл, ибо устал.",
            {
                "t_units_per_sent": 1.0,
                "subordinate_clauses_per_sent": 1.0,
                "p_complex_t_units": 1.0,
            },
        ),
        ("Если пойдет дождь, то мы останемся.", {"subordinate_clauses_per_sent": 1.0}),
        # Союз с «то» после него у того же сказуемого - главная клауза
        (
            build_document([CORRELATIVE_THEN]),
            {"t_units_per_sent": 2.0, "subordinate_clauses_per_sent": 1.0},
        ),
        (
            "Когда у тебя заболел живот, то я к тебе зашёл, а когда у меня горло, то ты не зашёл.",
            {"t_units_per_sent": 2.0},
        ),
        # «Что называется» - вставная конструкция, а не придаточное
        (
            build_document([PARENTHETICAL_WHAT]),
            {"p_complex_t_units": 0.0},
        ),
        # «То» вложенного «если..., то» не делает главной клаузу с «что»
        (
            "Они говорили, что сначала надо подумать и что если б удалось исключить Петрова "
            "из списка, то было бы очень хорошо.",
            {"t_units_per_sent": 1.0, "subordinate_clauses_per_sent": 3.0},
        ),
        ("Он молчит, тогда как все кричат.", {"subordinate_clauses_per_sent": 1.0}),
        # Предложная цепочка от именного сказуемого без связки
        ("Он в доме у мэра.", {"max_prep_chain_len": 2}),
    ],
)
def test_new_core_stats(source, expected):
    """Метрики ядра 0.4 на русских предложениях с русскими крючками клауз"""
    stats = SyntaxStats(source).get_stats()
    assert {key: stats[key] for key in expected} == pytest.approx(expected)


@pytest.mark.parametrize(
    "text",
    ["– Но так увлекаться невозможно, тут что-нибудь да есть.", "Так увлекаться возможно."],
)
def test_possible_with_infinitive(text):
    """«Возможно», «невозможно» с инфинитивом - одна предикация и у наречия ruMorph"""
    assert SyntaxStats(text).n_infinitive_clauses == 0


def test_opens_replica_after_line_break():
    """Реплика открывается после перевода строки, в том числе после начинающего ее слова"""
    from ruts.syntax_stats import _opens_replica

    for text in ("Он спросил\nа что вы теперь сделаете?", "Он сказал\nчто вы сделаете?"):
        word = next(w for w in tree_words(text) if w.form == "что")
        assert _opens_replica(word)
    word = next(w for w in tree_words("Он сказал, что вы сделаете.") if w.form == "что")
    assert not _opens_replica(word)


@pytest.mark.parametrize(
    "check",
    [
        is_participle,
        is_converb,
        is_negation,
        is_clause_head,
        is_infinitive_clause,
        is_infinitive_periphrasis,
        is_subordinate_clause_head,
        is_subordinating_mark,
        is_infinitive_clause_head,
        is_genitive_modifier,
        is_nominal_chain_link,
        is_participle_clause,
        is_converb_clause,
        get_lemma,
        is_light_verb,
        is_reflexive,
        is_split_predicate_noun,
    ],
)
def test_checks_of_a_word(check):
    """Функция слова дерева на слове документа anySeg - SourceTypeError с русским сообщением"""
    with pytest.raises(SourceTypeError, match=r"^Ожидается слово дерева TreeWord, а не Word$"):
        check(parse_document("Кот спит.").words[0])


@pytest.mark.parametrize(
    "check", [calc_genitive_chains, calc_nominal_chains, find_split_predicates]
)
def test_checks_of_words(check):
    """Последовательность слов документа anySeg - SourceTypeError; итератор читается один раз"""
    document = parse_document("Повышение эффективности использования ресурсов обсуждалось.")
    with pytest.raises(SourceTypeError, match=r"^Ожидается слово дерева TreeWord, а не Word$"):
        check(document.words)
    assert check(iter(tree_words(document))) == check(tree_words(document))


def test_split_predicate_noun_checks_the_verb():
    """Глагол оборота от вызывающего тоже проверяется"""
    document = parse_document("Он оказал помощь.")
    words = tree_words(document)
    assert is_split_predicate_noun(words[2], verb=words[1])
    with pytest.raises(SourceTypeError, match=r"^Ожидается слово дерева TreeWord, а не Word$"):
        is_split_predicate_noun(words[2], verb=document.words[1])


@pytest.mark.parametrize(
    ("name", "args"),
    [
        *[
            (name, ())
            for name in (
                "base_dep", "calc_valency", "count_children", "count_noun_modifiers",
                "get_children", "has_agent", "is_agentless", "is_parenthetical_parataxis", "is_passive", "is_predicate",
                "is_prep_complement", "is_root", "subtree_len", "is_finite_verb", "is_infinitive",
            )
        ],
        ("has_feature", ("VerbForm", "Fin")),
    ],
)  # fmt: skip
def test_core_checks_of_a_word(name, args):
    """Функции ядра на странице синтаксиса отвечают по-русски, как функции ruTS, и
    сохраняются pickle"""
    import pickle

    import ruts.syntax_stats

    function = getattr(ruts.syntax_stats, name)
    with pytest.raises(SourceTypeError, match=r"^Ожидается слово дерева TreeWord, а не Word$"):
        function(parse_document("Кот спит.").words[0], *args)
    assert pickle.loads(pickle.dumps(function)) is function


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("calc_coordination_chains", ()),
        ("calc_dependency_distances", ()),
        ("calc_tree_depth", ()),
        ("dependency_triples", ()),
        ("get_words", ()),
        ("calc_modifier_chains", (lambda word: True,)),
    ],
)
def test_core_checks_of_words(name, args):
    """Функции ядра последовательности слов на словах документа anySeg - русское сообщение"""
    import ruts.syntax_stats

    with pytest.raises(SourceTypeError, match=r"^Ожидается слово дерева TreeWord, а не Word$"):
        getattr(ruts.syntax_stats, name)(parse_document("Кот спит.").words, *args)


@pytest.mark.parametrize(
    ("text", "clauses", "subordinate"),
    [
        ("Мы находимся накануне великих событий, достойных Великой Русской Революции.", 1, 0),
        ("Выходит, что ВКП(б) росла и крепла через преодоление противоречий.", 3, 2),
        ("Для лыжников, которым тесно даже в скитуре, есть островок.", 2, 1),
    ],
)
def test_attribute_and_conditional_particle_are_no_clauses(text, clauses, subordinate):
    """Обособленное определение и частица «бы» («ВКП(б)») клаузы не образуют, а относительное
    предложение с предикативом - образует"""
    stats = SyntaxStats(text)
    assert (stats.n_clauses, stats.n_subordinate_clauses) == (clauses, subordinate)


def test_converb_clauses_without_homogeneous():
    """Однородные деепричастные обороты считаются и подсвечиваются отдельно"""
    text = "Кричал он, действительно вынимая наголо саблю и начиная махать ею."
    assert SyntaxStats(text).mean_converb_clause_len == 3.5
    fragments = [
        text[h.start : h.end] for h in highlight(text, layers=["converb_clauses"]).highlights
    ]
    assert fragments == ["действительно вынимая наголо саблю", "начиная махать ею"]


def test_participle_used_as_a_noun_is_no_clause():
    """Причастие с одним предлогом - существительное, а не оборот"""
    assert (
        SyntaxStats("Выбор между отмирающим и нарождающимся был ясен.").n_participle_clauses == 0
    )
