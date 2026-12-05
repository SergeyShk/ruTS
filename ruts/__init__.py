# Russian Texts Statistics (ruTS)
#
# Copyright (C) 2019-2026
# Автор: Шкарин Сергей <kouki.sergey@gmail.com>
# URL: <https://github.com/SergeyShk/ruTS>

from importlib.metadata import PackageNotFoundError, version

from .basic_stats import BasicStats
from .cohesion_stats import CohesionStats
from .diversity_stats import DiversityStats
from .exceptions import (
    DataFileError,
    DatasetNotFoundError,
    DownloadError,
    MissingDependencyError,
    ParameterError,
    RutsError,
    SourceError,
    SourceTypeError,
    UnknownStatError,
)
from .extractors import CharNgramsExtractor, SentsExtractor, WordsExtractor
from .lexical_stats import LexicalStats
from .morph_stats import MorphStats
from .phon_stats import PhonStats
from .readability_stats import ReadabilityStats
from .style_stats import StyleStats
from .syntax_stats import SyntaxStats
from .unadapted_readability_stats import UnadaptedReadabilityStats
from .utils import parse_document
from .verse_stats import VerseStats

# Метаданные

try:
    __version__ = version("ruts")
except PackageNotFoundError:
    __version__ = "0.0.0"
__description__ = """Инструмент для извлечения статистик для текстов на русском языке.
Требует версию Python 3.11 и выше"""
__author__ = "Шкарин Сергей"
__author_email__ = "kouki.sergey@gmail.com"

__all__ = [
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
    "UnadaptedReadabilityStats",
    "UnknownStatError",
    "VerseStats",
    "WordsExtractor",
    "__version__",
    "parse_document",
]
