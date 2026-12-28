import pytest
from anyseg import Document
from anyts.visualizers.highlight import get_text_sents as count_sent_words, iter_doc_sents

from ruts import StyleStats, SyntaxStats
from ruts.constants import (
    HIGHLIGHT_DEFAULT_LAYERS,
    HIGHLIGHT_LAYER_ANNOTATIONS,
    HIGHLIGHT_LAYER_GROUPS,
    HIGHLIGHT_LAYERS_DESC,
)
from ruts.exceptions import SourceError, SourceTypeError
from ruts.utils import get_document, iter_text_sents, iter_text_words, parse_document
from ruts.visualizers import Highlight, HighlightedText, highlight
from ruts.visualizers.highlight import (
    SYNTAX_FINDERS,
    Sent,
    Word,
    calc_alliteration_runs,
    find_alliteration,
    find_cliches,
    find_complex_words,
    find_compound_prepositions,
    find_connector_highlights,
    find_long_sents,
    find_parentheticals,
    find_phrase_highlights,
    find_rare_words,
    find_split_predicate_highlights,
    find_stopwords,
    find_verbal_nouns,
    get_doc_words,
    get_stem,
    group_words_by_sents,
    plural,
)

text = "Чуть слышно, бесшумно шуршат камыши. Повышение эффективности использования ресурсов обсуждалось."
long_text = (
    "Тезаурусы - особый класс лексикографических ресурсов, для которых характерны следующие черты: "
    "полнота значений словарного состава языка или какого-либо его сегмента; "
    "тематический способ упорядочения значений слов. Ночь."
)

# Токен, пробел после, вершина (номер слова в предложении с 1, у корня 0), связь, UPOS, признаки
TOKENS = [
    ("Дом", False, 10, "nsubj:pass", "NOUN", "Case=Nom"),
    (",", True, 3, "punct", "PUNCT", ""),
    ("построенный", True, 1, "acl", "VERB", "VerbForm=Part|Voice=Pass"),
    ("рабочими", True, 3, "obl:agent", "NOUN", "Case=Ins"),
    ("в", True, 7, "case", "ADP", ""),
    ("прошлом", True, 7, "amod", "ADJ", "Case=Loc"),
    ("году", False, 3, "obl", "NOUN", "Case=Loc"),
    (",", True, 3, "punct", "PUNCT", ""),
    ("был", True, 10, "aux:pass", "AUX", "VerbForm=Fin"),
    ("продан", False, 0, "root", "VERB", "Variant=Short|VerbForm=Part|Voice=Pass"),
    (".", True, 10, "punct", "PUNCT", ""),
    ("Повышение", True, 5, "nsubj:pass", "NOUN", "Case=Nom"),
    ("эффективности", True, 1, "nmod", "NOUN", "Case=Gen"),
    ("использования", True, 2, "nmod", "NOUN", "Case=Gen"),
    ("ресурсов", True, 3, "nmod", "NOUN", "Case=Gen"),
    ("обсуждалось", False, 0, "root", "VERB", "VerbForm=Fin|Voice=Pass"),
    (",", True, 8, "punct", "PUNCT", ""),
    ("не", True, 8, "advmod", "PART", "Polarity=Neg"),
    ("выходя", True, 5, "advcl", "VERB", "VerbForm=Conv"),
    ("за", True, 10, "case", "ADP", ""),
    ("рамки", False, 8, "obl", "NOUN", "Case=Acc"),
    (".", False, 5, "punct", "PUNCT", ""),
]


def get_text_words(source):
    return [Word(start, end, word) for start, end, word in iter_text_words(source)]


def get_text_sents(source, words):
    return count_sent_words(iter_text_sents(source), words)


def build_document(tokens, sentence_starts=(0,)):
    """Документ с разметкой токенов, как в TOKENS"""
    words, spaces, heads, deps, pos, feats = map(list, zip(*tokens, strict=True))
    text, starts = "", []
    for word, space in zip(words, spaces, strict=True):
        starts.append(len(text))
        text += word + " " * space
    document = Document.from_tokens(
        text,
        starts,
        [start + len(word) for start, word in zip(starts, words, strict=True)],
        sentence_starts=list(sentence_starts),
    )
    document.set_columns(
        upos=pos, feats=[value or None for value in feats], head=heads, deprel=deps
    )
    return document


@pytest.fixture(scope="module")
def document():
    return build_document(TOKENS, [0, 11])


@pytest.fixture(scope="module")
def ht():
    return highlight(text, layers=["long_sents", "complex_words", "stopwords", "alliteration"])


