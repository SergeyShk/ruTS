import re
from collections import defaultdict
from math import inf, isnan, nextafter
from pathlib import Path

import pytest

from ruts import StyleStats, WordsExtractor
from ruts.constants import OFFICIALESE_CLICHES, STYLE_NORMS, STYLE_STATS_DESC
from ruts.exceptions import ParameterError, SourceError, SourceTypeError, UnknownStatError
from ruts.readability_stats import scale_level
from ruts.style_stats import (
    calc_academic_nausea,
    calc_classic_nausea,
    calc_keyword_density,
    calc_parentheticals,
    calc_phrase_density,
    calc_spam,
    calc_verbal_nouns,
    calc_water,
    calc_zipf_naturalness,
    check_params,
    expand_phrases,
    find_nausea_words,
    find_parentheticals,
    find_verbal_nouns,
    is_cliche_in_context,
    is_parenthetical,
    is_stopword,
    is_water_word,
    noun_lemmas,
)
from ruts.utils import get_document, parse_document
from ruts.visualizers import highlight

text = "Тезаурусы - особый класс лексикографических ресурсов, для которых характерны следующие черты: полнота\
        значений словарного состава языка или какого-либо его сегмента; тематический, или идеографический способ\
        упорядочения значений слов. Отличительной особенностью тезаурусов по сравнению с формальными онтологиями\
        является выход в сферу лексических значений, установление связей не только между значениями и выражающими их\
        словами, а также между самими значениями (регистрация различных семантических отношений внутри словаря)."
# 15 слов, 11 лексем, спектр частот {1: 8, 2: 2, 3: 1}
riddle = (
    "ног", "нет", "а", "хожу", "рта", "нет", "а", "скажу",
    "когда", "спать", "когда", "вставать", "когда", "работу", "начинать",
)  # fmt: skip
ZIPF_HALF = ["кот"] * 11 + ["пес"] * 8 + ["дом"] * 8 + ["лес"] * 2 + ["сад"] * 2


@pytest.fixture(scope="module")
def ss():
    return StyleStats(text)


def test_init_value_error():
    with pytest.raises(ValueError):
        StyleStats("+ _")
    with pytest.raises(ValueError):
        StyleStats(text, top_n=0)


@pytest.mark.parametrize("source", [666, ["a", "b"], {"a": "b"}])
def test_init_type_error(source):
    with pytest.raises(TypeError):
        StyleStats(source)


def test_init_document():
    riddle_text = (
        "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
    )
    document = get_document(riddle_text)
    assert StyleStats(document).words == riddle
    assert StyleStats(document).get_stats() == StyleStats(riddle_text).get_stats()


def test_init_lexemes():
    ss = StyleStats(text, words_extractor=WordsExtractor(use_lexemes=True, lowercase=True))
    assert ss.classic_nausea == pytest.approx(5**0.5)
    assert ss.spam > StyleStats(text).spam


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("и", True),
        ("не", True),
        ("в", True),
        ("он", True),
        ("этот", True),
        ("который", True),
        ("конечно", True),
        ("там", True),
        ("где", True),
        ("почему", True),
        ("нет", True),
        ("надо", True),
        ("ох", True),
        ("мама", False),
        ("быстро", False),
        ("читать", False),
        ("100", False),
        ("бы", True),
        ("иногда", False),
        ("более", False),
    ],
)
def test_is_stopword(word, expected):
    assert is_stopword(word) is expected


def test_classic_nausea(ss):
    assert calc_classic_nausea(riddle) == pytest.approx(3**0.5)
    assert ss.classic_nausea == pytest.approx(3**0.5)
    assert calc_classic_nausea([]) == 0.0


