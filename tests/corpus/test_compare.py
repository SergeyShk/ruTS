from math import isnan

import numpy as np
import pytest

from ruts import ReadabilityStats, SyntaxStats
from ruts.constants import SYNTAX_STATS_DESC
from ruts.corpus import (
    compare_corpora,
    corpus_features,
    sentence_rhythm,
    split_windows,
    text_features,
)
from ruts.corpus.compare import COMPARISON_COLUMNS, REDUNDANT_FEATURES
from ruts.exceptions import ParameterError, SourceError, SourceTypeError
from ruts.utils import parse_document

text = "Кот сидел на окне. Он смотрел на птиц, а птицы улетели. Кот уснул. Завтра он снова будет сидеть на окне и смотреть на птиц."
short = [
    "Кот спал. Пёс ел. Дождь шёл. Кот встал. Пёс лёг. Дождь стих. Кот ушёл. Пёс спал.",
    "Ночь была. Свет горел. Кот сидел. Мышь бежала. Кот прыгнул. Мышь ушла. Кот ждал. Ночь шла.",
    "Утро настало. Птицы пели. Кот проснулся. Солнце встало. Роса блестела. Кот умылся.",
]
long = [
    "Когда за окном занимался долгий и туманный рассвет, старый кот медленно поднимался с продавленного кресла и подходил к холодному стеклу, за которым просыпался двор.",
    "Пёс, проживший в этом доме одиннадцать лет и знавший каждый его угол, каждую скрипучую половицу и каждый запах, лежал у порога и ждал, когда хозяин возьмёт поводок.",
    "Дождь, начавшийся ещё ночью, всё не кончался, и серые струи стекали по стёклам, по крышам, по листьям старой липы, под которой стояла забытая с лета скамейка.",
]


def test_split_windows():
    windows = [
        "Кот сидел на окне. Он",
        "смотрел на птиц, а птицы",
        "улетели. Кот уснул. Завтра он",
        "снова будет сидеть на окне",
    ]
    assert split_windows(text, window=5) == windows
    assert split_windows(text, window=5, min_words=4) == [*windows, "и смотреть на птиц."]
    assert split_windows(text, window=None) == [text]
    assert split_windows(text, window=100) == []
    assert split_windows(text, window=100, min_words=1) == [text]
    assert split_windows(text, window=40) == []
    assert split_windows(text, window=40, min_words=20) == [text]
    assert split_windows(" \n" + text + "\n ", window=None) == [text]
    assert len(split_windows(text, window=8)) == 3
    assert split_windows("Кто там?! Никого… Ушли!!!", window=None) == ["Кто там?! Никого… Ушли!!!"]
    assert split_windows("— Ушли, — сказал он. — Все ушли.", window=None) == [
        "— Ушли, — сказал он. — Все ушли."
    ]
    assert split_windows("(Кот) спал. «Пёс» ел.", window=2) == ["(Кот) спал.", "«Пёс» ел."]
    assert split_windows("— Ушли, — сказал он. — Все ушли.", window=3, min_words=1) == [
        "— Ушли, — сказал он.",
        "— Все ушли.",
    ]
    assert split_windows("«Кот» спал.\n(Пёс) ел!", window=2) == ["«Кот» спал.", "(Пёс) ел!"]
    assert (
        text_features("— Ушли, — сказал он.")["punct_dash"]
        == (corpus_features(["— Ушли, — сказал он."], window=None)["punct_dash"].iloc[0])
    )
    assert [
        len(chunk.split()) for chunk in split_windows(" ".join(["а"] * 1500), window=1000)
    ] == [1000]
    lengths = [
        len(chunk.split())
        for chunk in split_windows(" ".join(["а"] * 1500), window=1000, min_words=500)
    ]
    assert lengths == [1000, 500]
    assert len(split_windows(" ".join(["а"] * 2500), window=1000)) == 2
    assert len(split_windows(" ".join(["а"] * 3999), window=1000)) == 3
    assert split_windows(" ".join(["а"] * 999), window=1000) == []
    assert split_windows(
        "Кто там?! Никого… Ушли, все ушли!!! Вот так.", window=3, min_words=1
    ) == [
        "Кто там?! Никого…",
        "Ушли, все ушли!!!",
        "Вот так.",
    ]
    assert split_windows("", window=5) == []
    assert split_windows("... !!!", window=5) == []
    with pytest.raises(ValueError):
        split_windows(text, window=0)
    with pytest.raises(ValueError):
        split_windows(text, window=5, min_words=0)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            'раз два три "четыре" пять шесть семь восемь',
            ['раз два три "четыре"', "пять шесть семь восемь"],
        ),
        (
            "раз два три четыре— пять шесть семь восемь",
            ["раз два три четыре—", "пять шесть семь восемь"],
        ),
        (
            "раз два три (четыре) пять шесть семь восемь",
            ["раз два три (четыре)", "пять шесть семь восемь"],
        ),
        (
            'раз два три четыре "пять" шесть семь восемь',
            ["раз два три четыре", '"пять" шесть семь восемь'],
        ),
        (
            'раз два три "четыре!" пять шесть семь восемь',
            ['раз два три "четыре!"', "пять шесть семь восемь"],
        ),
        (
            "раз два три „четыре“ пять шесть семь восемь",
            ["раз два три „четыре“", "пять шесть семь восемь"],
        ),
    ],
)
def test_split_windows_closing_marks(source, expected):
    assert split_windows(source, window=4) == expected