def test_init_value_error():
    with pytest.raises(ValueError):
        highlight("+ _")
    with pytest.raises(ValueError):
        highlight(text, long_sent_word_factor=0)
    with pytest.raises(ValueError):
        highlight(text, complex_syl_factor=0)
    with pytest.raises(ValueError):
        highlight(text, alliteration_threshold=0)
    with pytest.raises(ValueError):
        highlight(text, alliteration_threshold=1.5)
    with pytest.raises(ValueError):
        highlight(text, alliteration_threshold="x")
    with pytest.raises(ValueError):
        highlight(text, layers=42)


@pytest.mark.parametrize("source", [666, ["a", "b"], {"a": "b"}])
def test_init_type_error(source):
    with pytest.raises(TypeError):
        highlight(source)


def test_init_string_lists():
    with pytest.raises(TypeError):
        highlight(text, stopwords="и на")
    with pytest.raises(TypeError):
        highlight(text, cliches="по вопросам")
    with pytest.raises(
        TypeError, match=r"^Параметр stopwords должен быть списком строк, а не int$"
    ):
        highlight(text, stopwords=["и", 1])
    with pytest.raises(TypeError, match=r"^Параметр cliches должен быть списком строк, а не int$"):
        highlight(text, cliches=[1])


@pytest.mark.parametrize(
    ("call", "match"),
    [
        (lambda: find_long_sents([], 0), r"^Количество слов в длинном предложении"),
        (lambda: find_complex_words([], 0), r"^Наименьшее число слогов сложного слова"),
        (
            lambda: calc_alliteration_runs(["кот"], threshold=2),
            r"^Порог аллитерации должен лежать",
        ),
        (lambda: find_alliteration([], threshold=0), r"^Порог аллитерации должен лежать"),
        (
            lambda: find_phrase_highlights([], 123, "cliches", "штамп"),
            r"^Параметр phrases должен быть списком строк, а не int$",
        ),
        (
            lambda: find_connector_highlights([], None, text=1),
            r"^Ожидается строка текста, а не int$",
        ),
    ],
)
def test_finder_messages_in_russian(call, match):
    with pytest.raises((TypeError, ValueError), match=match):
        call()


def test_layers_generator():
    # генератор слоев не исчерпывается при проверке: слой остается включенным
    ht = highlight(text, layers=(layer for layer in ["complex_words"]))
    assert ht.layers == ("complex_words",)
    assert ht.counts["complex_words"] > 0


def test_syntax_layer_generator_and_set():
    """Синтаксический слой генератором или множеством разбирает строку, как списком"""
    sample = "Дом, построенный рабочими, был продан."
    expected = highlight(sample, layers=["passive"]).counts
    assert expected["passive"] > 0
    assert highlight(sample, layers=(layer for layer in ["passive"])).counts == expected
    assert highlight(sample, layers={"passive"}).counts == expected


def test_word_layers_beside_syntax_layers():
    """Слои слов рядом с синтаксическими читают документ без разбора, как строку: вводное
    различается по контексту"""
    sample = "Наконец он пришёл. Он, наконец, пришёл, и решение было отложено."
    words = [layer for layer in HIGHLIGHT_LAYERS_DESC if layer not in HIGHLIGHT_LAYER_ANNOTATIONS]
    alone = highlight(sample, layers=words).highlights
    beside = highlight(sample, layers=[*words, "passive"]).highlights
    assert [h for h in beside if h.layer != "passive"] == list(alone)
    assert [sample[h.start : h.end] for h in alone if h.layer == "parentheticals"] == ["наконец"]


def test_highlight_returns_highlighted_text(ht):
    assert isinstance(ht, HighlightedText)
    assert ht.text == text
    assert all(isinstance(h, Highlight) for h in ht.highlights)


def test_layers_default_str():
    assert highlight(text).layers == HIGHLIGHT_DEFAULT_LAYERS
    assert highlight(text, layers="all").layers == tuple(HIGHLIGHT_LAYERS_DESC)


def test_layers_default_document(document):
    assert highlight(document).layers == HIGHLIGHT_DEFAULT_LAYERS
    assert highlight(document, layers="all").layers == tuple(HIGHLIGHT_LAYERS_DESC)


def test_layers_default_document_without_parse():
    """Документ без разбора разбирается для синтаксических слоев, предложения - как у строки"""
    document = get_document(long_text)
    assert highlight(document).layers == HIGHLIGHT_DEFAULT_LAYERS
    assert highlight(document).highlights == highlight(long_text).highlights


