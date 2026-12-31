import importlib
import importlib.metadata
import importlib.util
import inspect
import pickle
import pkgutil
import re
import shutil
import subprocess
import sys
import time
import tomllib
import zipfile
from pathlib import Path
from types import MappingProxyType, ModuleType
from unittest.mock import MagicMock

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

import ruts
from ruts.basic_stats import punctuation_profile
from ruts.corpus import sentence_rhythm, split_windows
from ruts.diversity_stats import calc_ttr, calc_windowed, check_params
from ruts.phon_stats import (
    calc_alliteration,
    calc_assonance,
    calc_consonant_clusters,
    calc_cv_entropy,
    calc_hiatus,
)
from ruts.readability_stats import calc_reading_time, scale_level
from ruts.style_stats import (
    calc_classic_nausea,
    calc_parentheticals,
    calc_verbal_nouns,
    expand_phrases,
    find_verbal_nouns,
)
from ruts.utils import get_document
from ruts.visualizers.highlight import HighlightedText, find_cliches

ROOT = Path(__file__).parents[1]
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
PROJECT = PYPROJECT["project"]
VERSION = Version(PROJECT["version"])
# Последний релиз: сама версия, а у dev-версии - предыдущая
RELEASE = Version(
    re.search(
        r"^version: (\S+)$", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), re.MULTILINE
    )[1]
)
# Публичные имена пакета: переезды не должны терять ни одного
PACKAGE_NAMES = {
    "BasicStats",
    "CharNgramsExtractor",
    "CohesionStats",
    "DataFileError",
    "DatasetNotFoundError",
    "DiversityStats",
    "DownloadError",
    "LexicalStats",
    "MissingDependencyError",
    "MorphStats",
    "ParameterError",
    "PhonStats",
    "ReadabilityStats",
    "RutsError",
    "SentsExtractor",
    "SourceError",
    "SourceTypeError",
    "StyleStats",
    "SyntaxStats",
    "UnknownStatError",
    "VerseStats",
    "WordsExtractor",
    "__version__",
    "parse_document",
}
SUBPACKAGE_NAMES = {
    "corpus": {
        "Collocation",
        "Concordance",
        "Dispersion",
        "Keyword",
        "ZetaScore",
        "bootstrap_median_diff",
        "calc_cliff_delta",
        "calc_cohen_d",
        "collocations",
        "compare_corpora",
        "compare_features",
        "corpus_features",
        "delta",
        "delta_profiles",
        "dispersion",
        "format_kwic",
        "frequency_table",
        "function_words_profile",
        "holm_correction",
        "keyness",
        "kilgarriff_chi2",
        "kwic",
        "mendenhall_curve",
        "mendenhall_distance",
        "print_kwic",
        "sentence_rhythm",
        "split_windows",
        "text_features",
        "z_scores",
        "zeta",
    },
    "datasets": {
        "FreqDict",
        "PoetryCorpus",
        "RussianLiterature",
        "SovChLit",
        "StalinWorks",
        "StressDict",
        "TextsByGrade",
    },
    "visualizers": {
        "Highlight",
        "HighlightedText",
        "collocation_network",
        "dendrogram_plot",
        "dispersion_plot",
        "fingerprinting",
        "frequency_spectrum_plot",
        "heaps_plot",
        "highlight",
        "keyness_plot",
        "mds_plot",
        "mendenhall_plot",
        "pca_plot",
        "sentence_lengths",
        "sentence_lengths_plot",
        "wordtree",
        "zipf",
        "zipf_theory",
    },
}


def test_package_names():
    assert set(ruts.__all__) >= PACKAGE_NAMES
    assert all(hasattr(ruts, name) for name in PACKAGE_NAMES | set(ruts.__all__))


@pytest.mark.parametrize("name", SUBPACKAGE_NAMES)
def test_subpackage_names(name):
    module = importlib.import_module(f"ruts.{name}")
    assert set(module.__all__) >= SUBPACKAGE_NAMES[name]
    assert module.__all__ == sorted(module.__all__)
    assert all(hasattr(module, attr) for attr in module.__all__)