def test_academic_nausea(ss):
    # стоп-слова (нет, а, когда - 7 из 15) в число самых частых не входят, доля - от всех слов
    assert calc_academic_nausea(riddle, top_n=1) == pytest.approx(100 * 1 / 15)
    assert calc_academic_nausea(riddle, top_n=3) == pytest.approx(100 * 3 / 15)
    assert calc_academic_nausea(riddle, top_n=100) == pytest.approx(100 * 8 / 15)
    assert calc_academic_nausea(riddle, top_n=1, stopwords=["когда"]) == pytest.approx(
        100 * 2 / 15
    )
    # значений x3, значениями x2 и восемь слов по одному разу
    assert ss.academic_nausea == pytest.approx(100 * 13 / 61)
    assert StyleStats(text, top_n=3).academic_nausea == pytest.approx(
        calc_academic_nausea(ss.words, top_n=3)
    )
    # со своим списком стоп-слов самое частое - «или» x2, а не «значений» x3
    nausea = StyleStats(text, top_n=1, nausea_stopwords=["значений"]).academic_nausea
    assert nausea == pytest.approx(100 * 2 / 61)


def test_stopwords_lists():
    """stopwords - слова воды, nausea_stopwords - стоп-слова тошноты; без учета регистра и ё"""
    source = " ".join(riddle)
    ss = StyleStats(source, stopwords=["когда"], nausea_stopwords=["нет", "а"])
    assert ss.water == pytest.approx(100 * 3 / 15)
    assert ss.academic_nausea == pytest.approx(
        calc_academic_nausea(riddle, stopwords=["нет", "а"])
    )
    assert StyleStats(source, stopwords=["когда"]).academic_nausea == pytest.approx(100 * 8 / 15)
    assert StyleStats(source, nausea_stopwords=["когда"]).water == pytest.approx(100 * 5 / 15)
    assert calc_water(["всё", "все"], stopwords=["ВСЁ"]) == 100.0
    assert calc_academic_nausea(["всё", "кот"], top_n=1, stopwords=["все"]) == 50.0


def test_nausea_words(ss):
    assert find_nausea_words(["кот", "и", "кот", "и", "пес"], top_n=1) == {"кот": 2}
    assert find_nausea_words(["кот", "и", "кот"], stopwords=["КОТ"]) == {"и": 1}
    assert find_nausea_words([]) == {}
    words = ss.nausea_words()
    assert list(words)[:2] == ["значений", "значениями"]
    assert sum(words.values()) == 13
    assert StyleStats(text, top_n=1).nausea_words() == {"значений": 3}


def test_water(ss):
    # вода: а (союз) x2, когда (союз) x3; предикатив «нет», в отличие от стоп-слов, - не вода
    assert calc_water(riddle) == pytest.approx(100 * 5 / 15)
    assert calc_water(riddle, stopwords=["нет", "а"]) == pytest.approx(100 * 4 / 15)
    assert calc_water(riddle, stopwords=["НЕТ"]) == pytest.approx(100 * 2 / 15)
    assert calc_water(riddle, stopwords=[]) == 0.0
    # или x2, его, не, только, и, их, а, также
    assert ss.water == pytest.approx(100 * 9 / 61)
    assert StyleStats(text, stopwords=["и", "или"]).water == pytest.approx(100 * 3 / 61)


def test_spam(ss):
    assert calc_spam(riddle) == pytest.approx(100 * 4 / 15)
    assert calc_spam(["а", "б", "в"]) == 0.0
    assert calc_spam(["а", "а", "а"]) == pytest.approx(200 / 3)
    assert ss.spam == pytest.approx(100 * 5 / 61)