def test_layer_groups():
    grouped = [layer for group in HIGHLIGHT_LAYER_GROUPS.values() for layer in group]
    assert sorted(grouped) == sorted(HIGHLIGHT_LAYERS_DESC)
    assert len(grouped) == len(set(grouped)) == 15
    assert set(HIGHLIGHT_DEFAULT_LAYERS) < set(HIGHLIGHT_LAYERS_DESC)
    assert 5 <= len(HIGHLIGHT_DEFAULT_LAYERS) <= 6
    assert HIGHLIGHT_LAYER_GROUPS["Синтаксис"] == tuple(
        layer for layer in HIGHLIGHT_LAYERS_DESC if layer in HIGHLIGHT_LAYER_ANNOTATIONS
    )


def test_layers_selection(document):
    assert highlight(text, layers=["alliteration", "complex_words"]).layers == (
        "complex_words",
        "alliteration",
    )
    assert highlight(text, layers="stopwords").layers == ("stopwords",)
    assert highlight(document, layers=["passive"]).layers == ("passive",)


def test_layers_unknown():
    with pytest.raises(
        ValueError, match=r"^Неизвестный слой подсветки: typos\. Доступные слои: \("
    ):
        highlight(text, layers=["typos"])


def test_layers_unavailable():
    """Документ с вершинами без связей не разбирается заново, и слою связей нечего читать"""
    unlabeled = Document.from_tokens("Дом продан", [0, 4], [3, 10])
    unlabeled.set_columns(head=[2, 0])
    with pytest.raises(
        ValueError, match=r"^Слою passive нужен документ с аннотациями: разбор зависимостей$"
    ):
        highlight(unlabeled, layers=["passive"])


def test_params_checked_before_the_source():
    with pytest.raises(ValueError):
        highlight(123, long_sent_word_factor=0)
    with pytest.raises(ValueError):
        highlight(text, long_sent_word_factor=2.5)


def test_counts(ht):
    assert ht.counts == {
        "long_sents": 0,
        "complex_words": 4,
        "stopwords": 0,
        "alliteration": 1,
    }
    assert list(ht.counts) == list(ht.layers)


def test_counts_all_layers():
    assert highlight(text, layers="all").counts == {
        "long_sents": 0,
        "complex_words": 4,
        "rare_words": 2,
        "passive": 0,
        "participle_clauses": 0,
        "converb_clauses": 0,
        "genitive_chains": 1,
        "split_predicates": 0,
        "verbal_nouns": 2,
        "compound_prepositions": 0,
        "cliches": 0,
        "stopwords": 0,
        "parentheticals": 0,
        "connectors": 0,
        "alliteration": 1,
    }


def test_highlights_sorted(ht):
    positions = [(h.start, -h.end) for h in ht.highlights]
    assert positions == sorted(positions)


def test_get_text_words():
    words = get_text_words("Кое-как жили старик, со старухой.")
    assert [word.text for word in words] == ["Кое-как", "жили", "старик", "со", "старухой"]
    assert words[0].start == 0
    assert words[0].end == 7
    assert words[-1].end == 32


def test_get_text_sents():
    source = "Первое предложение.  Второе\nпредложение!\n\nТретье."
    words = get_text_words(source)
    sents = get_text_sents(source, words)
    assert [(s.start, s.end, s.n_words) for s in sents] == [(0, 19, 2), (21, 40, 2), (42, 49, 1)]


def test_group_words_by_sents():
    source = "Первое предложение.  Второе\nпредложение!\n\nТретье."
    words = get_text_words(source)
    groups = group_words_by_sents(words, get_text_sents(source, words))
    assert [[word.text for word in group] for group in groups] == [
        ["Первое", "предложение"],
        ["Второе", "предложение"],
        ["Третье"],
    ]
    assert group_words_by_sents(words, [Sent(21, 40, 2)]) == [words[2:4]]


def test_plural():
    assert plural(1, "слово", "слова", "слов") == "1 слово"
    assert plural(3, "слово", "слова", "слов") == "3 слова"
    assert plural(5, "слово", "слова", "слов") == "5 слов"
    assert plural(11, "слово", "слова", "слов") == "11 слов"
    assert plural(21, "слово", "слова", "слов") == "21 слово"
    assert plural(112, "слово", "слова", "слов") == "112 слов"


def test_long_sents_blank_lines():
    """Заголовок без точки не входит в длинное предложение после пустой строки"""
    text = "Заголовок без точки\n\n" + long_text
    (h,) = highlight(text, layers=["long_sents"]).highlights
    assert text[h.start : h.end] == long_text[: -len(" Ночь.")]


def test_long_sents():
    ht = highlight(long_text, layers=["long_sents"])
    assert ht.counts == {"long_sents": 1}
    (h,) = ht.highlights
    assert (h.start, h.end) == (0, len(long_text) - len(" Ночь."))
    assert h.note == "длинное предложение, 24 слова"
    assert highlight(long_text, layers=["long_sents"], long_sent_word_factor=25).highlights == ()
    assert highlight(long_text, layers=["long_sents"], long_sent_word_factor=1).counts == {
        "long_sents": 2
    }