# Модули библиотеки и модули ядра, на которых они построены
CORE_MODULES = {
    "ruts": "anyts",
    "ruts.exceptions": "anyts.exceptions",
    "ruts.utils": "anyts.utils",
    "ruts.extractors": "anyts.extractors",
    "ruts.diversity_stats": "anyts.diversity_stats",
    "ruts.cohesion_stats": "anyts.cohesion_stats",
    "ruts.syntax_stats": "anyts.syntax_stats",
    "ruts.style_stats": "anyts.style_stats",
    "ruts.lexical_stats": "anyts.lexical_stats",
    "ruts.morph_stats": "anyts.morph_stats",
    "ruts.corpus": "anyts.corpus",
    "ruts.corpus.collocations": "anyts.corpus.collocations",
    "ruts.corpus.dispersion": "anyts.corpus.dispersion",
    "ruts.corpus.keyness": "anyts.corpus.keyness",
    "ruts.corpus.stylometry": "anyts.corpus.stylometry",
    "ruts.corpus.compare": "anyts.corpus.compare",
    "ruts.corpus.kwic": "anyts.corpus.kwic",
    "ruts.basic_stats": "anyts.basic_stats",
    "ruts.readability_stats": "anyts.readability_stats",
    "ruts.unadapted_readability_stats": "anyts.unadapted_readability_stats",
    "ruts.phon_stats": "anyts.phon_stats",
    "ruts.datasets.dataset": "anyts.datasets",
    "ruts.visualizers": "anyts.visualizers",
    "ruts.visualizers.highlight": "anyts.visualizers.highlight",
}
# Имена ядра, которые модуль библиотеки определяет сам: подклассы с русскими крючками,
# обертки с русскими умолчаниями, русские описания, подписи и настройки
RUSSIAN = {
    "ruts": {"CharNgramsExtractor", "DiversityStats", "SentsExtractor", "WordsExtractor"},
    "ruts.utils": {"find_phrases", "takes_word", "takes_words"},
    "ruts.extractors": {
        "CharNgramsExtractor",
        "NUMBER_PATTERN",
        "SentsExtractor",
        "WordsExtractor",
    },
    "ruts.diversity_stats": {
        "DIVERSITY_STATS_DESC",
        "DiversityStats",
        "calc_windowed",
        "check_params",
        "calc_alpha2",
        "calc_baayen_p",
        "calc_brunet_w",
        "calc_burstiness",
        "calc_cttr",
        "calc_dttr",
        "calc_dugast_k",
        "calc_entropy",
        "calc_evenness",
        "calc_frequency_spectrum",
        "calc_gini_simpson_index",
        "calc_hapax_index",
        "calc_hapax_ratio",
        "calc_hdd",
        "calc_heaps_beta",
        "calc_herdan_vm",
        "calc_httr",
        "calc_inverse_simpson_index",
        "calc_mamtld",
        "calc_mattr",
        "calc_michea_m",
        "calc_msttr",
        "calc_mtld",
        "calc_mtldw",
        "calc_mttr",
        "calc_orlov_z",
        "calc_perplexity",
        "calc_rttr",
        "calc_sichel_s",
        "calc_simpson_index",
        "calc_sttr",
        "calc_ttr",
        "calc_yule_i",
        "calc_yule_k",
        "calc_zipf_alpha",
        "fit_heaps",
        "fit_zipf_mandelbrot",
        "vocabulary_growth",
    },
    "ruts.cohesion_stats": {
        "COHESION_STATS_DESC",
        "CohesionStats",
        "SentsExtractor",
        "calc_forward_overlap",
        "calc_overlap",
        "calc_overlaps",
        "calc_proportional_overlap",
        "calc_repetition",
        "count_given",
        "dominant",
    },
    "ruts.syntax_stats": {
        "SYNTAX_STATS_DESC",
        "SyntaxStats",
        "base_dep",
        "calc_coordination_chains",
        "calc_dependency_distances",
        "calc_modifier_chains",
        "calc_tree_depth",
        "calc_valency",
        "count_children",
        "count_noun_modifiers",
        "dependency_triples",
        "get_children",
        "get_phrase",
        "get_words",
        "has_agent",
        "is_agentless",
        "is_clause_head",
        "is_infinitive_clause",
        "is_infinitive_clause_head",
        "is_parenthetical_parataxis",
        "is_participle_clause",
        "is_passive",
        "is_predicate",
        "is_prep_complement",
        "is_root",
        "is_subordinate_clause_head",
        "is_subordinating_mark",
        "phrase_len",
        "subtree_len",
        "takes_word",
        "takes_words",
        "calc_edit_distance",
        "calc_multiset_similarity",
    },
    "ruts.style_stats": {
        "STYLE_STATS_DESC",
        "StyleStats",
        "document_words",
        "WordsExtractor",
        "calc_academic_nausea",
        "calc_keyword_density",
        "calc_parentheticals",
        "calc_phrase_density",
        "calc_water",
        "calc_zipf_naturalness",
        "check_params",
        "find_nausea_words",
        "find_parentheticals",
        "calc_classic_nausea",
        "calc_spam",
    },
    "ruts.lexical_stats": {"LEXICAL_STATS_DESC", "LexicalStats", "calc_surprisal", "is_number"},
    "ruts.morph_stats": {"MorphStats"},
    # Корпусные функции - с русскими сообщениями (with_core_messages)
    "ruts.corpus": {
        "bootstrap_median_diff",
        "calc_cliff_delta",
        "calc_cohen_d",
        "check_comparison_params",
        "check_keyness_params",
        "collocations",
        "compare_corpora",
        "compare_features",
        "corpus_features",
        "delta",
        "delta_profiles",
        "dispersion",
        "format_kwic",
        "frequency_table",
        "holm_correction",
        "keyness",
        "kilgarriff_chi2",
        "kwic",
        "mendenhall_curve",
        "mendenhall_distance",
        "print_kwic",
        "rolling_delta",
        "sentence_rhythm",
        "split_windows",
        "z_scores",
        "zeta",
        "zeta_segments",
    },
    "ruts.corpus.collocations": {"collocations"},
    "ruts.corpus.dispersion": {"dispersion"},
    "ruts.corpus.keyness": {"check_keyness_params", "keyness"},
    "ruts.corpus.stylometry": {
        "delta",
        "delta_profiles",
        "frequency_table",
        "kilgarriff_chi2",
        "mendenhall_curve",
        "mendenhall_distance",
        "rolling_delta",
        "z_scores",
        "zeta",
        "zeta_segments",
    },
    "ruts.corpus.compare": {
        "CLOSING_MARKS",
        "OPENING_MARKS",
        "SYMMETRIC_MARKS",
        "bootstrap_median_diff",
        "compare_corpora",
        "corpus_features",
        "calc_cliff_delta",
        "calc_cohen_d",
        "check_comparison_params",
        "compare_features",
        "REDUNDANT_FEATURES",
        "holm_correction",
        "sentence_rhythm",
        "split_windows",
    },
    "ruts.corpus.kwic": {"format_kwic", "kwic", "print_kwic"},
    "ruts.basic_stats": {
        "BASIC_STATS_DESC",
        "BasicStats",
        "document_words",
        "COMPLEX_SYL_FACTOR",
        "DASH_PATTERN",
        "LONG_WORD_LETTER_FACTOR",
        "NUMBER_PATTERN",
        "PUNCTUATION_MARKS",
        "SentsExtractor",
        "WordsExtractor",
        "count_punctuations",
        "dash_pattern",
    },
    "ruts.readability_stats": {
        "BasicStats",
        "GRADE_AGE_LEVELS",
        "LEVEL_NORM_BANDS",
        "POSTGRADUATE_LEVEL",
        "READABILITY_GRADE_STATS",
        "READABILITY_PRESETS",
        "READABILITY_STATS_DESC",
        "READING_EASE_GRADES",
        "READING_SPEED_NORMS",
        "READING_SPEED_WPM",
        "ReadabilityStats",
        "SMOG_COMPLEX_SYL_FACTOR",
        "calc_automated_readability_index",
        "calc_coleman_liau_index",
        "calc_consensus_grade",
        "calc_flesch_kincaid_grade",
        "calc_flesch_reading_ease",
        "calc_gunning_fog_index",
        "calc_lix",
        "calc_reading_time",
        "calc_rix",
        "calc_smog_index",
        "describe_level_norm",
        "flesch_reading_ease_to_grade",
        "grade_to_age",
        "level_norms",
        "scale_level",
    },
    "ruts.unadapted_readability_stats": {
        "BasicStats",
        "UNADAPTED_READABILITY_STATS_DESC",
        "UnadaptedReadabilityStats",
        "calc_dickes_steiwer",
        "calc_eflaw",
        "calc_elf",
        "calc_forcast",
        "calc_fucks",
        "calc_gulpease",
        "calc_linsear_write",
        "calc_powers_sumner_kearl",
        "calc_strain_index",
        "calc_wheeler_smith",
        "calc_wiener_sachtextformel",
    },
    "ruts.phon_stats": {
        "PHON_STATS_DESC",
        "PhonStats",
        "document_words",
        "WordsExtractor",
        "check_params",
        "cv_pattern",
        "calc_repetition_index",
    },
    "ruts.datasets.dataset": {
        "ArchiveDataset",
        "Dataset",
        "USER_AGENT",
        "check_limit",
        "download_file",
        "extract_archive",
        "fetch_archive",
        "length_filters",
        "name_filter",
        "substring_filter",
        "to_path",
        "year_filters",
    },
    "ruts.visualizers": {
        "HighlightedText",
        "collocation_network",
        "delta_histogram_plot",
        "dendrogram_plot",
        "dispersion_plot",
        "fingerprinting",
        "frequency_spectrum_plot",
        "heaps_plot",
        "keyness_plot",
        "mds_plot",
        "mendenhall_plot",
        "pca_plot",
        "rhythm_plot",
        "rolling_delta_plot",
        "sentence_lengths",
        "sentence_lengths_plot",
        "wordtree",
        "zeta_scatter_plot",
        "zipf",
        "zipf_theory",
    },
    "ruts.visualizers.highlight": {
        "HighlightedText",
        "calc_alliteration_runs",
        "find_alliteration",
        "find_complex_words",
        "find_connector_highlights",
        "find_long_sents",
        "find_phrase_highlights",
        "find_split_predicate_highlights",
        "get_doc_words",
    },
}