def test_zipf_naturalness(ss):
    # частоты 2, 2 на рангах 2 и 3 при идеальных 1.5 и 1: отклонения 1/3 и 1, ранг 1 не учитывается
    assert calc_zipf_naturalness(riddle) == pytest.approx(100 * (1 - (1 / 3 + 1) / 2))
    assert calc_zipf_naturalness(["а"] * 12 + ["б"] * 6 + ["в"] * 4 + ["г"] * 3) == 100.0
    assert calc_zipf_naturalness(["а"] * 6 + ["б"] * 6 + ["в"] * 6 + ["г"] * 6) == 0.0
    # отклонения 5/11, 13/11, 3/11 и 1/11 - ровно 50%, без ошибки округления
    assert calc_zipf_naturalness(ZIPF_HALF) == 50.0
    # равномерные частоты дают 0 независимо от их величины
    assert calc_zipf_naturalness(["а", "б", "в", "г"] * 2) == 0.0
    assert calc_zipf_naturalness(["а", "б", "в"] * 3) == 0.0
    # нет рангов для сравнения: одни гапаксы, одна лексема, top_n меньше 2
    assert isnan(calc_zipf_naturalness(["а", "б", "в"]))
    assert isnan(calc_zipf_naturalness(["а", "а", "а"]))
    assert isnan(calc_zipf_naturalness(riddle, top_n=1))
    assert isnan(calc_zipf_naturalness([]))
    assert ss.zipf_naturalness == pytest.approx(100 / 3)
    assert isnan(StyleStats(text, top_n=1).zipf_naturalness)


def test_keyword_density(ss):
    assert calc_keyword_density(riddle, ["когда", "нет а", "КОГДА спать", "ноги", ""]) == {
        "когда": pytest.approx(20.0),
        "нет а": pytest.approx(100 * 2 / 15),
        "КОГДА спать": pytest.approx(100 / 15),
        "ноги": 0.0,
        "": 0.0,
    }
    assert ss.keyword_density("значений", "лексических значений") == {
        "значений": pytest.approx(100 * 3 / 61),
        "лексических значений": pytest.approx(100 / 61),
    }
    assert ss.keyword_density() == {}


officialese = (
    "В целях повышения качества обслуживания, как правило, в кратчайшие сроки "
    "проводится проверка. Конечно, за счёт этого имеет место рост издержек."
)


@pytest.fixture(scope="module")
def os():
    return StyleStats(officialese)


def test_verbal_nouns(os):
    assert os.verbal_nouns == pytest.approx(2 / 11 * 100)
    assert calc_verbal_nouns(["повышение", "качество", "производство", "кот"]) == 50
    assert isnan(calc_verbal_nouns([]))


def test_noun_lemmas():
    """Леммы по разбору в контексте: «стали» - существительное, а не глагол"""
    assert noun_lemmas(parse_document("Мост сделан из стали.")) == ["мост", "сталь"]
    assert calc_verbal_nouns(noun_lemmas(parse_document("Решение вопроса затянулось."))) == 50
    text = "Стали говорить о решении вопроса. Мост сделан из стали."
    assert StyleStats(text).verbal_nouns == calc_verbal_nouns(noun_lemmas(parse_document(text)))
    with pytest.raises(SourceTypeError, match=r"не str: получите его функцией parse_document$"):
        noun_lemmas("Мост сделан из стали.")
    with pytest.raises(SourceError, match="части речи"):
        noun_lemmas(get_document("Мост сделан из стали."))
    document = get_document("Мост сделан из стали.")
    document.set_columns(upos=["NOUN", "VERB", "ADP", "NOUN", "PUNCT"])
    with pytest.raises(SourceError, match="леммы"):
        noun_lemmas(document)


def test_compound_prepositions(os):
    assert len(os.words) == 20
    assert os.compound_prepositions == pytest.approx(2 / 20 * 100)
    assert calc_phrase_density(["в", "целях", "и", "путем"], ["в целях", "путём"]) == 50


def test_parentheticals(os):
    assert os.parentheticals == pytest.approx(2 / 20 * 100)
    assert calc_parentheticals(["как", "правило", "конечно", "кот"]) == 50
    assert calc_parentheticals(["кот"]) == 0


