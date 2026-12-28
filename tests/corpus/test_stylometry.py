import pytest

from ruts import CharNgramsExtractor, WordsExtractor
from ruts.constants import FUNCTION_UD_POS
from ruts.corpus import (
    delta,
    function_words_profile,
)
from ruts.utils import get_document, parse_document

texts = {
    "А": "Кот сидел на окне и смотрел на птиц. Птицы улетели, и кот уснул на окне.",
    "Б": "Собака лежала на полу и дремала. Потом собака ела и снова дремала на полу.",
    "В": "Завтра кот снова будет сидеть на окне и смотреть на птиц, а собака будет дремать.",
}
extractor = WordsExtractor(lowercase=True)
corpus = {name: extractor.extract(text) for name, text in texts.items()}


def test_delta_char_ngrams():
    ngrams = CharNgramsExtractor(n=2, lowercase=True)
    distances = delta({name: ngrams.extract(text) for name, text in texts.items()}, n_mfw=20)
    assert distances.shape == (3, 3)
    assert distances.loc["А", "В"] < distances.loc["А", "Б"]


def test_function_words_profile():
    profile = function_words_profile(corpus["А"])
    assert list(profile) == list(FUNCTION_UD_POS)
    assert profile["ADP"] == pytest.approx(3 / 15)
    assert profile["CCONJ"] == pytest.approx(2 / 15)
    assert profile["PRON"] == 0
    words = ["Он", "не", "знал", ",", "что", "-", "это", "тот"]
    profile = function_words_profile(words)
    # «это» - местоимение, как в UD
    assert profile["PRON"] == pytest.approx(2 / 6)
    assert profile["PART"] == pytest.approx(1 / 6)
    assert profile["SCONJ"] == pytest.approx(1 / 6)
    assert profile["DET"] == pytest.approx(1 / 6)
    # Document без разметки разбирается в контексте предложений: «нет» - частица
    text = "Он знал, что нет."
    profile = function_words_profile(get_document(text))
    assert profile == function_words_profile(parse_document(text))
    assert profile != function_words_profile(extractor.extract(text))
    with pytest.raises(ValueError):
        function_words_profile([",", "-"])
    with pytest.raises(ValueError):
        function_words_profile([])


def test_function_words_profile_tagged():
    doc = parse_document("Он сказал, что кот спал, а пёс во-первых ел.")
    profile = function_words_profile(doc)
    assert profile["PRON"] == pytest.approx(1 / 9)
    assert profile["SCONJ"] == pytest.approx(1 / 9)
    # «во-первых» из двух токенов - наречие (вводное), а не союз
    assert profile["CCONJ"] == pytest.approx(1 / 9)
    assert profile["ADP"] == 0


def test_function_words_profile_of_document_tags():
    """Части речи Document - из его разметки, а не из разбора ruMorph"""
    doc = get_document("Кот спит")
    doc.set_columns(upos=["ADP", "PART"])
    profile = function_words_profile(doc)
    assert (profile["ADP"], profile["PART"]) == (0.5, 0.5)
