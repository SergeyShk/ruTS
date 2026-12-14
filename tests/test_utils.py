import unicodedata

import pytest
from anyseg import Document
from anyts.document import get_tree

import ruts.utils
import ruts.verse_stats
from ruts import (
    BasicStats,
    CohesionStats,
    DiversityStats,
    LexicalStats,
    MorphStats,
    PhonStats,
    StyleStats,
    WordsExtractor,
)
from ruts.datasets import FreqDict
from ruts.exceptions import SourceError, SourceTypeError
from ruts.morph_stats import word_to_ud
from ruts.style_stats import is_water_word
from ruts.utils import (
    _analyze_sentence,
    _analyze_sents,
    _analyze_text,
    _analyze_words,
    _parse_all,
    _parse_word,
    document_words,
    find_phrases,
    get_document,
    is_verbal_noun,
    iter_text_sents,
    iter_text_words,
    iter_tokens,
    lemmatize,
    normalize_yo,
    parse_document,
    strip_marks,
    word_analysis,
    word_form,
)
from tests.datasets.test_freq2011 import write_dict


def test_get_tree():
    """Дерево - у документа с разбором зависимостей, ошибки - по-русски с подсказкой"""
    tree = ruts.utils.get_tree(parse_document("Кот спит."))
    assert [word.deprel for word in tree.words] == ["nsubj", "root", "punct"]
    assert ruts.utils.get_tree(parse_document("")).words == ()
    with pytest.raises(SourceTypeError, match=r"parse_document$"):
        ruts.utils.get_tree("Кот спит.")
    with pytest.raises(
        SourceError, match=r"^В источнике данных отсутствует разбор.*parse_document$"
    ):
        ruts.utils.get_tree(get_document("Кот спит."))


def test_parse_yo_pronoun():
    """У «её» без контекста - разборы притяжательного и личного местоимения"""
    assert [(a.lemma, a.pos) for a in _parse_all("Её")][:2] == [("её", "DET"), ("она", "PRON")]
    assert lemmatize("её", pos="PRON") == lemmatize("ее", pos="PRON") == "она"
    assert lemmatize("её", pos="DET") == "её"


@pytest.mark.parametrize(
    ("word", "lemma", "pos"),
    [
        ("нем", "он", "PRON"),
        ("Нем", "он", "PRON"),
        ("есть", "быть", "VERB"),
        ("ниже", "низкий", "ADJ"),
        ("Мартова", "мартов", "PROPN"),
        ("мартова", "мартовый", "ADJ"),
        ("Кринжово", "кринжовый", "ADJ"),
    ],
)
def test_parse_word(word, lemma, pos):
    """Первый разбор ruMorph: часть речи UD, регистр слова учитывается"""
    analysis = _parse_word(word)
    assert (analysis.lemma, analysis.pos) == (lemma, pos)


def test_parse_without_invisible_characters():
    """Слово с управляющим или служебным символом разбирается без него, пустая строка - X"""
    assert _parse_word("это\x7f").lemma == _parse_word("это\u200b").lemma == "это"
    assert _parse_word("").pos == _parse_word(" ").pos == "X"
    assert lemmatize("знаю\x7f", pos="VERB") == "знать"


def test_parse_word_cached():
    _parse_all.cache_clear()
    assert _parse_word("рублей").lemma == "рубль"
    assert _parse_word("рублей").pos == "NOUN"
    assert _parse_all.cache_info().hits == 1
    assert _parse_all.cache_info().misses == 1


def test_analyze_sentence():
    """Омоним разбирается по соседним словам, знаки препинания в вывод не входят"""
    pairs = _analyze_sentence("Мы стали ждать, а нож сделан из стали.")
    assert [word for word, _ in pairs] == [
        "Мы",
        "стали",
        "ждать",
        "а",
        "нож",
        "сделан",
        "из",
        "стали",
    ]
    assert [(pairs[1][1].lemma, pairs[1][1].pos), (pairs[-1][1].lemma, pairs[-1][1].pos)] == [
        ("стать", "VERB"),
        ("сталь", "NOUN"),
    ]
    # Токен без разборов модели (с ZWNJ внутри) разбирается, как в _parse_all
    word, analysis = _analyze_sentence("Большой до\u200cм.")[1]
    assert (word, analysis.lemma) == ("до\u200cм", "дом")


def test_analyze_text():
    text = "Мост сделан из стали.\n\nМы стали ждать, т.е. сидеть."
    pairs = _analyze_text(text)
    assert [word for word, _ in pairs] == list(WordsExtractor().extract(text))
    # Слова получают разборы в контексте в предложениях, где совпали со словами строки
    words = [(0, "Мост"), (5, "сделан"), (12, "из"), (15, "стали"), (23, "Мы"), (26, "ста")]
    found = _analyze_words(words, text)
    assert found[:4] == [analysis for _, analysis in pairs[:4]]
    assert found[4:] == [None] * 2