def test_text_features():
    features = text_features(text)
    prefixes = {key.split("_", 1)[0] for key in features}
    assert prefixes == {
        "basic",
        "readability",
        "diversity",
        "morph",
        "sents",
        "punct",
        "cohesion",
        "syntax",
    }
    assert features["sents_mean"] == 6.0
    for duplicate in ("basic_words_per_sent", "basic_p_unique_words"):
        assert duplicate not in features
    assert features["basic_letters_per_word"] == pytest.approx(4.0, rel=0.2)
    assert features["morph_pos_NOUN"] == pytest.approx(7 / 24)
    assert features["morph_pos_INTJ"] == 0.0
    assert features["morph_case_Voc"] == 0.0
    assert isnan(text_features("Кот, пёс, дом.")["morph_tense_Past"])
    # Признак с одним значением - доля всех слов, а не 1.0 среди размеченных
    assert text_features("Кот не спит, пёс не лает.")["morph_polarity_Neg"] == pytest.approx(2 / 6)
    assert text_features("Кот, пёс, дом.")["morph_polarity_Neg"] == 0.0
    # morph_pos_AUX, morph_mood_Cnd, morph_voice_Mid - значимые доли ruMorph, общего рода у него нет
    assert sum(1 for key in features if key.startswith("morph_")) == 50
    assert "morph_gender_Com" not in features and "morph_voice_Mid" in features
    assert len(features) == 190
    assert len(text_features(text, syntax=False)) == 145
    # Orlov's Z, MA-MTLD и MTLD-W на окне неустойчивы
    assert "diversity_burstiness" in features
    assert {"diversity_orlov_z", "diversity_mamtld", "diversity_mtldw"}.isdisjoint(features)
    # Связность - без повторов между абзацами: окно режет абзацы текста
    assert sum(1 for key in features if key.startswith("cohesion_")) == 30
    assert not any(key.endswith("_para") for key in features)
    assert not REDUNDANT_FEATURES & set(features)
    # «На птиц» в контексте - винительный, а не родительный
    assert features["morph_case_Nom"] + features["morph_case_Loc"] + features[
        "morph_case_Acc"
    ] == (pytest.approx(1.0))
    assert features["sents_mean"] == 6.0
    assert features["punct_period"] == pytest.approx(4 / 24 * 1000)
    assert features["punct_yo_share"] == 0.0
    assert all(isinstance(value, float) for value in features.values())
    with pytest.raises(ValueError):
        text_features("...")


def test_text_features_syntax():
    """Синтаксические признаки - разбора ruSyntax, без syntax их нет"""
    features = text_features(text)
    syntax = {key: value for key, value in features.items() if key.startswith("syntax_")}
    assert len(syntax) == len(SYNTAX_STATS_DESC)
    assert syntax["syntax_clauses_per_sent"] == SyntaxStats(parse_document(text)).clauses_per_sent
    assert {key: value for key, value in features.items() if key not in syntax} == pytest.approx(
        text_features(text, syntax=False), nan_ok=True
    )
    with pytest.raises(ParameterError, match=r"^Параметр syntax должен быть логическим"):
        text_features(text, syntax="да")


