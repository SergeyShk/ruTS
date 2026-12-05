"""ruTS без extra viz: тесты не импортируют ни matplotlib, ни graphviz и идут и там, где их нет"""

import inspect
import subprocess
import sys

import pytest

import ruts.visualizers
from ruts import BasicStats
from ruts.cli import Command
from ruts.exceptions import MissingDependencyError
from ruts.report import Report

TEXT = "Кот спит. Пёс лежит на ковре."
# Функции пакета, которые не рисуют
NOT_PLOTS = {"highlight", "sentence_lengths"}


@pytest.fixture
def no_viz(monkeypatch):
    for package in ("matplotlib", "graphviz"):
        monkeypatch.setitem(sys.modules, package, None)


def plots():
    return [
        name
        for name in ruts.visualizers.__all__
        if inspect.isfunction(getattr(ruts.visualizers, name)) and name not in NOT_PLOTS
    ]


@pytest.mark.parametrize("name", plots())
def test_plot_without_viz(no_viz, name):
    plot = getattr(ruts.visualizers, name)
    required = [
        parameter
        for parameter in inspect.signature(plot).parameters.values()
        if parameter.default is inspect.Parameter.empty
        and parameter.kind is not inspect.Parameter.VAR_KEYWORD
    ]
    with pytest.raises(
        MissingDependencyError, match=r"^Для графиков нужен \w+: установите extra viz$"
    ):
        plot(*[None] * len(required))


def test_report_without_plots(no_viz):
    page = Report(TEXT, stats_classes={"basic": BasicStats}).to_html()
    assert "<svg" not in page and "Графики" not in page


def test_command_without_viz(no_viz, tmp_path):
    source, page = tmp_path / "text.txt", tmp_path / "text.html"
    source.write_text(TEXT, encoding="utf-8")
    assert Command().run(["stats", "-s", "basic", str(source)]) == 0
    assert Command().run(["report", "-s", "basic", str(source), "-o", str(page)]) == 0
    assert "<svg" not in page.read_text(encoding="utf-8")


def test_every_module_imports_without_viz():
    """Ни один модуль не импортирует matplotlib или graphviz при своем импорте"""
    code = (
        "import importlib, pkgutil, sys\n"
        "sys.modules.update(matplotlib=None, graphviz=None, mpl_toolkits=None)\n"
        "import ruts, ruts.corpus, ruts.visualizers\n"
        "names = [info.name for info in pkgutil.walk_packages(ruts.__path__, 'ruts.')]\n"
        "for name in names:\n"
        "    importlib.import_module(name)\n"
        "for package in (ruts.corpus, ruts.visualizers):\n"
        "    for name in package.__all__:\n"
        "        getattr(package, name)\n"
        "print('ruts.visualizers.sentences' in names)\n"
    )
    found = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, check=True, text=True
    )
    assert found.stdout == "True\n"