def test_analyze_sents_shared():
    """Классы статистик одного текста разбирают его один раз"""
    text = "Мост сделан из стали. Мы стали ждать."
    ruts.utils._cached_sents.cache_clear()
    MorphStats(text).get_stats()
    CohesionStats(text).get_stats()
    assert ruts.utils._cached_sents.cache_info().misses == 1
    assert ruts.utils._cached_sents.cache_info().hits == 1


@pytest.mark.parametrize(
    ("lemma", "expected"),
    [
        ("повышение", True),
        ("Участие", True),
        ("реализация", True),
        ("производство", True),
        ("руководство", True),
        ("содействие", True),
        ("житьё", True),
        ("здание", False),
        ("Платье", False),
        ("варенье", False),
        ("станция", False),
        ("качество", False),
        ("правительство", False),
        ("кот", False),
        ("проверка", False),
        ("ние", True),
        ("", False),
    ],
)
def test_is_verbal_noun(lemma, expected):
    assert is_verbal_noun(lemma) is expected


def test_normalize_yo():
    assert normalize_yo("Учёт") == "учет"
    assert normalize_yo("путем") == "путем"


def test_find_phrases():
    words = ["В", "целях", "повышения", "в", "связи", "с", "этим", "путём", "проверки", "в"]
    phrases = ["в целях", "в связи с", "путем", "в связи", "в"]
    assert find_phrases(words, phrases) == [(0, 2), (3, 6), (7, 8), (9, 10)]
    assert find_phrases(words, []) == []
    assert find_phrases(words, ["", "  "]) == []
    assert find_phrases(["кот", "дом"], ["дом", ""]) == [(1, 2)]
    assert find_phrases([], phrases) == []
    assert find_phrases(["связи", "с"], ["в связи с"]) == []
    assert find_phrases(["в", "связи"], ["в связи с", "в"]) == [(0, 1)]


def test_iter_text_words():
    assert list(iter_text_words("Во-первых, кот - т.е. «зверь»!")) == [
        (0, 9, "Во-первых"),
        (11, 14, "кот"),
        (17, 19, "т"),
        (19, 21, "е."),
        (23, 28, "зверь"),
    ]
    assert list(iter_text_words("")) == []


def test_iter_text_sents_blank_lines():
    """Пустая строка завершает предложение, позиции - по исходной строке со знаками"""
    text = "Итоги без точки\n \n\nВсё на ме\u0301сте. Идём дальше\n\n***\n\n"
    sents = list(iter_text_sents(text))
    assert [sent for _, _, sent in sents] == [
        "Итоги без точки",
        "Всё на ме\u0301сте.",
        "Идём дальше",
        "***",
    ]
    assert all(text[start:stop] == sent for start, stop, sent in sents)
    assert list(iter_text_sents(" \n\n ")) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("-Нет -сказал он.", ["-", "Нет", "-", "сказал", "он", "."]),
        ("он —сказал", ["он", "—", "сказал"]),
        ("смеяться—говорил он—над", ["смеяться", "—", "говорил", "он", "—", "над"]),
        ("Нет- сказал", ["Нет", "-", "сказал"]),
        ("--Нет --сказал", ["--", "Нет", "--", "сказал"]),
        ("во-первых кто-то рок-н-ролл", ["во-первых", "кто-то", "рок-н-ролл"]),
        ("-5 1990—1995", ["-", "5", "1990", "—", "1995"]),
        ("Г—в и N—ский", ["Г", "—", "в", "и", "N", "—", "ский"]),
        ("Нет-сказал", ["Нет-сказал"]),
        ("Он сказа\u0301л—и ушёл", ["Он", "сказал", "—", "и", "ушёл"]),
        ("Да\u0301- сказал", ["Да", "-", "сказал"]),
        (
            unicodedata.normalize("NFD", "мой—её"),
            ["мой", "—", "её"],
        ),
    ],
)
def test_iter_tokens(text, expected):
    tokens = list(iter_tokens(text))
    assert [token for _, _, token in tokens] == expected
    assert all(strip_marks(text[start:stop]) == token for start, stop, token in tokens)


def test_iter_text_words_dialogue():
    assert list(iter_text_words("он —сказал")) == [(0, 2, "он"), (4, 10, "сказал")]


def test_abbreviation_with_period():
    """Сокращение с точкой (токен UD) - та же лемма, что без нее; незнакомое - по похожему"""
    assert _parse_word("т.").lemma == _parse_word("т").lemma == "то"
    assert _parse_word("тов.").lemma == "товарищ"
    assert lemmatize("руб.", pos="NOUN") == lemmatize("руб", pos="NOUN") == "рубль"