@pytest.mark.parametrize("separator", ["\n\n", "\n"])
def test_text_features_syntax_sentences(separator):
    """Предложения разбора - те же, что у остальных групп, и через пустую строку, и через
    перевод строки"""
    dialogue = separator.join(["— Ты пришел?", "— Пришел.", "— Ну и хорошо."])
    assert text_features(dialogue)["syntax_clauses_per_sent"] == 1.0


def test_text_features_blank_lines():
    """Абзац без точки - отдельное предложение, как в SentsExtractor"""
    features = text_features("Итоги без точки\n\nВсе на месте. Идем дальше.")
    assert features["sents_mean"] == pytest.approx(8 / 3)


def test_sentence_rhythm():
    rhythm = sentence_rhythm([4, 8, 2, 7])
    assert rhythm["sents_mean"] == 5.25
    assert rhythm["sents_std"] == pytest.approx(np.std([4, 8, 2, 7], ddof=1))
    assert rhythm["sents_cv"] == pytest.approx(rhythm["sents_std"] / 5.25)
    centered = np.array([4, 8, 2, 7]) - 5.25
    assert rhythm["sents_autocorr"] == pytest.approx(
        (centered[:-1] * centered[1:]).sum() / (centered**2).sum()
    )
    assert sentence_rhythm([5, 5, 5])["sents_std"] == 0
    assert isnan(sentence_rhythm([5, 5, 5])["sents_autocorr"])
    assert isnan(sentence_rhythm([3])["sents_std"])
    assert isnan(sentence_rhythm([3, 4])["sents_autocorr"])
    assert all(isnan(value) for value in sentence_rhythm([]).values())


def test_text_features_lowercase_diversity():
    assert text_features("Кот спал. кот ел. КОТ сидел.")["diversity_ttr"] == 4 / 6


def test_compare_corpora_short_texts():
    with pytest.raises(
        SourceError, match=r"Корпус Чехов: .* 1000 и более слов: уменьшите window$"
    ):
        compare_corpora(["Кот спал."], ["Пёс ел."], labels=("Чехов", "Толстой"))
    with pytest.raises(SourceError, match=r"нет окна из 3 и более слов: уменьшите min_words$"):
        corpus_features(["Кот спал."], window=5, min_words=3)
    with pytest.raises(SourceError, match=r"Корпус Толстой: .*отсутствуют слова"):
        compare_corpora([" ".join(["кот"] * 1000)], ["...", ""], labels=("Чехов", "Толстой"))


def test_corpus_features_skip_the_texts_without_words():
    """В тексте из чисел есть слова для окон, но не для статистик"""
    table = corpus_features(["Кот спал.", "!!!", "10/10", "#1", "Шёл дождь."], window=None)
    assert list(table.index) == [(0, 0), (4, 0)]
    with pytest.raises(SourceError, match="отсутствуют слова"):
        corpus_features(["10/10", "5"], window=None)
    compared = compare_corpora(["Кот спал.", "10/10"], ["Шёл дождь."], window=None, n_bootstrap=10)
    assert compared.loc["basic_p_long_words", ["n_texts_A", "n_texts_B"]].tolist() == [1, 1]


def test_corpus_features():
    table = corpus_features([text, "Кот спал."], window=8)
    assert table.index.names == ["text", "window"]
    assert list(table.index) == [(0, 0), (0, 1), (0, 2)]
    assert list(corpus_features([text, "Кот спал."], window=8, min_words=1).index)[-1] == (1, 0)
    assert "morph_pos_NOUN" in table.columns
    assert table.dtypes.eq(float).all()
    custom = corpus_features([text], window=None, features=lambda t: {"length": len(t)})
    assert custom.loc[(0, 0), "length"] == len(text)
    assert corpus_features([text, "..."], window=None).shape[0] == 1
    with pytest.raises(ValueError):
        corpus_features(["...", ""])