def test_cliches(os):
    assert os.cliches == pytest.approx(2 / 20 * 100)
    assert StyleStats(officialese, cliches=["имеет место"]).cliches == pytest.approx(1 / 20 * 100)
    assert StyleStats(officialese, cliches=[]).cliches == 0
    assert StyleStats("кот дом", cliches=["", " ", "имеет место"]).cliches == 0


def test_officialese_extractor_independent(os):
    lexemes = StyleStats(
        officialese, words_extractor=WordsExtractor(use_lexemes=True, lowercase=True)
    )
    filtered = StyleStats(
        officialese, words_extractor=WordsExtractor(stopwords=["в", "с", "за"], lowercase=True)
    )
    for stats in (lexemes, filtered):
        assert stats.forms == os.forms
        assert stats.words != os.words
        for key in ("verbal_nouns", "compound_prepositions", "parentheticals", "cliches"):
            assert getattr(stats, key) == pytest.approx(getattr(os, key))


@pytest.mark.parametrize(
    ("word", "expected"),
    [("конечно", True), ("например", True), ("впрочем", True), ("кот", False), ("и", False)],
)
def test_is_parenthetical(word, expected):
    assert is_parenthetical(word) is expected


def test_officialese_document(os):
    assert StyleStats(get_document(officialese)).get_stats() == os.get_stats()


def test_get_stats(ss):
    stats = ss.get_stats()
    assert isinstance(stats, dict)
    assert list(stats) == list(STYLE_STATS_DESC)
    for key in STYLE_STATS_DESC:
        assert stats[key] == getattr(ss, key)


def test_print_stats(capsys, ss):
    ss.print_stats()
    captured = capsys.readouterr()
    assert captured.out.count("|") == len(STYLE_STATS_DESC) + 1


def test_describe():
    """Прочтение по полосам норм, None для метрик без нормы и неопределенных значений"""
    ss = StyleStats(" ".join(riddle))
    assert {stat: ss.describe(stat) for stat in STYLE_NORMS} == {
        "classic_nausea": "норма Advego",
        "academic_nausea": "выше нормы Advego",
        "water": "высокая водность по Text.ru",
    }
    for stat in ("cliches", "spam", "zipf_naturalness"):
        assert ss.describe(stat) is None
    assert StyleStats("слово " * 49).describe("classic_nausea") == "у верхней границы нормы Advego"
    for stat in ("flesch_reading_ease", "words", ["water"]):
        with pytest.raises(UnknownStatError):
            ss.describe(stat)


@pytest.mark.parametrize(
    ("stat", "value", "expected"),
    [
        ("classic_nausea", 7, "у верхней границы нормы Advego"),
        ("classic_nausea", nextafter(7, inf), "выше нормы Advego"),
        ("classic_nausea", 5, "норма Advego"),
        ("academic_nausea", 15, "норма Advego"),
        ("academic_nausea", 5, "норма Advego"),
        ("water", 30, "избыточная водность по Text.ru"),
        ("water", 15, "избыточная водность по Text.ru"),
    ],
)
def test_style_norms_bounds(stat, value, expected):
    """Полоса «больше X» не включает X"""
    assert scale_level(value, STYLE_NORMS[stat]) == expected


def doc_norms(page):
    """Полосы норм из карточек страницы: метрика - нижние границы по убыванию и подписи"""
    text = (Path(__file__).parent.parent / "docs" / "stats" / page).read_text(encoding="utf-8")
    norms, lower = defaultdict(list), {}
    for stat, card in re.findall(r"\{ #(\w+) \}\n(.*?)^</div>", text, re.MULTILINE | re.DOTALL):
        rows = re.findall(
            r"^\| `([\[(])([\d.]+)[;,] ([\d.]+|∞)([\])])` \| ([^|]+?) \|$", card, re.MULTILINE
        )
        for opening, low, high, closing, label in reversed(rows):
            if stat in lower:
                # полосы смыкаются, и граница входит ровно в одну из них
                assert high == lower[stat][0]
                assert (lower[stat][1], closing) in {("(", "]"), ("[", ")")}
            lower[stat] = (low, opening)
            norms[stat].append(
                (float(low) if opening == "[" else nextafter(float(low), inf), label)
            )
    return {stat: tuple(bands) for stat, bands in norms.items()}