def test_find_long_sents():
    sents = get_text_sents(text, get_text_words(text))
    assert find_long_sents(sents, 5) == [
        Highlight(0, 36, "long_sents", "длинное предложение, 5 слов"),
        Highlight(37, 96, "long_sents", "длинное предложение, 5 слов"),
    ]
    assert find_long_sents(sents, 6) == []


def test_complex_words(ht):
    complex_words = [h for h in ht.highlights if h.layer == "complex_words"]
    assert [text[h.start : h.end] for h in complex_words] == [
        "Повышение",
        "эффективности",
        "использования",
        "обсуждалось",
    ]
    assert complex_words[0].note == "сложное слово, 5 слогов"
    assert complex_words[2].note == "сложное слово, 6 слогов"
    assert highlight(text, layers=["complex_words"], complex_syl_factor=6).counts == {
        "complex_words": 1
    }


def test_find_complex_words():
    words = get_text_words("Ночь и электрификация")
    assert find_complex_words(words, 4) == [
        Highlight(7, 21, "complex_words", "сложное слово, 7 слогов")
    ]
    assert find_complex_words(words, 1) == [
        Highlight(0, 4, "complex_words", "сложное слово, 1 слог"),
        Highlight(5, 6, "complex_words", "сложное слово, 1 слог"),
        Highlight(7, 21, "complex_words", "сложное слово, 7 слогов"),
    ]


def test_stopwords():
    """Слой stopwords - слова «воды», как в водности StyleStats: предлоги - не вода"""
    source = "Он сказал, что не придёт в дом, и ушёл. Конечно, надо ждать."
    ht = highlight(source, layers=["stopwords"])
    assert [source[h.start : h.end] for h in ht.highlights] == ["Он", "что", "не", "и", "Конечно"]
    assert ht.highlights[0].note == "стоп-слово"
    assert 100 * ht.counts["stopwords"] / 12 == pytest.approx(StyleStats(source).water)


def test_style_layers_in_context():
    """«Вода» и вводные слова - по разбору в контексте, как в StyleStats"""
    source = "Правда, он пришёл. Это правда. Дом напротив школы."
    ht = highlight(source, layers=["stopwords", "parentheticals"])
    assert [(h.layer, source[h.start : h.end]) for h in ht.highlights] == [
        ("stopwords", "Правда"),
        ("parentheticals", "Правда"),
        ("stopwords", "он"),
        ("stopwords", "Это"),
    ]


def test_stopwords_list():
    source = "Он сказал, что не придёт, и ушёл."
    words = get_text_words(source)
    assert [source[h.start : h.end] for h in find_stopwords(words, stopwords=["ОН", "ушел"])] == [
        "Он",
        "ушёл",
    ]
    assert find_stopwords(words, stopwords=[]) == []
    assert [source[h.start : h.end] for h in find_stopwords(words)] == ["Он", "что", "не", "и"]


def test_alliteration(ht):
    (h,) = [h for h in ht.highlights if h.layer == "alliteration"]
    assert text[h.start : h.end] == "слышно, бесшумно шуршат камыши"
    assert h.note == "аллитерация на «ш»"


def test_alliteration_within_sentence():
    source = "Чуть слышно, бесшумно шуршат камыши. Шепчут они."
    ht = highlight(source, layers=["alliteration"])
    assert [source[h.start : h.end] for h in ht.highlights] == ["слышно, бесшумно шуршат камыши"]
    words = get_text_words(source)
    assert [source[h.start : h.end] for h in find_alliteration(words, sents=None)] == [
        "слышно, бесшумно шуршат камыши. Шепчут"
    ]


def test_alliteration_threshold():
    source = "Полночной порою в болотной глуши"
    assert highlight(source, layers=["alliteration"]).highlights == ()
    ht = highlight(source, layers=["alliteration"], alliteration_threshold=0.05)
    assert [(source[h.start : h.end], h.note) for h in ht.highlights] == [
        ("Полночной порою", "аллитерация на «п»"),
        ("болотной глуши", "аллитерация на «л»"),
    ]