@pytest.mark.core_sync
@pytest.mark.parametrize(("library", "core"), CORE_MODULES.items())
def test_core_names(library, core):
    """Имя ядра в библиотеке - объект ядра, а не его копия"""
    library_module, core_module = importlib.import_module(library), importlib.import_module(core)
    # dir, а не vars: ленивый пакет ядра импортирует имена при первом обращении
    for name in dir(core_module):
        value = getattr(core_module, name)
        if (
            name.startswith("_")
            or isinstance(value, ModuleType)
            or not hasattr(library_module, name)
        ):
            continue
        own = getattr(library_module, name)
        if name in RUSSIAN.get(library, ()):
            assert own is not value, name
            assert not isinstance(value, type) or issubclass(own, value), name
        else:
            assert own is value, name


def test_core_wrappers_pickle():
    """Обертки функций ядра в модулях ruTS сохраняются pickle"""
    for info in pkgutil.walk_packages(ruts.__path__, "ruts."):
        if info.name.endswith("__main__"):
            continue
        for name, value in vars(importlib.import_module(info.name)).items():
            if not name.startswith("_") and hasattr(value, "__wrapped__"):
                assert pickle.loads(pickle.dumps(value)) is value, f"{info.name}.{name}"


TEXT_STATS = (
    "BasicStats",
    "ReadabilityStats",
    "DiversityStats",
    "MorphStats",
    "StyleStats",
    "PhonStats",
    "CohesionStats",
    "LexicalStats",
    "VerseStats",
    "UnadaptedReadabilityStats",
)


