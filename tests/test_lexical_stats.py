import re
from math import isnan, log2, log10

import pytest
from anyseg import Document

from ruts import LexicalStats, WordsExtractor
from ruts.constants import LEXICAL_STATS_DESC
from ruts.datasets import FreqDict
from ruts.datasets.freq2011 import Entry
from ruts.exceptions import ParameterError
from ruts.lexical_stats import (
    FREQUENCY_BANDS,
    calc_surprisal,
    dictionary_lemma,
    get_rank,
    is_number,
    load_top_lemmas,
)
from ruts.utils import get_document, parse_document, parse_word
from tests.datasets.test_freq2011 import write_dict

text = "Кот сидел на окне и смотрел на птиц"
# леммы: кот, сидеть, на, окно, и, смотреть, на, птица; знаменательные: кот, сидеть, окно, смотреть, птица
IPM = {"кот": 40.3, "сидеть": 200.0, "на": 30000.0, "окно": 100.0, "и": 35000.0, "птица": 50.0}
RANGE = {"кот": 98, "сидеть": 100, "на": 100, "окно": 90, "и": 100, "птица": 80}
DISPERSION = {"кот": 90, "сидеть": 95, "на": 98, "окно": 80, "и": 98, "птица": 70}
FOUND = ["кот", "сидеть", "на", "окно", "и", "на", "птица"]
CONTENT_FOUND = ["кот", "сидеть", "окно", "птица"]


@pytest.fixture(scope="module")
def freq_dict(tmp_path_factory):
    path = tmp_path_factory.mktemp("dicts")
    write_dict(path)
    return FreqDict(data_dir=path)


@pytest.fixture(scope="module")
def ls(freq_dict):
    return LexicalStats(text, freq_dict=freq_dict)


def test_init_value_error(freq_dict):
    with pytest.raises(ValueError):
        LexicalStats("+ _", freq_dict=freq_dict)


@pytest.mark.parametrize("source", [666, ["a", "b"], {"a": "b"}])
def test_init_type_error(source, freq_dict):
    with pytest.raises(TypeError):
        LexicalStats(source, freq_dict=freq_dict)


def test_words_and_lemmas(ls):
    assert ls.n_words == 8
    assert ls.lemmas == ("кот", "сидеть", "на", "окно", "и", "смотреть", "на", "птица")
    assert ls.n_content_words == 5
    assert ls.lexical_density == pytest.approx(5 / 8)
    assert ls.ranks == (2009, 204, 4, 424, 1, 153, 4, 1307)


def test_frequency(ls):
    assert ls.n_found == 7
    assert ls.coverage == pytest.approx(7 / 8)
    assert ls.mean_ipm == pytest.approx(sum(IPM[lemma] for lemma in FOUND) / 7)
    assert ls.mean_ipm_content == pytest.approx(sum(IPM[lemma] for lemma in CONTENT_FOUND) / 4)
    assert ls.mean_log_ipm == pytest.approx(sum(log10(IPM[lemma]) for lemma in FOUND) / 7)
    assert ls.mean_log_ipm_content == pytest.approx(
        sum(log10(IPM[lemma]) for lemma in CONTENT_FOUND) / 4
    )
    assert ls.mean_range == pytest.approx(sum(RANGE[lemma] for lemma in FOUND) / 7)
    assert ls.mean_dispersion == pytest.approx(sum(DISPERSION[lemma] for lemma in FOUND) / 7)


def test_surprisal(ls, freq_dict):
    floor = freq_dict.min_ipm
    expected = sum(-log2(IPM.get(lemma, floor) / 1_000_000) for lemma in ls.lemmas) / 8
    assert ls.surprisal == pytest.approx(expected)
    assert ls.perplexity == pytest.approx(2**expected)
    assert calc_surprisal(["кот"], freq_dict) == pytest.approx(-log2(40.3 / 1_000_000))
    assert calc_surprisal(["собака"], freq_dict) == pytest.approx(-log2(floor / 1_000_000))
    assert isnan(calc_surprisal([], freq_dict))


def test_bands(ls):
    assert ls.p_top1000 == pytest.approx(6 / 8)
    assert ls.p_top2000 == pytest.approx(7 / 8)
    assert ls.p_top5000 == 1
    assert ls.p_top10000 == 1
    assert ls.p_beyond_top10000 == 0
    assert ls.band_coverage() == {
        1000: pytest.approx(6 / 8),
        2000: pytest.approx(7 / 8),
        5000: 1,
        10000: 1,
    }
    assert ls.band_coverage(unique=True) == {
        1000: pytest.approx(5 / 7),
        2000: pytest.approx(6 / 7),
        5000: 1,
        10000: 1,
    }
    assert ls.band_coverage(bands=(100, 500)) == {
        100: pytest.approx(3 / 8),
        500: pytest.approx(6 / 8),
    }


