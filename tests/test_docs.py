"""Страницы документации совпадают с кодом"""

from pathlib import Path

import pytest
from anyts.testing import Pages, doctest_errors

import ruts

ROOT = Path(__file__).parent.parent
# Страницы, названные не по своему модулю
MODULES = {
    "extractors": "ruts.extractors",
    "datasets/poetrycorpus": "ruts.datasets.poetry_corpus",
    "datasets/russianliterature": "ruts.datasets.russian_literature",
    "datasets/sovchlit": "ruts.datasets.sov_chrest_lit",
    "datasets/stalinworks": "ruts.datasets.stalin_works",
    "datasets/stressdict": "ruts.datasets.stress_dict",
    "datasets/textsbygrade": "ruts.datasets.texts_by_grade",
}
PAGES = Pages(ruts, ROOT / "docs", modules=MODULES)


@pytest.mark.core_sync
def test_signatures_match_the_code():
    assert PAGES.signature_errors() == []


ENGLISH = [page for page in PAGES.pages if page.name.endswith(".en.md")]


@pytest.mark.core_sync
@pytest.mark.parametrize("page", ENGLISH, ids=lambda page: str(page.relative_to(PAGES.docs)))
def test_translations(page):
    russian = page.with_name(page.name.replace(".en.md", ".md"))
    assert PAGES.translation_errors(page, russian) == []


@pytest.mark.parametrize("readme", ["README.md", "README.en.md"])
def test_readme_examples(readme):
    assert doctest_errors(ROOT / readme) == []