def test_style_norms_follow_docs():
    """Полосы норм совпадают с таблицами документации на обоих языках"""
    assert doc_norms("style_stats.md") == STYLE_NORMS
    english = doc_norms("style_stats.en.md")
    assert {stat: [low for low, _ in bands] for stat, bands in english.items()} == {
        stat: [low for low, _ in bands] for stat, bands in STYLE_NORMS.items()
    }


def test_hyphenated_words_document():
    source = "Во-первых, кот спит. По-видимому, он устал."
    document = get_document(source)
    assert StyleStats(document).words == ("во-первых", "кот", "спит", "по-видимому", "он", "устал")
    assert (
        StyleStats(document).parentheticals
        == StyleStats(source).parentheticals
        == pytest.approx(200 / 6)
    )


@pytest.mark.parametrize("parameter", ["stopwords", "nausea_stopwords", "cliches"])
def test_init_string_list(parameter):
    with pytest.raises(SourceTypeError):
        StyleStats(text, **{parameter: "и в"})


def test_init_parameters_before_source():
    with pytest.raises(ParameterError):
        StyleStats("+ _", top_n=0)


def test_cliches_verb_forms():
    forms = "Он довёл до сведения коллег, это имело место, работа оставляла желать лучшего"
    assert StyleStats(forms).cliches == 25.0


def test_expand_phrases():
    words = ["меры", "приняты", "принял", "к", "сведению", "стали", "в", "свете"]
    assert expand_phrases(words, ["принять к сведению", "в свете", "стать причиной"]) == {
        "принять к сведению": "принять к сведению",
        "в свете": "в свете",
        "стать причиной": "стать причиной",
        "принял к сведению": "принять к сведению",
        "приняты к сведению": "принять к сведению",
        "стали причиной": "стать причиной",
    }
    assert expand_phrases(["принимать"], ["принимать меры", "принять меры"])["принимать меры"] == (
        "принимать меры"
    )


def test_cliches_reflexive_and_negated():
    forms = "Это принимается во внимание, мы не остались в стороне, довожу до вашего сведения"
    assert StyleStats(forms).cliches == pytest.approx(3 / 13 * 100)


def test_phrase_density_iterator():
    with pytest.raises(SourceTypeError):
        calc_phrase_density(["имеет", "место"], iter(["иметь место"]))


def test_phrase_density_all_lexemes():
    assert calc_phrase_density(["они", "стоят", "того"], ["стоить того"]) == pytest.approx(100 / 3)


@pytest.mark.parametrize(
    ("sample", "expected"),
    [
        ("В свете решений съезда работа пошла.", ("в свете",)),
        ("Он жил в свете и скучал.", ()),
        ("Работники на местах не справились.", ("на местах",)),
        ("Все стояли на местах.", ()),
        ("На местах ждут указаний.", ("на местах",)),
        ("Свет погас в свете", ()),
        ("В свете изложенного работа пошла.", ("в свете",)),
        ("В свете принятых решений всё изменилось.", ("в свете",)),
        ("Она блистала в свете. Мужа её знали все.", ()),
        ("Решение приняли. На местах его ждут.", ("на местах",)),
        ("Организуются на местах советы.", ("на местах",)),
        ("Это было бы так, если бы на местах знали.", ("на местах",)),
        ("Пятна на местах, где висели картины.", ()),
        ("Они погибли на местах боев.", ()),
        ("Лицо было видно в свете огня.", ()),
        ("Он читал в свете начинавшегося утра.", ()),
        ("Положение женщины в свете, тем хуже.", ()),
        ("В свете «новых» решений работа пошла.", ("в свете",)),
    ],
)
def test_cliches_in_context(sample, expected):
    """«В свете» - штамп перед родительным падежом, кроме источника света; «на местах» - кроме
    как после глагола положения, перед родительным и «где»; сосед - без знака между словами"""
    assert StyleStats(sample).markers()["cliches"] == expected
    assert (StyleStats(sample).cliches > 0) == bool(expected)
    assert highlight(sample, layers=["cliches"]).counts["cliches"] == len(expected)