def test_calc_alliteration_runs():
    assert calc_alliteration_runs(["Чуть", "слышно", "бесшумно", "шуршат", "камыши"]) == [
        (1, 5, "ш")
    ]
    assert calc_alliteration_runs(["Карл", "у", "Клары", "украл", "кораллы"]) == [(0, 5, "к")]
    assert calc_alliteration_runs(["лицом", "к", "лицу"]) == [(0, 3, "ц")]
    assert calc_alliteration_runs(["баба", "и", "била"]) == []
    assert calc_alliteration_runs(["баба", "и", "била"], threshold=0.01) == [(0, 3, "б")]
    assert calc_alliteration_runs(["в", "двенадцать", "миллиардов", "рублей", "в", "год"]) == []
    assert calc_alliteration_runs(["полнота", "значений", "словарного", "состава", "языка"]) == []
    assert calc_alliteration_runs(["Шла", "Саша", "по", "шоссе"]) == [(0, 4, "ш")]
    assert calc_alliteration_runs(["подготовленный", "рабочей", "группой"]) == []
    assert calc_alliteration_runs(["этих", "крупных"], threshold=0.05) == []
    assert calc_alliteration_runs(["своим", "целям", "и", "нуждам"], threshold=0.05) == []
    assert calc_alliteration_runs(["шуршат"]) == []
    assert calc_alliteration_runs([]) == []


def test_calc_alliteration_runs_several_consonants():
    runs = calc_alliteration_runs(["Карл", "у", "Клары", "украл", "кораллы"], threshold=0.01)
    assert runs == [(0, 5, "к"), (0, 5, "р")]


def test_get_stem():
    assert get_stem("крупных") == "крупны"
    assert get_stem("руках") == "рука"
    assert get_stem("камыши") == "камыш"
    assert get_stem("подготовленный") == "подготов"
    assert get_stem("шла") == "шла"
    assert get_stem("люди") == "люди"


def test_passive(document):
    ht = highlight(document, layers=["passive"])
    assert [(document.text[h.start : h.end], h.note) for h in ht.highlights] == [
        ("построенный", "пассив"),
        ("был продан", "пассив без агенса"),
        ("обсуждалось", "пассив без агенса"),
    ]


def test_passive_skips_punctuation():
    document = build_document(
        [
            ("Были", True, 3, "aux:pass", "AUX", "VerbForm=Fin"),
            ("-", True, 3, "punct", "VERB", "Voice=Pass"),
            (
                "отремонтированы",
                False,
                0,
                "root",
                "VERB",
                "Variant=Short|VerbForm=Part|Voice=Pass",
            ),
            (".", False, 3, "punct", "PUNCT", ""),
        ]
    )
    ht = highlight(document, layers=["passive"])
    assert [document.text[h.start : h.end] for h in ht.highlights] == ["Были - отремонтированы"]


def test_participle_clauses(document):
    ht = highlight(document, layers=["participle_clauses"])
    assert [(document.text[h.start : h.end], h.note) for h in ht.highlights] == [
        ("построенный рабочими в прошлом году", "причастный оборот, 5 слов")
    ]


def test_converb_clauses(document):
    ht = highlight(document, layers=["converb_clauses"])
    assert [(document.text[h.start : h.end], h.note) for h in ht.highlights] == [
        ("не выходя за рамки", "деепричастный оборот, 4 слова")
    ]


def test_genitive_chains(document):
    ht = highlight(document, layers=["genitive_chains"])
    assert [(document.text[h.start : h.end], h.note) for h in ht.highlights] == [
        ("Повышение эффективности использования ресурсов", "цепочка из 3 родительных")
    ]


@pytest.mark.parametrize(
    ("text", "fragments"),
    [
        (
            "Осуществление программы-минимум большевиков является декламацией.",
            ["Осуществление программы-минимум большевиков"],
        ),
        ("Это дело молодых социал-демократов.", []),
        ("Он занял кресло вице-губернатора области.", ["кресло вице-губернатора области"]),
    ],
)
def test_syntax_layers_of_hyphenated_words(text, fragments):
    # Слои считают слова, как SyntaxStats
    ss = SyntaxStats(text)
    ht = highlight(text, layers=["genitive_chains", "passive"])
    assert [text[h.start : h.end] for h in ht.highlights] == fragments
    assert ht.counts.get("genitive_chains", 0) == ss.n_genitive_chains
    assert ht.counts.get("passive", 0) == ss.n_passive


def test_genitive_chains_single_modifier():
    document = build_document(
        [
            ("дом", True, 0, "root", "NOUN", "Case=Nom"),
            ("отца", False, 1, "nmod", "NOUN", "Case=Gen"),
        ]
    )
    assert highlight(document, layers=["genitive_chains"]).highlights == ()


def test_document_long_sents(document):
    ht = highlight(document, layers=["long_sents"], long_sent_word_factor=8)
    assert [document.text[h.start : h.end] for h in ht.highlights] == [
        "Дом, построенный рабочими в прошлом году, был продан.",
        "Повышение эффективности использования ресурсов обсуждалось, не выходя за рамки.",
    ]
    assert ht.highlights[0].note == "длинное предложение, 8 слов"