def test_compare_corpora():
    result = compare_corpora(
        short, long, window=None, labels=("короткие", "длинные"), n_bootstrap=200
    )
    columns = [
        column.replace("_a", "_короткие").replace("_b", "_длинные")
        for column in COMPARISON_COLUMNS
    ]
    assert list(result.columns) == columns
    row = result.loc["sents_mean"]
    assert row["mean_короткие"] < row["mean_длинные"]
    assert row["cliff_delta"] == -1.0
    assert row["auc"] == 0.0
    assert (
        row["ci_high"] <= row["median_diff"] <= row["ci_low"]
        or row["ci_low"] <= row["median_diff"] <= row["ci_high"]
    )
    assert row["n_короткие"] == 3 and row["n_длинные"] == 3
    assert result["n_короткие"].dtype.kind == "i"
    assert result["cliff_delta"].abs().dropna().is_monotonic_decreasing
    assert (result["p_holm"].dropna() >= result["p_value"].dropna()).all()
    assert result.index[0] == "sents_mean" or abs(result.iloc[0]["cliff_delta"]) == 1.0
    assert result["cliff_delta"].isna().sum() == result["u"].isna().sum()
    assert result.loc["sents_std", "n_длинные"] == 0
    assert np.isfinite(result.drop(columns=["p_holm"]).dropna()).all().all()
    undefined = result[result["cliff_delta"].isna()]
    assert list(undefined.index) == list(result.index[-len(undefined) :])


def test_compare_corpora_rare_values():
    a = ["Ах, кот спал. Ох, пёс ел. Эх, дождь шёл. Кот встал."] * 3
    b = ["Кот спал. Пёс ел. Дождь шёл. Кот встал. Пёс лёг."] * 3
    row = compare_corpora(a, b, window=None, n_bootstrap=10).loc["morph_pos_INTJ"]
    assert row["mean_A"] == pytest.approx(3 / 11)
    assert row["mean_B"] == 0.0
    assert row["cliff_delta"] == 1.0
    assert (row["n_A"], row["n_B"]) == (3, 3)


def test_compare_corpora_options():
    lengths = lambda t: {"length": float(len(t)), "constant": 1.0}  # noqa: E731
    result = compare_corpora(short, long, window=None, features=lengths, n_bootstrap=50, seed=1)
    assert list(result.index) == ["length", "constant"]
    assert result.loc["length", "cliff_delta"] == -1.0
    assert isnan(result.loc["constant", "cohen_d"])
    assert result.loc["constant", "cliff_delta"] == 0.0
    repeated = compare_corpora(short, long, window=None, features=lengths, n_bootstrap=50, seed=1)
    assert result.equals(repeated)
    windowed = compare_corpora(short, long, window=5, features=lengths, n_bootstrap=50)
    assert windowed.loc["length", "n_A"] > 3
    with pytest.raises(ValueError):
        compare_corpora(short, long, features=lengths, n_bootstrap=0)
    with pytest.raises(ValueError):
        compare_corpora(["..."], long, features=lengths)
    single = compare_corpora(short[:1], long, window=None, features=lengths, n_bootstrap=50)
    assert isnan(single.loc["length", "cliff_delta"])
    assert (single.loc["length", "n_A"], single.loc["length", "n_B"]) == (1, 3)


def test_min_words_above_window():
    """Окно не длиннее window, и min_words больше окна не оставил бы ни одного окна"""
    with pytest.raises(
        ParameterError, match=r"^Наименьшее число слов в окне не может быть больше окна$"
    ):
        split_windows(text, window=5, min_words=6)
    assert split_windows(text, window=None, min_words=100) == []


def test_text_features_readability_without_numbers():
    """Удобочитаемость признаков - как у ReadabilityStats: числа не считаются словами"""
    text = "В 2026 году было 1250000 читателей. Они прочитали 15 книг за 3 дня. Это много."
    features = text_features(text)
    assert features["readability_flesch_kincaid_grade"] == pytest.approx(
        ReadabilityStats(text).flesch_kincaid_grade
    )


def test_texts_of_words():
    """Список слов вместо текста - сообщение называет элемент корпуса, а не корпус"""
    with pytest.raises(
        SourceTypeError, match=r"^Элемент параметра a должен быть текстом, а не list"
    ):
        compare_corpora([["кот", "спит"]], ["Пес лает"])


def test_windows_of_russian():
    """Окна обеих функций не делят число с пробелом, наращение и слово с дефисом"""
    windows = []

    def features(window):
        windows.append(window)
        return {"chars": len(window)}

    texts = ["Цена 1 000 руб. за 3-й том. Кто-то пришел из-за угла."]
    expected = ["Цена 1 000", "руб. за", "3-й том.", "Кто-то пришел", "из-за угла."]
    options = {"window": 2, "min_words": 1, "features": features}
    compare_corpora(texts, ["Кот спит."], n_bootstrap=10, **options)
    assert windows == [*expected, "Кот спит."]
    windows.clear()
    corpus_features(texts, **options)
    assert windows == expected