def test_phrase_density_cliches_in_context():
    """calc_phrase_density считает штамп в контексте, как StyleStats"""
    assert calc_phrase_density(["он", "жил", "в", "свете"], OFFICIALESE_CLICHES) == 0.0
    assert calc_phrase_density(["в", "свете", "решений"], OFFICIALESE_CLICHES) == pytest.approx(
        100 / 3
    )


def test_cliche_in_context_other_phrases():
    """Словосочетания без своего правила считаются всегда"""
    assert is_cliche_in_context(["в", "настоящее", "время"], "в настоящее время", 0, 3)


def test_nouns_of_a_late_thread():
    """Поток, начавший считать существительные после другого, берет готовые"""
    ss = StyleStats("Кот спит на окне.")
    nouns = ss.nouns()
    assert StyleStats._noun_pairs.func(ss) == tuple(nouns) == (("кот", "кот"), ("окне", "окно"))


def test_check_params():
    check_params(1)
    with pytest.raises(ParameterError):
        check_params(0)


def test_cliche_before_adjectives():
    """После «в свете» до знака или конца текста - одни прилагательные: штамп не отвергается"""
    text = ["в", "свете", "новых", "решений"]
    assert is_cliche_in_context(text[:3], "в свете", 0, 2)
    assert is_cliche_in_context(text, "в свете", 0, 2, breaks=[False, False, False, True])


def test_markers():
    """Найденные маркеры - те, по которым считаются метрики: их число сходится с плотностью"""
    text = (
        "В связи с этим, таким образом, мы, конечно, на сегодняшний день довели до сведения. "
        "Ввиду чего и ввиду этого, с точки зрения закона, организация и решение вопросов."
    )
    ss = StyleStats(text)
    markers = ss.markers()
    assert list(markers) == ["verbal_nouns", "compound_prepositions", "parentheticals", "cliches"]
    assert markers["compound_prepositions"] == ("в связи с", "ввиду", "ввиду")
    assert markers["parentheticals"] == ("таким образом", "конечно")
    assert markers["cliches"] == ("на сегодняшний день", "довели до сведения", "с точки зрения")
    assert markers["verbal_nouns"] == ("сведения", "зрения", "организация", "решение")
    for name in ("compound_prepositions", "parentheticals", "cliches"):
        assert getattr(ss, name) == pytest.approx(100 * len(markers[name]) / len(ss.forms))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Не может быть сомнения, что это так.", ()),
        ("Партия в целом поддержала решение.", ()),
        ("Это, может быть, так.", ("может быть",)),
        ("В целом решение верное.", ("в целом",)),
        ("Этого не может быть.", ()),
        ("Он поступил таким образом. Потом ушел.", ()),
        ("Так и было, может быть.", ("может быть",)),
    ],
)
def test_parenthetical_phrases_set_off(text, expected):
    """Вводное словосочетание считается, только если оно начинает предложение или знак
    отделяет его от соседнего слова того же предложения"""
    assert StyleStats(text).markers()["parentheticals"] == expected


def test_markers_custom_cliches():
    ss = StyleStats("Мы довели дело до конца и довели до сведения", cliches=["довести дело"])
    assert ss.markers()["cliches"] == ("довели дело",)


def test_find_markers_empty():
    assert find_verbal_nouns([]) == []
    assert find_parentheticals(["мама", "мыла", "раму"]) == []