def test_document_text_layers(document):
    ht = highlight(document, layers=["complex_words", "stopwords", "alliteration"])
    assert ht.counts == {"complex_words": 6, "stopwords": 1, "alliteration": 0}
    assert [document.text[h.start : h.end] for h in ht.highlights if h.layer == "stopwords"] == [
        "не"
    ]


def test_to_html(ht):
    html = ht.to_html()
    assert html.startswith('<div class="ruts-highlight"><style>')
    assert html.endswith("</div></div>")
    assert '<div class="ruts-highlight-legend">' in html
    assert '<span class="ruts-hl ruts-hl-complex_words">Сложные слова</span>' in html
    assert '<span class="ruts-highlight-count">4</span>' in html
    assert (
        '<span class="ruts-hl ruts-hl-alliteration" title="аллитерация на «ш»">'
        "слышно, бесшумно шуршат камыши</span>. "
        '<span class="ruts-hl ruts-hl-complex_words" title="сложное слово, 5 слогов">'
        "Повышение</span>"
    ) in html
    assert ht._repr_html_() == html
    assert repr(ht) == f"HighlightedText(counts={ht.counts})"


def test_to_html_without_legend_and_css(ht):
    html = ht.to_html(legend=False, css=False)
    assert "<style>" not in html
    assert "ruts-highlight-legend" not in html
    assert html.startswith('<div class="ruts-highlight"><div class="ruts-highlight-text">Чуть ')


def test_to_html_escaping():
    source = "Дом <b>продан</b> & куплен.\nНочь."
    html = highlight(source, layers=["stopwords"]).to_html(legend=False, css=False)
    assert "<b>" not in html
    assert "&lt;b&gt;продан&lt;/b&gt; &amp; куплен.&#10;Ночь." in html
    assert "\n" not in html


def test_to_html_title_escaping():
    source = 'Он сказал "да".'
    html = highlight(source, layers=["stopwords"]).to_html(legend=False, css=False)
    assert 'title="стоп-слово">Он</span>' in html
    assert (
        'сказал &quot;<span class="ruts-hl ruts-hl-stopwords" title="стоп-слово">да</span>&quot;.'
        in html
    )


def test_to_html_nested_classes(document):
    html = highlight(document, layers="all").to_html(legend=False, css=False)
    assert (
        '<span class="ruts-hl ruts-hl-complex_words ruts-hl-passive ruts-hl-participle_clauses" '
        'title="сложное слово, 4 слога; пассив; причастный оборот, 5 слов">построенный</span>'
    ) in html
    assert (
        '<span class="ruts-hl ruts-hl-participle_clauses" title="причастный оборот, 5 слов"> '
        "</span>"
    ) in html


def test_parsed_text():
    source = "Дом, построенный рабочими, был продан.\n\nЧуть слышно, бесшумно шуршат камыши."
    ht = highlight(source, layers="all", long_sent_word_factor=5)
    assert ht.layers == tuple(HIGHLIGHT_LAYERS_DESC)
    assert [source[h.start : h.end] for h in ht.highlights if h.layer == "long_sents"] == [
        "Дом, построенный рабочими, был продан.",
        "Чуть слышно, бесшумно шуршат камыши.",
    ]
    assert ht.counts["passive"] == 2
    assert ht.counts["participle_clauses"] == 1
    assert "слышно, бесшумно шуршат камыши" in [
        source[h.start : h.end] for h in ht.highlights if h.layer == "alliteration"
    ]
    assert "&#10;&#10;" in ht.to_html()
    parsed = highlight(parse_document(source), layers="all", long_sent_word_factor=5)
    assert parsed.highlights == ht.highlights


officialese_text = (
    "Во-первых, в целях повышения качества комиссия осуществляет плановую проверку. "
    "Однако, как правило, на сегодняшний день фелинолог, т.е. специалист по кошкам, не привлекается."
)


def fragments(source, layer, **kwargs):
    ht = highlight(source, layers=[layer], **kwargs)
    text = ht.text
    return [(text[h.start : h.end], h.note) for h in ht.highlights]


def test_rare_words():
    # «привлекается» - страдательная форма «привлекать» (лемма SynTagRus), а не «привлекаться»
    assert fragments(officialese_text, "rare_words") == [
        ("фелинолог", "редкое слово: вне топ-10000"),
    ]
    # Как в доле класса: латиница редкая, число и дефисное слово из частых частей - нет
    assert fragments("USA 2020 и т.е. кот", "rare_words") == [
        ("USA", "редкое слово: вне топ-10000")
    ]
    assert fragments("Что-то случилось из-за кого-нибудь", "rare_words") == []
    # Лемма в контексте: вне контекста «скользко» - наречие вне топа
    assert fragments("На улице было скользко.", "rare_words") == []
    assert find_rare_words(get_text_words("Фелинолог")) == [
        Highlight(0, 9, "rare_words", "редкое слово: вне топ-10000")
    ]