@pytest.fixture
def stats_options(freq_dict, stress_dict):
    """Параметры классов, которым нужны словари"""
    return {
        "LexicalStats": {"freq_dict": freq_dict},
        "VerseStats": {"stress_dict": stress_dict},
    }


@pytest.mark.parametrize("name", TEXT_STATS)
@pytest.mark.parametrize("text", ["", "   ", "?!"])
def test_no_words_message(name, text):
    """Текст без слов дает одно сообщение во всех классах, а не английское сообщение ядра"""
    with pytest.raises(ruts.SourceError, match=r"^В источнике данных отсутствуют слова$"):
        getattr(ruts, name)(text)


@pytest.mark.parametrize("name", TEXT_STATS)
def test_source_type_message(name):
    with pytest.raises(ruts.SourceTypeError, match=r"^Источник данных не может быть типа int$"):
        getattr(ruts, name)(5)


@pytest.mark.parametrize("name", ["BasicStats", "ReadabilityStats"])
def test_extractor_type_messages(name):
    stats = getattr(ruts, name)
    with pytest.raises(ruts.SourceTypeError, match=r"^Экстрактор предложений должен быть"):
        stats("Кот спит.", sents_extractor=5)
    with pytest.raises(ruts.SourceTypeError, match=r"^Экстрактор слов должен быть"):
        stats("Кот спит.", words_extractor=5)