def test_markers_forms():
    """Маркеры ищутся по словоформам forms, а не по словам экстрактора и не по токенам документа"""
    text = "В целях повышения качества проводится проверка решений, как правило, вовремя"
    expected = StyleStats(text).markers()
    assert expected["compound_prepositions"] == ("в целях",)
    lexemes = StyleStats(text, words_extractor=WordsExtractor(use_lexemes=True, lowercase=True))
    assert lexemes.words != lexemes.forms
    assert lexemes.markers() == expected
    assert StyleStats(get_document(text)).markers() == expected


def test_markers_verbal_nouns_share():
    ss = StyleStats(text)
    assert ss.verbal_nouns == pytest.approx(
        100 * len(ss.markers()["verbal_nouns"]) / len(ss.nouns())
    )


def test_proper_nouns_are_not_verbal():
    """Имена собственные на -ция не отглагольные и не входят в знаменатель, как в esTS"""
    ss = StyleStats("Франция и Турция подписали договор о сотрудничестве.")
    assert ss.markers()["verbal_nouns"] == ("сотрудничестве",)
    assert ss.verbal_nouns == 50


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("и", True),
        ("же", True),
        ("он", True),
        ("ой", True),
        ("конечно", True),
        ("в", False),
        ("этот", False),
        ("надо", False),
        ("кот", False),
    ],
)
def test_is_water_word(word, expected):
    """Союзы, частицы, местоимения-существительные, междометия, вводные - вода; предлоги - нет"""
    assert is_water_word(word) is expected


def test_is_water_word_type():
    with pytest.raises(SourceTypeError):
        is_water_word(5)


def test_keyword_density_without_yo():
    """Ключевые слова сравниваются без буквы ё, как стоп-слова и словосочетания"""
    assert StyleStats("Ещё раз и еще раз").keyword_density("еще") == {"еще": 40.0}
    assert calc_keyword_density(["Ещё", "раз", "и", "еще"], ["ещё"]) == {"ещё": 50.0}


def test_parenthetical_words():
    """Вводное без пометы Prnt у ruMorph (небось, PARENTHETICAL_WORDS) - вводное и «вода»,
    как помеченное «кстати»"""
    ss = StyleStats("Он, небось, устал. Она, кстати, пришла.")
    assert ss.markers()["parentheticals"] == ("небось", "кстати")
    assert is_parenthetical("небось") and is_water_word("небось") and is_stopword("небось")


def test_flags_in_context():
    """Флаги слов класса - по разбору в контексте или разметке, у функций - по первому разбору"""
    source = "Правда, он, наконец, пришёл. Это правда. Дом напротив школы. Напротив, всё хорошо."
    ss = StyleStats(source)
    assert ss.markers()["parentheticals"] == ("правда", "наконец", "напротив")
    assert calc_parentheticals(list(ss.forms)) == pytest.approx(5 / 12 * 100)
    assert ss.water == 50.0
    flags = ss.doc_flags(get_document(source))
    stopwords = [form for form, stop in zip(ss.forms, flags.stopword, strict=True) if stop]
    assert stopwords == ["правда", "он", "наконец", "это", "напротив", "напротив", "всё"]
    # Разметка важнее контекста: «правда» в ней - вводное наречие, а не существительное
    document = get_document("Это правда.")
    document.set_columns(
        upos=["PRON", "ADV", "PUNCT"],
        lemma=["это", "правда", "."],
        feats=["Animacy=Inan|Case=Nom|Gender=Neut|Number=Sing|PronType=Dem", "Degree=Pos", None],
    )
    assert ss.doc_flags(get_document("Это правда.")).parenthetical == (False, False)
    assert ss.doc_flags(document).parenthetical == (False, True)
    by_words = StyleStats(source, words_extractor=WordsExtractor())
    assert by_words.water == pytest.approx(8 / 12 * 100)
    assert list(by_words.nausea_words()) == ["пришёл", "Дом", "школы", "хорошо"]
    assert ss.is_parenthetical("правда") and ss.is_stopword("правда")