def test_verbal_nouns():
    assert fragments(officialese_text, "verbal_nouns") == [
        ("повышения", "отглагольное существительное")
    ]
    assert find_verbal_nouns(get_text_words("решение")) == [
        Highlight(0, 7, "verbal_nouns", "отглагольное существительное")
    ]
    assert find_verbal_nouns(get_text_words("качество кот")) == []


def test_compound_prepositions():
    assert fragments(officialese_text, "compound_prepositions") == [
        ("в целях", "производный предлог: «в целях»")
    ]
    words = get_text_words("Путём проверки и за счёт этого")
    assert [h.start for h in find_compound_prepositions(words)] == [0, 17]
    assert [h.note for h in find_compound_prepositions(words)] == [
        "производный предлог: «путем»",
        "производный предлог: «за счет»",
    ]


def test_cliches():
    assert fragments(officialese_text, "cliches") == [
        ("на сегодняшний день", "штамп: «на сегодняшний день»")
    ]
    assert fragments(officialese_text, "cliches", cliches=["как правило"]) == [
        ("как правило", "штамп: «как правило»")
    ]
    assert fragments(officialese_text, "cliches", cliches=[]) == []
    assert find_cliches(get_text_words("имеет место быть"), cliches=None) == [
        Highlight(0, 16, "cliches", "штамп: «иметь место быть»")
    ]
    # Штамп в своем контексте, как в StyleStats: «жил в свете» и «стояли на местах» - не штампы
    sample = (
        "В свете решений съезда работа пошла. Она блистала в свете. Мужа её знали все. "
        "Работники на местах. Решение приняли. На местах его ждут. Все стояли на местах."
    )
    words = get_text_words(sample)
    found = find_cliches(words, cliches=None, sents=get_text_sents(sample, words))
    assert [sample[h.start : h.end] for h in found] == ["В свете", "на местах", "На местах"]


def test_parentheticals():
    assert fragments(officialese_text, "parentheticals") == [
        ("Во-первых", "вводное слово"),
        ("Однако", "вводное слово"),
        ("как правило", "вводный оборот: «как правило»"),
    ]
    words = get_text_words("Конечно, таким образом, кот")
    assert [h.note for h in find_parentheticals(words)] == [
        "вводное слово",
        "вводный оборот: «таким образом»",
    ]
    # Необособленный оборот - не вводный, как в StyleStats
    assert fragments("Партия в целом поддержала решение.", "parentheticals") == []


def test_connectors():
    assert fragments(officialese_text, "connectors") == [
        ("Во-первых", "коннектор «во-первых»: аддитивные, первичные"),
        ("в целях", "коннектор «в целях»: причинные, вторичные"),
        ("Однако", "коннектор «однако»: противительные, первичные"),
        ("т.е.", "коннектор «т.е.»: переформулирующие, первичные"),
    ]
    source = "Он ушёл, потому. Что делать"
    words = get_text_words(source)
    sents = get_text_sents(source, words)
    assert find_connector_highlights(words, sents) == [
        Highlight(9, 15, "connectors", "коннектор «потому»: причинные, первичные")
    ]
    assert [h.note for h in find_connector_highlights(words, None)] == [
        "коннектор «потому что»: причинные, первичные"
    ]
    assert [h.note for h in find_connector_highlights(get_text_words("и всё же"), None)] == [
        "коннектор «и всё же»: уступительные, первичные"
    ]


@pytest.mark.parametrize("source", ["Он пришел раз, а потом ушел.", "Раз так, уходи."])
def test_connectors_with_other_layers(source):
    """Разбор для синтаксических слоев не меняет коннекторы строки"""
    alone = highlight(source, layers="connectors").highlights
    found = highlight(source, layers="all").highlights
    assert [h for h in found if h.layer == "connectors"] == list(alone)


def test_parse_of_subclass():
    """Подкласс со своим parse: слова и разборы - по его документу"""

    class Own(HighlightedText):
        def parse(self, source):
            return get_document(source)

    class OwnWords(Own):
        def doc_words(self, document):
            return get_doc_words(document)

    source = "Он устал, поэтому ушел."
    layers = ["connectors", "stopwords", "complex_words"]
    expected = highlight(source, layers=layers)
    assert expected.counts["connectors"] == 1
    assert Own(source, layers=layers).highlights == expected.highlights
    assert OwnWords(source, layers=layers).highlights == expected.highlights