@pytest.mark.parametrize(
    "name",
    [
        "BasicStats",
        "ReadabilityStats",
        "DiversityStats",
        "StyleStats",
        "PhonStats",
    ],
)
def test_no_words_after_the_words_extractor(name):
    """Экстрактор, отбросивший все слова текста, дает то же сообщение, что текст без слов"""
    extractor = ruts.WordsExtractor(stopwords=["в", "году"], filter_nums=True)
    with pytest.raises(ruts.SourceError, match=r"^В источнике данных отсутствуют слова$"):
        getattr(ruts, name)("В 2024 году.", words_extractor=extractor)


@pytest.mark.core_sync
def test_core_messages():
    """Русский словарь сообщений ядра полон: новый ключ ядра не выйдет по-английски"""
    from anyts.constants import MESSAGES

    from ruts.constants import _RU_CORE_MESSAGES, CORE_MESSAGES

    assert set(_RU_CORE_MESSAGES) == set(MESSAGES)
    assert CORE_MESSAGES == _RU_CORE_MESSAGES
    with pytest.raises(TypeError):
        CORE_MESSAGES["no_words"] = "Нет слов"  # type: ignore[index]
    for cls in (
        ruts.BasicStats,
        ruts.ReadabilityStats,
        ruts.DiversityStats,
        ruts.StyleStats,
        ruts.LexicalStats,
        ruts.PhonStats,
        ruts.SyntaxStats,
        ruts.CohesionStats,
        ruts.SentsExtractor,
        ruts.WordsExtractor,
        ruts.CharNgramsExtractor,
        HighlightedText,
    ):
        assert cls.messages is CORE_MESSAGES


def test_new_core_message_falls_back_to_english():
    """Ключ, добавленный патчем ядра, выходит по-английски, а проверка сообщений ядра проходит"""
    from anyts.constants import MESSAGES
    from anyts.utils import check_messages

    from ruts.constants import _RU_CORE_MESSAGES

    patched = MappingProxyType({**MESSAGES, "new_key": "New message"})
    merged = MappingProxyType({**patched, **_RU_CORE_MESSAGES})
    check_messages(merged, defaults=patched)
    assert merged["new_key"] == "New message"