@pytest.mark.parametrize(
    "bands", [(0,), (-5, 1000), (1000, 20000), 1000, "1000", ["1000"], [True]]
)
def test_band_coverage_bounds(ls, bands):
    with pytest.raises(ParameterError):
        ls.band_coverage(bands=bands)


def test_band_coverage_iterator(ls):
    assert ls.band_coverage(bands=iter([100, 500])) == ls.band_coverage(bands=(100, 500))


def test_rare_words(freq_dict):
    ls = LexicalStats("Фелинолог пребывал на подоконнике", freq_dict=freq_dict)
    assert ls.coverage == pytest.approx(1 / 4)
    assert ls.ranks[0] is None
    assert ls.p_top1000 == pytest.approx(1 / 4)
    assert ls.p_top10000 == pytest.approx(3 / 4)
    assert ls.p_beyond_top10000 == pytest.approx(1 / 4)
    assert isnan(ls.mean_ipm_content)
    assert ls.surprisal > LexicalStats(text, freq_dict=freq_dict).surprisal


def test_numbers(freq_dict):
    ls = LexicalStats("В 2020 году 5 котов и 3-й кот", freq_dict=freq_dict)
    assert ls.words == ("В", "году", "котов", "и", "кот")
    assert ls.n_words == 5
    assert ls.coverage == pytest.approx(3 / 5)
    document = get_document("В 2020 году 5 котов и 3-й кот")
    assert LexicalStats(document, freq_dict=freq_dict).words == ls.words
    with pytest.raises(ValueError):
        LexicalStats("2020 5.5 3-й", freq_dict=freq_dict)
    assert is_number("2020") and is_number("5,5") and is_number("3-й")
    assert not is_number("кот") and not is_number("5-миллионный")


def test_byte_order_mark(freq_dict):
    """BOM перед числом в начале текста не делает его словом ни у строки, ни у документа"""
    text = "\ufeff2020 год был трудным"
    words = LexicalStats(text, freq_dict=freq_dict).words
    assert words == ("год", "был", "трудным")
    assert LexicalStats(get_document(text), freq_dict=freq_dict).words == words


def test_without_dict(tmp_path):
    ls = LexicalStats(text, freq_dict=FreqDict(data_dir=tmp_path))
    assert ls.p_top1000 == pytest.approx(6 / 8)
    assert ls.lexical_density == pytest.approx(5 / 8)
    with pytest.raises(OSError):
        _ = ls.mean_ipm
    with pytest.raises(OSError):
        ls.get_stats()


def test_init_document(ls, freq_dict):
    doc_ls = LexicalStats(get_document(text), freq_dict=freq_dict)
    assert doc_ls.lemmas == ls.lemmas
    assert doc_ls.get_stats() == ls.get_stats()
    # Предложение с «т.е.» одним токеном разбирается по слову, соседнее - в контексте
    source = "Нож из стали, т.е. из металла. Мост сделан из стали."
    spans = [match.span() for match in re.finditer(r"т\.е\.|\w+|[^\w\s]", source)]
    starts, ends = zip(*spans, strict=True)
    document = Document.from_tokens(source, starts, ends, sentence_starts=[0, 8])
    lemmas = LexicalStats(document, freq_dict=freq_dict).lemmas
    assert (lemmas[2], lemmas[-1]) == ("стать", "сталь")


def test_init_document_annotated(freq_dict):
    source = "Нож сделан из стали. Мы стали ждать."
    ls = LexicalStats(parse_document(source), freq_dict=freq_dict)
    assert ls.lemmas == ("нож", "сделать", "из", "сталь", "мы", "стать", "ждать")
    assert ls.n_content_words == 5
    # Строка разбирается в контексте, как документ
    assert LexicalStats(source, freq_dict=freq_dict).lemmas[3] == "сталь"


def test_init_extractor(freq_dict):
    ls = LexicalStats(
        text, words_extractor=WordsExtractor(stopwords=["и", "на"]), freq_dict=freq_dict
    )
    assert ls.n_words == 5
    assert ls.p_top1000 == pytest.approx(3 / 5)


def test_top_lemmas():
    ranks = load_top_lemmas()
    assert 9900 < len(ranks) <= 10000
    assert ranks["и"] == 1
    assert ranks["в"] == 2
    assert get_rank("И") == 1
    assert get_rank("ещё") == get_rank("еще")
    assert get_rank("фелинолог") is None
    assert all(1 <= rank <= 10000 for rank in ranks.values())


def test_get_stats(ls):
    stats = ls.get_stats()
    assert list(stats) == list(LEXICAL_STATS_DESC)
    for key in LEXICAL_STATS_DESC:
        assert stats[key] == getattr(ls, key)
    for band in FREQUENCY_BANDS:
        assert f"p_top{band}" in stats


def test_print_stats(ls, capsys):
    ls.print_stats()
    captured = capsys.readouterr().out
    for value in LEXICAL_STATS_DESC.values():
        assert value in captured


