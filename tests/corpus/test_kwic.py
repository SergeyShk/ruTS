import re

import pytest
from anyseg import Document

from ruts.corpus import Concordance, format_kwic, kwic, print_kwic
from ruts.exceptions import SourceTypeError
from ruts.utils import get_document, parse_document

text = "Кот сидел на окне. Кота звали Васька, и кот любил окно. Потому что кот спал."


def test_kwic():
    assert kwic(text, "кот", window=2) == [
        Concordance(0, 3, "", "Кот", "сидел на"),
        Concordance(40, 43, "Васька, и", "кот", "любил окно"),
        Concordance(67, 70, "Потому что", "кот", "спал"),
    ]
    assert kwic(text, "кот", window=0) == [
        Concordance(0, 3, "", "Кот", ""),
        Concordance(40, 43, "", "кот", ""),
        Concordance(67, 70, "", "кот", ""),
    ]
    assert [line.keyword for line in kwic(text, "кот", ignore_case=False)] == ["кот", "кот"]
    assert [line.keyword for line in kwic(text, "кот", by_lemma=True)] == [
        "Кот",
        "Кота",
        "кот",
        "кот",
    ]
    assert kwic(text, "любил окно", window=1) == [
        Concordance(44, 54, "кот", "любил окно", ". Потому")
    ]
    assert kwic(text, "любить окно", by_lemma=True, window=1) == [
        Concordance(44, 54, "кот", "любил окно", ". Потому")
    ]
    assert kwic(text, "Ваську", by_lemma=True)[0].keyword == "Васька"
    assert kwic(text, "собака") == []
    assert kwic("кот кот кот", "кот кот") == [Concordance(0, 7, "", "кот кот", "кот")]
    assert kwic("Кот:\n\n  «сидел» тихо", "сидел", window=1) == [
        Concordance(9, 14, "Кот: «", "сидел", "» тихо")
    ]
    assert kwic("кот\n\tсидел на окне", "кот сидел", window=1) == [
        Concordance(0, 10, "", "кот сидел", "на")
    ]


def test_kwic_abbreviations():
    """Сокращение находится с точкой и без нее: anySeg оставляет точку в токене внутри предложения"""
    source = "Он платил 5 руб. за дом в 1812 г. и т. е. много."
    for keyword in ("руб", "руб.", "г", "г.", "т. е.", "т.е."):
        assert len(kwic(source, keyword)) == 1, keyword
        assert len(kwic(source, keyword, ignore_case=False)) == 1, keyword


def test_kwic_document():
    assert kwic(get_document(text), "кот", window=2) == kwic(text, "кот", window=2)
    document = parse_document("Во-первых, кот спал. Во-вторых, кот ел.")
    assert kwic(document, "во-первых") == [
        Concordance(0, 9, "", "Во-первых", ", кот спал. Во-вторых, кот ел")
    ]


def test_kwic_document_pos():
    doc = parse_document("Из стали делают ножи, а мы стали друзьями.")
    assert [line.keyword for line in kwic(doc, "сталь", by_lemma=True)] == ["стали"]
    assert [line.start for line in kwic(doc, "стать", by_lemma=True)] == [27]
    # Строка - тоже по лемме в контексте: «из стали» - существительное
    assert [line.start for line in kwic(doc.text, "стать", by_lemma=True)] == [27]
    # Слово ключа без контекста - по любой лемме своих разборов
    for source in (doc, doc.text):
        assert [line.start for line in kwic(source, "стали", by_lemma=True)] == [3, 27]
    for text, keyword in (("Я видел его брата.", "его"), ("Он уважает физика Иванова.", "физика")):
        assert [line.keyword for line in kwic(text, keyword, by_lemma=True)] == [keyword]


def test_kwic_unannotated_by_lemma():
    """Document без разметки - леммы в контексте, как у строки"""
    sample = "Кто-то видел его вчера. Стали делать из стали."
    for keyword in ("он", "стать", "сталь"):
        found = [line.start for line in kwic(get_document(sample), keyword, by_lemma=True)]
        assert found == [line.start for line in kwic(sample, keyword, by_lemma=True)]
    assert [line.keyword for line in kwic(get_document(sample), "он", by_lemma=True)] == ["его"]
    with pytest.raises(SourceTypeError, match=r"^Источник данных не может быть типа list$"):
        kwic(["кот", "спит"], "кот", by_lemma=True)


def test_kwic_errors():
    with pytest.raises(TypeError):
        kwic(["кот"], "кот")
    with pytest.raises(ValueError):
        kwic(text, "  ")
    with pytest.raises(ValueError):
        kwic(text, "кот", window=-1)


def test_format_kwic(capsys):
    lines = kwic(text, "кот", window=2, by_lemma=True)
    formatted = format_kwic(lines, width=10)
    assert formatted.split("\n") == [
        "            Кот   сидел на",
        "  на окне.  Кота  звали Вась",
        " Васька, и  кот   любил окно",
        "Потому что  кот   спал",
    ]
    assert format_kwic([]) == ""
    assert format_kwic(kwic("кот\nсидел", "кот сидел"), width=1).split("\n") == ["   кот сидел  "]
    for width in (0, -1):
        with pytest.raises(ValueError):
            format_kwic(lines, width=width)
    print_kwic(lines, width=10)
    assert capsys.readouterr().out == formatted + "\n"


def test_kwic_by_lemma_after_abbreviation():
    """Слово с точкой сокращения или знаком ударения не сбивает леммы в контексте после него"""
    for text in (
        "Пришел тов. Иванов с ножом из стали.",
        "Отдал 5 руб. за нож из стали.",
        "Ма\u0301ма купила нож из стали.",
    ):
        assert [line.keyword for line in kwic(text, "сталь", by_lemma=True)] == ["стали"], text


def test_lemmas_of_foreign_tokens():
    """Токены Document делят слово иначе, чем строка: лемма такого слова - без контекста"""
    text = "Кот-рыба спит. Кота нет."
    spans = [match.span() for match in re.finditer(r"[^\W\d_]+|[^\w\s]", text)]
    document = Document.from_tokens(text, *zip(*spans, strict=True))
    assert [line.keyword for line in kwic(text, "кот", by_lemma=True)] == ["Кота"]
    assert [line.keyword for line in kwic(document, "кот", by_lemma=True)] == ["Кот", "Кота"]