@pytest.mark.parametrize(
    ("call", "match"),
    [
        (lambda: ruts.DiversityStats("Кот спит", mattr_window_len=0), r"^Размер окна должен быть"),
        (
            lambda: ruts.DiversityStats("Кот спит").windowed("ttr", window_len=0),
            r"^Размер окна должен быть",
        ),
        (
            lambda: ruts.ReadabilityStats("Кот спит.").describe("x"),
            r"^'?Неизвестная статистика: x",
        ),
        (lambda: ruts.BasicStats("Кот спит.", complex_syl_factor=0), r"^Наименьшее число слогов"),
        (lambda: calc_windowed(["кот"] * 5, calc_ttr, window_len=0), r"^Размер окна должен быть"),
        (lambda: check_params(mattr_window_len=0), r"^Размер окна должен быть"),
        (lambda: calc_reading_time(10, wpm=0), r"^Скорость чтения должна быть"),
        (lambda: ruts.WordsExtractor(ngram_range=(2, 1)), r"^Нижняя граница N-грамм больше"),
        (lambda: ruts.SentsExtractor(min_len=-1), r"^Границы длины предложения не могут"),
        (lambda: ruts.CharNgramsExtractor(n=0), r"^Длина N-граммы должна быть больше 0"),
        (lambda: split_windows("Кот спит", window=0), r"^Размер окна должен быть"),
        (
            lambda: split_windows("Кот спит", window=2, min_words=3),
            r"^Наименьшее число слов в окне не может",
        ),
        (lambda: sentence_rhythm([3, -1]), r"^Длины предложений не могут быть отрицательными"),
        (lambda: scale_level(float("nan"), []), r"^Параметр value должен быть конечным числом"),
        (lambda: punctuation_profile("Кот", n_words="5"), r"^Параметр n_words должен быть целым"),
    ],
)
def test_core_messages_in_russian(call, match):
    with pytest.raises(ValueError, match=match):
        call()


@pytest.mark.parametrize(
    ("call", "param"),
    [
        (lambda: calc_verbal_nouns([1]), "nouns"),
        (lambda: find_verbal_nouns([1]), "text"),
        (lambda: expand_phrases([1], []), "text"),
        (lambda: expand_phrases([], [1]), "phrases"),
        (lambda: find_cliches([], cliches=[1]), "phrases"),
        (lambda: calc_consonant_clusters([1]), "text"),
        (lambda: calc_hiatus([1]), "text"),
        (lambda: calc_cv_entropy([1]), "text"),
        (lambda: calc_alliteration([1]), "text"),
        (lambda: calc_assonance([1]), "text"),
        (lambda: calc_ttr([1]), "text"),
        (lambda: calc_classic_nausea([1]), "text"),
        (lambda: calc_parentheticals([1]), "text"),
    ],
)
def test_word_lists_in_russian(call, param):
    """Список слов функции ruTS, который не список строк, - русская ошибка"""
    with pytest.raises(
        TypeError, match=rf"^Параметр {param} должен быть списком строк, а не int$"
    ):
        call()


@pytest.mark.parametrize("name", [*TEXT_STATS, "SyntaxStats"])
def test_stats_interface(name):
    """Каждый класс статистик - подкласс Stats ядра с русскими сообщениями"""
    from anyts.stats import Stats

    from ruts.constants import CORE_MESSAGES

    stats_class = getattr(ruts, name)
    assert issubclass(stats_class, Stats)
    assert stats_class.messages is CORE_MESSAGES
    assert stats_class.stats_desc


@pytest.mark.parametrize("name", [*TEXT_STATS, "SyntaxStats"])
def test_stats_in_docstring(name):
    """Каждая метрика get_stats описана в разделе «Атрибуты» докстринга своего класса"""
    stats_class = getattr(ruts, name)
    attributes = re.search(r"Атрибуты:\n(.*?)\n\n", inspect.getdoc(stats_class), re.DOTALL)
    assert attributes is not None
    assert [key for key in stats_class.stats_desc if f" {key} (" not in attributes[1]] == []


@pytest.mark.parametrize("name", [*TEXT_STATS, "SyntaxStats"])
def test_docstring_attributes_exist(name, stats_options):
    """Каждое имя раздела «Атрибуты» докстринга класса - атрибут его объекта"""
    stats_class = getattr(ruts, name)
    attributes = re.search(r"Атрибуты:\n(.*?)\n\n", inspect.getdoc(stats_class), re.DOTALL)
    names = [
        attribute
        for line in re.findall(r"^    (\w+(?:,\s+\w+)*) \(", attributes[1], re.MULTILINE)
        for attribute in re.split(r",\s+", line)
    ]
    assert names
    options = {"BasicStats": {"normalize": True}, **stats_options}
    stats = stats_class("Кот спит в доме. Собака ест кость.", **options.get(name, {}))
    assert [attribute for attribute in names if not hasattr(stats, attribute)] == []