def test_lone_surrogate():
    """Одиночный суррогат (из JSON) не мешает сегментации, позиции - по исходной строке"""
    text = "Привет \ud83d мир. Ещё."
    assert [word for *_, word in iter_tokens(text)] == ["Привет", "\ud83d", "мир", ".", "Ещё", "."]
    assert list(iter_text_sents(text)) == [(0, 13, "Привет \ud83d мир."), (14, 18, "Ещё.")]


def test_lone_surrogate_not_a_word():
    """Одиночный суррогат - не слово статистик ни в строке, ни в разобранном документе"""
    text = "Привет \ud83d мир. Ещё."
    words = ("Привет", "мир", "Ещё")
    parsed = parse_document(text)
    assert document_words(get_document(text)) == document_words(parsed) == words
    assert BasicStats(text).n_words == BasicStats(parsed).n_words == 3
    assert WordsExtractor().extract(text) == words
    assert [word for *_, word in iter_text_words(text)] == list(words)
    for cls in (DiversityStats, PhonStats, StyleStats):
        assert len(cls(text).words) == len(cls(parsed).words) == 3


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Моро\u0301з и со\u00adлнце", "Мороз и солнце"),
        ("чуде\u0300сный, ѐлка, Ѝгорь", "чудесный, елка, Игорь"),
        ("ёлка и йод", "ёлка и йод"),
        ("Е\u0308\u0301лка и\u0306од", "Ёлка йод"),
        ("Ó\u00adблако, Ниже\u0301", "Облако, Ниже"),
        ("Он сказа\u0301л: où, Café", "Он сказал: où, Café"),
        ("чтó, Домá, бóльшую; ó!", "что, Дома, большую; ó!"),
        ("г\u0301ород", "город"),
    ],
)
def test_strip_marks(text, expected):
    assert strip_marks(text) == expected


def test_iter_tokens_soft_hyphen():
    """Токен из одного мягкого переноса - не токен"""
    assert [token for _, _, token in iter_tokens("кот \u00ad спит")] == ["кот", "спит"]


def test_marks_in_parse_and_folding():
    """Знаки ударения не мешают разбору и сравнению слов"""
    assert _parse_word("Моро\u0301з").lemma == "мороз"
    assert lemmatize("сказа\u0301л", pos="VERB") == "сказать"
    assert normalize_yo("Ёлка\u0301") == "елка"
    assert find_phrases(["в", "свя\u0301зи", "с"], ["в связи с"]) == [(0, 3)]


@pytest.mark.parametrize(
    "func",
    [
        strip_marks,
        iter_text_words,
        iter_text_sents,
        ruts.verse_stats.split_stanzas,
        ruts.verse_stats.accentuate,
    ],
)
@pytest.mark.parametrize("value", [None, 5, ["текст"]])
def test_text_must_be_a_string(func, value):
    with pytest.raises(SourceTypeError, match=r"^Ожидается строка текста, а не "):
        func(value)


def test_get_document():
    """Документ строки - anySeg, Document - как есть"""
    document = get_document("Цена - 5 руб. Хватит?\n\nДа")
    assert [token.text for token in document.tokens] == [
        "Цена",
        "-",
        "5",
        "руб",
        ".",
        "Хватит",
        "?",
        "Да",
    ]
    assert [sentence.text for sentence in document.sentences] == ["Цена - 5 руб.", "Хватит?", "Да"]
    assert get_document(document) is document
    with pytest.raises(SourceTypeError, match=r"^Источник данных не может быть типа int$"):
        get_document(5)


def test_parse_document():
    """Строка и документ без разбора получают разметку ruMorph и дерево ruSyntax; документ
    с разбором - как есть, документ без него не меняется"""
    text = "Нож из стали. Мы стали друзьями."
    parsed = parse_document(text)
    assert [(word.form, word.upos, word.lemma) for word in parsed.words][2:3] == [
        ("стали", "NOUN", "сталь")
    ]
    assert all(word.head is not None and word.deprel for word in parsed.words)
    assert parse_document(parsed) is parsed
    plain = get_document(text)
    copy = parse_document(plain)
    assert copy is not plain and parse_document(plain) is copy
    assert [word.head for word in plain.words] == [None] * len(plain.words)
    assert [(w.form, w.head, w.deprel) for w in copy.words] == [
        (w.form, w.head, w.deprel) for w in parsed.words
    ]
    assert [s.text for s in copy.sentences] == [s.text for s in plain.sentences]
    with pytest.raises(SourceTypeError, match=r"^Источник данных не может быть типа int$"):
        parse_document(5)