def test_connectors_pos():
    source = "Раз он пришёл, значит, всё хорошо. В тот раз это значит много."
    assert [h.note for h in highlight(source, layers="connectors").highlights] == [
        "коннектор «раз»: условные, первичные",
        "коннектор «значит»: причинные, первичные",
    ]
    document = parse_document(source)
    words = get_doc_words(document)
    assert words[:2] == [Word(0, 3, "Раз", "SCONJ", "раз"), Word(4, 6, "он", "PRON", "он")]
    assert [word.pos for word in get_doc_words(get_document(source))] == [None] * 12
    assert [h.note for h in highlight(document, layers="connectors").highlights] == [
        "коннектор «раз»: условные, первичные",
        "коннектор «значит»: причинные, первичные",
    ]
    words = [
        Word(0, 3, "Раз", "NOUN"),
        Word(4, 10, "значит", "VERB"),
        Word(11, 16, "ждать", "VERB"),
    ]
    assert find_connector_highlights(words, None) == []
    words = [Word(0, 3, "Раз", "SCONJ"), Word(4, 10, "значит"), Word(11, 14, "кот")]
    assert [h.note for h in find_connector_highlights(words, None)] == [
        "коннектор «раз»: условные, первичные",
        "коннектор «значит»: причинные, первичные",
    ]


def test_split_predicates():
    expected = [
        ("осуществляет плановую проверку", "расщепленное сказуемое: осуществлять проверка")
    ]
    assert fragments(officialese_text, "split_predicates") == expected
    assert fragments(parse_document(officialese_text), "split_predicates") == expected
    assert find_split_predicate_highlights(parse_document("Кот спит.")) == []


@pytest.mark.parametrize("finder", SYNTAX_FINDERS.values(), ids=SYNTAX_FINDERS.keys())
def test_syntax_finders_without_a_parse(finder):
    """Синтаксический поисковик просит разбор у документа одного сегментатора, как сказано
    в его докстринге"""
    with pytest.raises(SourceError, match=r"parse_document$"):
        finder(get_document("Дом был построен."))
    with pytest.raises(SourceTypeError, match=r"parse_document$"):
        finder("Дом был построен.")
    assert "SourceError: Если в документе нет разбора зависимостей" in finder.__doc__


def test_new_layers_document_matches_text():
    for source in (get_document(officialese_text), parse_document(officialese_text)):
        for layer in (
            "rare_words",
            "verbal_nouns",
            "compound_prepositions",
            "cliches",
            "parentheticals",
            "connectors",
        ):
            assert fragments(source, layer) == fragments(officialese_text, layer)


def test_hyphenated_words_document():
    source = "Во-первых, кот спит. По-видимому, он устал. Конечно, это так."
    expected = ["Во-первых", "По-видимому", "Конечно"]
    assert [f for f, _ in fragments(source, "parentheticals")] == expected
    for document in (get_document(source), parse_document(source)):
        assert [f for f, _ in fragments(document, "parentheticals")] == expected
        assert "Во" not in [f for f, _ in fragments(document, "stopwords")]
        assert [
            sent.n_words
            for sent in count_sent_words(iter_doc_sents(document), get_doc_words(document))
        ] == [3, 3, 3]


def test_alliteration_runs_skip_stopwords():
    assert calc_alliteration_runs(["пустая", "который", "площадь"], threshold=1.0) == [(0, 3, "п")]
    assert calc_alliteration_runs(["что", "это", "тот"], threshold=1.0) == []


def test_byte_order_mark_document():
    """BOM перед первым словом не входит во фрагмент ни у строки, ни у документа"""
    text = "﻿Осуществляет проверку."
    for source in (text, get_document(text)):
        words = highlight(source, layers=["complex_words"]).highlights
        assert words and words[0].start == 1
    assert get_doc_words(get_document(text))[0].start == 1


@pytest.mark.parametrize(
    ("call", "error"),
    [
        (lambda: find_long_sents([Sent(0, 3, 1)], 0), ValueError),
        (lambda: find_complex_words([Word(0, 3, "кот", None)], 0), ValueError),
        (lambda: calc_alliteration_runs(["кот"], threshold=0), ValueError),
        (lambda: find_alliteration([Word(0, 3, "кот", None)], threshold=1.5), ValueError),
        (lambda: calc_alliteration_runs("кот"), TypeError),
    ],
)
def test_errors_of_the_finders(call, error):
    with pytest.raises(error):
        call()


def test_connectors_without_sentence_bounds():
    """Пустой список предложений - поиск по всему тексту, как без границ"""
    words = [Word(0, 6, "однако", None)]
    assert find_connector_highlights(words, []) == find_connector_highlights(words, None)
    assert len(find_connector_highlights(words, [])) == 1