@pytest.mark.parametrize("name", [*TEXT_STATS, "SyntaxStats"])
def test_document_counts_as_its_string(name, stats_options):
    """Класс считает документ строки так же, как строку, с разбором и без него"""
    stats_class = getattr(ruts, name)
    options = stats_options.get(name, {})
    for text in (
        "Отчет, подготовленный комиссией, был утвержден вчера, и документы проверяются. "
        "Необходимо провести проверку использования средств.",
        "Дай же мне его, я ведь говорил. Ёлка из-за дома, и т. д. Потом он ушёл.\n\n"
        "А. С. Пушкин приехал в г. Псков 3-го числа.",
    ):
        expected = repr(stats_class(text, **options).get_stats(flat=True))
        for document in (ruts.parse_document(text), get_document(text)):
            assert repr(stats_class(document, **options).get_stats(flat=True)) == expected
        assert not any(document.column("upos"))


def _run(code: str) -> str:
    """Вывод кода в отдельном процессе, где ничего не импортировано заранее"""
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


@pytest.mark.parametrize(
    ("statement", "absent"),
    [
        ("import ruts", ("scipy", "pandas", "matplotlib")),
        ("from ruts.visualizers import highlight", ("pandas", "matplotlib")),
        ("from ruts.corpus import kwic", ("pandas", "matplotlib")),
    ],
)
def test_imports_are_light(statement, absent):
    loaded = _run(f"import sys\n{statement}\nprint(' '.join(sorted(sys.modules)))").split()
    assert not set(absent) & set(loaded)


def test_lazy_packages_export_their_names():
    for package in (ruts, ruts.corpus, ruts.visualizers):
        assert set(package.__all__) <= set(dir(package))
        assert all(getattr(package, name) is not None for name in package.__all__)
    assert callable(ruts.visualizers.highlight) and callable(ruts.corpus.kwic)


def test_version_fallback(monkeypatch):
    """Без метаданных пакета версия - 0.0.0"""

    def missing(name):
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", missing)
    try:
        assert importlib.reload(ruts).__version__ == "0.0.0"
    finally:
        monkeypatch.undo()
        importlib.reload(ruts)
    assert ruts.__version__ == str(VERSION)


def test_citation_version():
    """В CITATION.cff - версия пакета, а у dev-версии - последний релиз до нее"""
    if VERSION.is_devrelease:
        assert not RELEASE.is_prerelease and RELEASE < VERSION
    else:
        assert RELEASE == VERSION


@pytest.mark.skipif(VERSION.is_devrelease, reason="dev-версия может зависеть от dev-версий")
def test_release_requirements():
    """Релиз зависит только от выпущенных версий и ничего не берет с TestPyPI"""
    extras = PROJECT["optional-dependencies"].values()
    requirements = [*PROJECT["dependencies"], *(spec for extra in extras for spec in extra)]
    assert [spec for spec in requirements if ".dev" in spec] == []
    assert "sources" not in PYPROJECT["tool"]["uv"]


@pytest.mark.skipif(shutil.which("uv") is None, reason="колесо собирает uv")
def test_wheel_contents(tmp_path):
    subprocess.run(
        ["uv", "build", "--no-build-isolation", "--python", sys.executable, "-o", tmp_path, ROOT],
        capture_output=True,
        check=True,
    )
    (wheel,) = tmp_path.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    modules = {path.relative_to(ROOT).as_posix() for path in (ROOT / "ruts").rglob("*.py")}
    assert {"ruts/py.typed", *modules} <= names
    resources = [path.name for path in (ROOT / "ruts/resources").iterdir()]
    assert {f"ruts/resources/{name}" for name in resources if name[0] != "."} <= names
    # Архивы наборов загружаются, а не ставятся вместе с пакетом
    assert not any(name.startswith("ruts/datasets/data/") for name in names)