def test_parse_document_keeps_the_words_of_a_token():
    """Копия документа без разбора делит токены на слова, как документ: русский сегментатор
    токен не делит, а документ из своих токенов может"""
    document = Document.from_tokens(
        "Скажи-ка, дядя.", [0, 8, 10, 14], [8, 9, 14, 15], words={0: ["Скажи", "-ка"]}
    )
    copy = parse_document(document)
    assert [word.form for word in copy.words] == ["Скажи", "-ка", ",", "дядя", "."]
    assert [len(token.words) for token in copy.tokens] == [2, 1, 1, 1]


@pytest.mark.parametrize(
    "text",
    [
        "Наконец щенок утомился и охрип. Однако вы сегодня какой-то злой.",
        "Мы долго ждали, и наконец поезд пришёл. Поезд был длинный.",
        "Дети кричат — есть просят.",
    ],
)
def test_parse_document_counts_as_text(text, tmp_path):
    """Классы на документе parse_document считают, как на строке: пометы ruMorph (вводное
    «наконец», переходность) берутся из разбора в контексте, а не из словаря"""
    write_dict(tmp_path)
    freq_dict = FreqDict(data_dir=tmp_path)
    parsed = parse_document(text)
    for cls in (CohesionStats, MorphStats, StyleStats):
        assert repr(cls(parsed).get_stats()) == repr(cls(text).get_stats()), cls.__name__
    lexical = [LexicalStats(source, freq_dict=freq_dict).get_stats() for source in (parsed, text)]
    assert repr(lexical[0]) == repr(lexical[1])


def test_parse_document_without_stress_marks():
    """ruSyntax разбирает слова без знаков ударения и в NFC, как ruMorph"""
    text = "Мой дядя самых честных правил, когда не в шутку занемог, он уважать себя заставил."
    plain = parse_document(text)
    for marked in (text.replace("дядя", "дя\u0301дя"), unicodedata.normalize("NFD", text)):
        assert [(w.head, w.deprel) for w in parse_document(marked).words] == [
            (w.head, w.deprel) for w in plain.words
        ]


def test_document_words():
    """Слова документа - токены с буквой или цифрой без знаков ударения и точки сокращения"""
    with pytest.raises(SourceTypeError, match=r"^Источник данных не может быть типа str$"):
        document_words("текст")
    text = "Ма\u0301ма, 5 руб. в день! — Да; т.е. и\u0306од №\u00a01"
    assert document_words(get_document(text)) == (
        "Мама",
        "5",
        "руб",
        "в",
        "день",
        "Да",
        "т",
        "е.",
        "йод",
        "1",
    )


def test_abbreviation_dot():
    """Сокращение с точкой внутри предложения и без нее в конце - одно слово, разбор по токену с точкой"""
    text = "Цена 5 руб. за кг, итого 10 руб."
    assert WordsExtractor().extract(text) == ("Цена", "5", "руб", "за", "кг", "итого", "10", "руб")
    assert [analysis.lemma for word, analysis in _analyze_text(text) if word == "руб"] == [
        "рубль"
    ] * 2
    assert [word for _, _, word in iter_tokens(text)][2] == "руб."
    assert (word_form("руб."), word_form("т.е."), word_form("...")) == ("руб", "т.е.", "...")
    # Без точки - другое слово: точка остается, разбор по слову тот же, что по токену
    assert [word_form(token) for token in ("им.", "в.", "с.", "А.")] == ["им.", "в.", "с.", "А."]
    text = "В XIX в. театр им. Пушкина стоял на берегу. Театр им. Горького построен в XX в."
    assert StyleStats(text).water == 0


def test_word_helpers_type_errors():
    """Не строка у помощников по слову и разбора в контексте - SourceTypeError ruTS"""
    for func, value in (
        (_parse_word, 1),
        (lemmatize, None),
        (_analyze_sentence, 1),
        (_analyze_sents, "Кот."),
        (_parse_all, ["кот"]),
        (lemmatize, ["кот"]),
        (normalize_yo, ["кот"]),
        (is_water_word, ["кот"]),
        (word_to_ud, ["кот"]),
        (_analyze_sents, [["Кот спит."]]),
    ):
        with pytest.raises(SourceTypeError):
            func(value)
    assert _analyze_sents(["Кот спит."]) == _analyze_sents(("Кот спит.",))


def test_word_analysis():
    """Разбор ruMorph слова разметки parse_document; у слова без леммы или с разметкой,
    которой нет среди разборов, - None"""
    words = get_tree(parse_document("Нож из стали.")).words
    analysis = word_analysis(words[2])
    assert (analysis.lemma, analysis.pos) == ("сталь", "NOUN")
    assert word_analysis(get_tree(get_document("сталь")).words[0]) is None
    foreign = Document.from_tokens("сталь", [0], [5])
    foreign.set_columns(lemma=["сталь"], upos=["ADV"])
    assert word_analysis(get_tree(foreign).words[0]) is None