def entries(**values):
    def entry(lemma, value):
        ipm, pos = value if isinstance(value, tuple) else (value, "s")
        return Entry(lemma, (pos,), ipm, 100, 90, 1000)

    return {lemma: entry(lemma, value) for lemma, value in values.items()}


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("людей", "человек"),
        ("шёл", "идти"),
        ("детьми", "ребенок"),
        ("написанный", "написать"),
        ("ночью", "ночь"),
        ("вечером", "вечер"),
        ("утром", "утро"),
        ("живи", "жить"),
    ],
)
def test_dictionary_lemma(word, expected):
    vocabulary = entries(
        человек=1000, идти=500, ребенок=300, написать=200, ночь=400, вечер=300, утро=200, жить=600
    )
    assert dictionary_lemma(word, parse_word(word).lemma, vocabulary) == expected


def test_dictionary_lemma_frequent():
    assert dictionary_lemma("часами", "часами", entries(часы=72.5, час=468.1)) == "час"
    assert dictionary_lemma("часами", "часами", entries(часы=468.1, час=72.5)) == "часы"


@pytest.mark.parametrize("word", ["Родя", "Глашу"])
def test_dictionary_lemma_proper(word):
    vocabulary = entries(родить=44.1, гласить=12.0)
    assert dictionary_lemma(word, parse_word(word).lemma, vocabulary) not in vocabulary


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("должна", "должен"),
        ("велика", "большой"),
        ("денег", "деньги"),
        ("стихов", "стихи"),
        ("часов", "час"),
        ("повестей", "повесть"),
        ("счастья", "счастье"),
        ("счастием", "счастие"),
        ("нашли", "найти"),
        ("основных", "основной"),
        ("основною", "основной"),
        ("поле", "поле"),
        ("вниманье", "вниманье"),
    ],
)
def test_dictionary_lemma_forms(word, expected):
    vocabulary = entries(
        должный=(17.6, "a"),
        должен=(944.2, "a"),
        большой=(1300.0, "a"),
        велик=0.7,
        деньга=1.1,
        деньги=512.4,
        стих=11.2,
        стихи=157.0,
        час=468.1,
        часы=72.5,
        повесть=60.0,
        повести=(80.0, "v"),
        счастие=1.2,
        счастье=149.2,
        наслать=(0.9, "v"),
        найти=(424.1, "v"),
        основный=(0.4, "a"),
        основной=(334.1, "a"),
        поле=180.0,
        пол=200.0,
        вниманье=0.4,
        внимание=286.0,
    )
    assert dictionary_lemma(word, parse_word(word).lemma, vocabulary) == expected


def test_dictionary_lemma_proper_name():
    assert dictionary_lemma("Анне", parse_word("Анне").lemma, entries(анна=100)) == "анна"


def test_dictionary_lemma_missing():
    assert dictionary_lemma("Фелинолога", "Фелинолог", entries(кот=40.3)) == "фелинолог"


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("Ивановной", "ивановна"),
        ("Петровны", "петровна"),
        ("Михайловичем", "михайлович"),
        ("Ивановичу", "иванович"),
    ],
)
def test_dictionary_lemma_patronymic(word, expected):
    """Отчество - статья своего рода и написания, а не мужская форма (михаилович)"""
    vocabulary = entries(
        иванович=80.0, ивановна=64.6, петрович=50.0, петровна=40.0, михайлович=49.8
    )
    assert dictionary_lemma(word, parse_word(word).lemma, vocabulary) == expected


def test_document_as_string(freq_dict):
    """Документ без разметки - те же леммы и знаменательные слова, что у строки"""
    text = "Там, конечно, можно было жить. Где он тогда работал, так и остался."
    doc_ls, text_ls = (
        LexicalStats(get_document(text), freq_dict=freq_dict),
        LexicalStats(text, freq_dict=freq_dict),
    )
    assert doc_ls.lemmas == text_ls.lemmas
    assert doc_ls.lexical_density == text_ls.lexical_density == pytest.approx(4 / 12)


def test_proper_nouns_and_abbreviations(freq_dict):
    """Имена собственные и аббревиатуры - по разбору ruMorph, у документа с разметкой - по ней"""
    text = "Маша приехала в Москву из СССР в 1990 г. Петров помог."
    for source in (text, get_document(text)):
        stats = LexicalStats(source, freq_dict=freq_dict)
        assert stats.n_words == 10
        assert stats.p_proper_nouns == 0.4  # Маша, Москву, СССР, Петров
        assert stats.p_abbreviations == 0.2  # СССР, г
    document = get_document("Петров из СССР")
    document.set_columns(upos=["NOUN", "ADP", "PROPN"], feats=[None, None, "Abbr=Yes"])
    stats = LexicalStats(document, freq_dict=freq_dict)
    assert stats.p_proper_nouns == stats.p_abbreviations == pytest.approx(1 / 3)