def test_license_of_the_resources():
    """Метаданные называют лицензии вшитых ресурсов и везут README, где они указаны"""
    readme = "ruts/resources/README.md"
    assert readme in PROJECT["license-files"]
    text = (ROOT / readme).read_text(encoding="utf-8")
    versions = sorted(set(re.findall(r"\[CC BY ([\d.]+)\]", text)))
    assert PROJECT["license"] == " AND ".join(["MIT", *(f"CC-BY-{v}" for v in versions)])


@pytest.mark.parametrize(
    ("page", "phrase"),
    [
        ("installation.md", "- {} и выше в пределах"),
        ("installation.en.md", "- {} or newer within"),
    ],
)
def test_installation_bounds(page, phrase):
    """Страница установки называет границы пакетов семейства"""
    text = (ROOT / "docs" / page).read_text(encoding="utf-8")
    bounds = re.findall(
        r"(anyts|anyseg|rumorph|rusyntax)>=([\w.]+),<(\d+)\.(\d+)",
        " ".join(PROJECT["dependencies"]),
    )
    assert len(bounds) == 4
    for name, lower, major, minor in bounds:
        stated = rf"\[`{name}`\]\(\S+\) {phrase.format(lower)} {major}\.{int(minor) - 1},"
        assert re.search(stated, text), name


def test_demo_gradio_version():
    """Space ставит Gradio по sdk_version, и она удовлетворяет требованию demo/requirements.txt"""
    readme = (ROOT / "demo" / "README.md").read_text(encoding="utf-8")
    sdk_version = re.search(r"^sdk_version: (\S+)$", readme, re.MULTILINE)[1]
    requirements = (ROOT / "demo" / "requirements.txt").read_text(encoding="utf-8").split("\n")
    (gradio,) = (Requirement(line) for line in requirements if line.startswith("gradio"))
    assert gradio.specifier.contains(sdk_version)


@pytest.fixture
def demo(monkeypatch, default_dictionaries):
    """Модуль демо, gradio подменен"""
    pytest.importorskip("matplotlib")
    monkeypatch.setitem(sys.modules, "gradio", MagicMock())
    spec = importlib.util.spec_from_file_location("ruts_demo", ROOT / "demo" / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demo_computes_its_examples(demo):
    for text in demo.EXAMPLES.values():
        result = demo.compute(text, demo.DEFAULT_LAYERS)
        assert result["text"] == text
        assert result["readable"] and not result["readability"].empty
        assert not result["markers"].empty
        assert '<span class="ruts-hl' in result["highlight"]
        assert len(demo.analyze(text, demo.DEFAULT_LAYERS)) == len(demo.outputs)


def test_demo_computes_other_texts(demo):
    """Текст без русских слов и текст с длинными рядами знаков"""
    result = demo.compute("Hello, world! 2024.", demo.DEFAULT_LAYERS)
    assert not result["readable"] and result["summary"] == demo.NO_WORDS_NOTE
    text = "Привет, " + "!?" * 5000 + " " + "_" * 5000 + " мир."
    start = time.perf_counter()
    result = demo.compute(text, [])
    assert time.perf_counter() - start < 10
    assert result["text"] == text
    for text in ("", " \n"):
        with pytest.raises(ValueError, match=r"^Вставьте текст для разбора$"):
            demo.compute(text, [])


def test_version_of_the_files():
    """Ноутбуки и их страницы просят минорную версию последнего релиза, шаблон issue показывает его"""
    major, minor = RELEASE.major, RELEASE.minor
    for notebook in sorted((ROOT / "examples").glob("*.ipynb")):
        text = notebook.read_text(encoding="utf-8")
        assert f"< ({major}, {minor})\\n" in text, notebook.name
        assert 'find_spec(\\"matplotlib\\") is None' in text, notebook.name
        assert f"ruts[viz]>={major}.{minor}" in text, notebook.name
        assert f"ruTS {major}.{minor} или новее" in text, notebook.name
    for page, phrase in (
        ("examples/README.md", "или новее"),
        ("docs/examples.md", "или новее"),
        ("docs/examples.en.md", "or newer"),
    ):
        assert f"ruTS {major}.{minor} {phrase}" in (ROOT / page).read_text(encoding="utf-8")
    template = ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml"
    assert f"ruts {RELEASE} (" in template.read_text(encoding="utf-8")
