"""Графики ядра подписываются и сообщают об ошибках по-русски, заданные подписи ложатся
поверх русских"""

from collections import Counter

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from ruts.corpus.keyness import Keyword
from ruts.exceptions import ParameterError
from ruts.visualizers import (
    collocation_network,
    delta_histogram_plot,
    dendrogram_plot,
    dispersion_plot,
    fingerprinting,
    frequency_spectrum_plot,
    heaps_plot,
    keyness_plot,
    mds_plot,
    mendenhall_plot,
    pca_plot,
    rhythm_plot,
    rolling_delta_plot,
    sentence_lengths,
    sentence_lengths_plot,
    wordtree,
    zeta_scatter_plot,
    zipf,
    zipf_theory,
)

matplotlib.use("Agg")

WORDS = ["мама", "мыла", "раму", "мама", "мыла", "мама"]
COUNTER = Counter(WORDS)
STRONG = [Keyword("кот", 3, 0, 1.0, 0.0, 1.0, 0.5, 1.0, 2.0)]
WEAK = [Keyword("пёс", 1, 3, 1.0, 0.0, 1.0, 0.5, 1.0, -2.0)]


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_russian_labels_by_default():
    ax = zipf(COUNTER)
    assert (ax.get_title(), ax.get_xlabel()) == ("Закон Ципфа", "Ранк слова")
    assert sentence_lengths_plot([3, 5, 4]).get_title() == "Длины предложений"


def test_labels_over_the_russian_ones():
    ax = zipf(COUNTER, labels={"title": "Ципф"})
    assert (ax.get_title(), ax.get_xlabel()) == ("Ципф", "Ранк слова")
    # labels можно передать и позиционно
    assert heaps_plot(WORDS, labels={"title": "Хипс"}).get_title() == "Хипс"
    with pytest.raises(ParameterError):
        zipf(COUNTER, labels={"unknown": "x"})
    with pytest.raises(ParameterError):
        zipf(COUNTER, labels="Ципф")


def test_keyness_legend():
    legend = keyness_plot(STRONG, WEAK).get_legend()
    assert [text.get_text() for text in legend.get_texts()] == [
        "целевой корпус",
        "эталонный корпус",
    ]
    legend = keyness_plot(STRONG, WEAK, labels=("свой", "чужой")).get_legend()
    assert [text.get_text() for text in legend.get_texts()] == ["свой", "чужой"]
    assert keyness_plot(STRONG, labels={"title": "Ключи"}).get_title() == "Ключи"
    with pytest.raises(ParameterError):
        keyness_plot(STRONG, WEAK, labels=("свой",))


@pytest.mark.parametrize(
    "name",
    [
        "zipf", "zipf_theory", "keyness_plot", "heaps_plot", "frequency_spectrum_plot",
        "pca_plot", "mds_plot", "dendrogram_plot", "mendenhall_plot", "rolling_delta_plot",
        "zeta_scatter_plot", "delta_histogram_plot",
    ],
)  # fmt: skip
def test_plots_pickle(name):
    """Обертка графика ядра - объект ruTS по своему пути: pickle ее находит"""
    import pickle

    import ruts.visualizers

    function = getattr(ruts.visualizers, name)
    assert pickle.loads(pickle.dumps(function)) is function


DISTANCES = pd.DataFrame([[0.0, 1.0], [1.0, 0.0]], index=["а", "б"], columns=["а", "б"])


@pytest.mark.parametrize(
    ("call", "match"),
    [
        (
            lambda: keyness_plot(STRONG, field="x"),
            r"^Неизвестное поле ключевого слова: x\. Доступные поля: \(",
        ),
        (lambda: collocation_network(123), r"^Ожидается список коллокаций, а не int$"),
        (lambda: dendrogram_plot(DISTANCES, method="x"), r"^Неизвестный метод объединения"),
        (lambda: rhythm_plot([], "x"), r"^Ритму нужна хотя бы одна строка$"),
        (lambda: heaps_plot(["кот"]), r"^Росту словаря нужно не меньше двух слов$"),
        (lambda: zipf(WORDS), r"^Справочник частотности слов должен быть объектом Counter"),
        (lambda: zipf(COUNTER, labels={"unknown": "x"}), r"^Неизвестные подписи: \['unknown'\]"),
        (lambda: wordtree([WORDS], "кот"), r"^Ключевое слово не найдено"),
        (lambda: fingerprinting([WORDS], x_size=10), r"^Половина ширины области визуализации"),
        (lambda: sentence_lengths_plot([3, 5], ax="x"), r"^Оси должны быть объектом Axes"),
        (lambda: sentence_lengths({"а": 1}), r"^Источник данных не может быть типа dict$"),
        (lambda: dispersion_plot(123, ["а"]), r"^Параметр words должен быть списком строк"),
        (lambda: pca_plot(123), r"^Параметр corpus должен быть словарем"),
        (lambda: mds_plot(123), r"^Расстояния должны быть DataFrame, а не int$"),
        (lambda: mendenhall_plot(123), r"^Параметр corpus должен быть словарем"),
        (lambda: rolling_delta_plot(123), r"^Расстояния должны быть DataFrame, а не int$"),
        (lambda: zeta_scatter_plot(123), r"^Сегменты должны быть DataFrame zeta_segments"),
        (lambda: delta_histogram_plot(123, {}), r"^Расстояния должны быть DataFrame, а не int$"),
        (lambda: frequency_spectrum_plot(123), r"^Параметр words должен быть списком строк"),
        (lambda: zipf_theory(0, 1), r"^Параметр size должен быть больше 0$"),
    ],
)
def test_messages_in_russian(call, match):
    with pytest.raises((TypeError, ValueError), match=match):
        call()
