"""Страницы документации совпадают с кодом"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from anyts.testing import Pages, doctest_errors

import ruts
import ruts.datasets
from ruts.datasets.dataset import download_file
from tests.conftest import DATA

ROOT = Path(__file__).parent.parent
# Страницы, названные не по своему модулю
MODULES = {
    "document": "ruts.utils",
    "extractors": "ruts.extractors",
    "datasets/poetrycorpus": "ruts.datasets.poetry_corpus",
    "datasets/russianliterature": "ruts.datasets.russian_literature",
    "datasets/sovchlit": "ruts.datasets.sov_chrest_lit",
    "datasets/stalinworks": "ruts.datasets.stalin_works",
    "datasets/stressdict": "ruts.datasets.stress_dict",
    "datasets/textsbygrade": "ruts.datasets.texts_by_grade",
}
PAGES = Pages(ruts, ROOT / "docs", modules=MODULES)
TABS = {"Код": "Code", "Результат": "Result"}
_BLOCK = re.compile(r'^( *)```([^\n]*)\n(.*?)^\1```$|^ *=== "([^"]+)"$', re.MULTILINE | re.DOTALL)


def _pages_with_examples():
    """Страницы с примерами; перевод с теми же примерами и результатами второй раз не исполняется"""
    pages = {}
    for page in PAGES.pages:
        blocks = [
            (language, body, TABS.get(tab, tab))
            for _, language, body, tab in _BLOCK.findall(page.read_text(encoding="utf-8"))
            if language in ("", " python")
        ]
        if any(language for language, *_ in blocks):
            pages.setdefault(tuple(blocks), page)
    return list(pages.values())


EXAMPLES = _pages_with_examples()
RUN_EXAMPLES = """
import sys
from pathlib import Path

import matplotlib
from anyts.testing import example_errors

matplotlib.use("Agg")
page = Path(sys.argv[1])
tabs = ("Code", "Result") if page.name.endswith(".en.md") else ("Код", "Результат")
sys.exit("\\n".join(example_errors(page.read_text(encoding="utf-8"), tabs=tabs)) or None)
"""


@pytest.mark.core_sync
def test_signatures_match_the_code():
    assert PAGES.signature_errors() == []


# По русским страницам, чтобы страница без перевода тоже была ошибкой
RUSSIAN = [page for page in PAGES.pages if not page.name.endswith(".en.md")]


@pytest.mark.core_sync
@pytest.mark.parametrize("page", RUSSIAN, ids=lambda page: str(page.relative_to(PAGES.docs)))
def test_translations(page):
    assert PAGES.translation_errors(page.with_suffix(".en.md"), page) == []


@pytest.mark.parametrize("readme", ["README.md", "README.en.md"])
def test_readme_examples(readme):
    assert doctest_errors(ROOT / readme) == []


@pytest.fixture
def data_dir(page, pytestconfig):
    """Директория, где у страницы есть только архивы ее наборов: файлы извлекает ее download().
    Архивы не из репозитория загружаются один раз, в кэш pytest"""
    text = page.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        for name in ruts.datasets.__all__:
            if f"{name}(" not in text:
                continue
            dataset = getattr(ruts.datasets, name)
            archive = dataset.archive or dataset.filename
            source = DATA / archive
            if not source.is_file():
                source = pytestconfig.cache.mkdir("datasets") / archive
                download_file(dataset.url, source.parent, filename=archive)
            path = Path(folder) / dataset.default_dir.name
            path.mkdir(exist_ok=True)
            shutil.copy(source, path)
        yield folder


@pytest.mark.core_sync
@pytest.mark.examples
@pytest.mark.parametrize("page", EXAMPLES, ids=lambda page: str(page.relative_to(PAGES.docs)))
def test_examples(page, data_dir, tmp_path):
    # Своему интерпретатору не достаются модули, которые импортировали тесты
    completed = subprocess.run(
        [sys.executable, "-c", RUN_EXAMPLES, str(page)],
        capture_output=True,
        check=False,
        cwd=tmp_path,
        encoding="utf-8",
        env={**os.environ, "RUTS_DATA_DIR": data_dir},
    )
    assert completed.returncode == 0, completed.stderr
