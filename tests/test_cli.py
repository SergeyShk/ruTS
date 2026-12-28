"""Команда ruts и HTML-отчет"""

import json
import re
import runpy
import sys
from importlib.metadata import entry_points, version
from importlib.util import find_spec

import anyts
import pytest
from anyts.constants import CLI_TEXTS as CORE_CLI_TEXTS, REPORT_TEXTS as CORE_REPORT_TEXTS

import ruts
from ruts import StyleStats, SyntaxStats
from ruts.cli import Command
from ruts.constants import _RU_CLI_TEXTS, _RU_REPORT_TEXTS
from ruts.datasets import FreqDict, StressDict
from ruts.exceptions import DatasetNotFoundError
from ruts.report import STATS_CLASSES, Report

TEXT = "Кот спит на окне. Пёс громко лает во дворе.\n\nПтица поёт в саду. Нет, не поёт!"


def by_source(out: str) -> dict:
    """Статистики записей JSON команды по источнику"""
    return {record["source"]: record["stats"] for record in json.loads(out)}


@pytest.fixture
def text_file(tmp_path):
    path = tmp_path / "текст.txt"
    path.write_text(TEXT, encoding="utf-8")
    return str(path)


def finite(stats):
    return {
        key: None if isinstance(value, float) and value != value else value
        for key, value in stats.items()
    }


def test_json_is_the_flat_statistics(capsys, text_file, default_dictionaries):
    """JSON - get_stats(flat=True) каждого класса по умолчанию, nan - null"""
    assert Command().run(["stats", "-f", "json", text_file]) == 0
    found = by_source(capsys.readouterr().out)[text_file]
    assert list(found) == list(STATS_CLASSES)
    for name, cls in STATS_CLASSES.items():
        assert found[name] == finite(cls(TEXT).get_stats(flat=True)), name


def test_default_classes(capsys):
    """Без --stats считаются классы отчета: стиховедческие статистики - только по имени"""
    command = Command()
    assert command.run(["stats", "--help"]) == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert f"по умолчанию {', '.join(STATS_CLASSES)}" in help_text
    assert list(command.stats_classes) == [*STATS_CLASSES, "verse"]
    assert command.run(["stats", "-p", "sentences", "-s", "verse"]) == 2
    assert "verse не считает части sentences" in capsys.readouterr().err


def test_parts(capsys, text_file, default_dictionaries):
    """Части без --stats - классы по умолчанию, которые их считают; verse - по имени"""
    assert Command().run(["stats", "-p", "sentences", "-f", "json", text_file]) == 0
    found = by_source(capsys.readouterr().out)[text_file]
    assert list(found) == [name for name in STATS_CLASSES if name not in {"diversity", "cohesion"}]
    assert [record["n_words"] for record in found["basic"]] == [4, 5, 4, 3]
    argv = ["stats", "-p", "paragraphs", "-f", "json", "-s", "verse", text_file]
    assert Command().run(argv) == 0
    assert [
        record["n_lines"] for record in by_source(capsys.readouterr().out)[text_file]["verse"]
    ] == [1, 1]


def test_report(tmp_path, text_file, default_dictionaries):
    """Отчет открывается без сети: ни скриптов, ни внешних ресурсов; заголовки - русские"""
    output = tmp_path / "отчет.html"
    assert Command().run(["report", "-t", "Пример", "-o", str(output), text_file]) == 0
    page = output.read_text(encoding="utf-8")
    assert page.startswith('<!DOCTYPE html>\n<html lang="ru">')
    assert not re.search(r"<script|<link|<img|(src|href)=\"(https?:)?//", page)
    for heading in ("Базовые статистики", "Предложения", "Подсветка текста"):
        assert f">{heading}<" in page
    assert (">Графики<" in page) is (find_spec("matplotlib") is not None)
    assert "Водность (%)" in page


def test_syntax(capsys, text_file, default_dictionaries):
    """Синтаксис - разбором ruSyntax; классы рядом с ним считают тот же документ без разметки,
    как строку"""
    assert Command().run(["stats", "-s", "style,syntax", "-f", "json", text_file]) == 0
    found = by_source(capsys.readouterr().out)[text_file]
    assert found["syntax"] == finite(SyntaxStats(TEXT).get_stats(flat=True))
    assert found["style"] == finite(StyleStats(TEXT).get_stats(flat=True))
    assert (
        Command().run(["stats", "-s", "syntax", "-p", "sentences", "-f", "json", text_file]) == 0
    )
    rows = by_source(capsys.readouterr().out)[text_file]["syntax"]
    assert [row["tree_depth"] for row in rows] == list(SyntaxStats.by_parts(TEXT)["tree_depth"])


def test_report_syntax(default_dictionaries):
    """Синтаксис - в отчете по умолчанию, остальные классы - как у строки"""
    report = Report(TEXT)
    assert report.stats["syntax"].get_stats() == SyntaxStats(TEXT).get_stats()
    assert report.stats["style"].get_stats() == StyleStats(TEXT).get_stats()
    assert ">Синтаксические статистики<" in report.to_html()


def test_report_of_verse(capsys, text_file, default_dictionaries):
    """Стиховедческие статистики - в отчете только по имени, со своим заголовком"""
    assert Command().run(["report", "-s", "basic", text_file]) == 0
    assert ">Стиховедческие статистики<" not in capsys.readouterr().out
    assert Command().run(["report", "-s", "basic,verse", text_file]) == 0
    assert ">Стиховедческие статистики<" in capsys.readouterr().out


def test_missing_dictionary(capsys, text_file, tmp_path, monkeypatch):
    """Класс без загруженного словаря пропускается с подсказкой команды загрузки"""
    monkeypatch.setattr(FreqDict, "default_dir", tmp_path)
    assert Command().run(["stats", "-s", "basic,lexical", "-f", "json", text_file]) == 1
    out, err = capsys.readouterr()
    assert list(by_source(out)[text_file]) == ["basic"]
    assert "lexical: Набор данных freq2011 не обнаружен" in err
    assert "ruts download freq2011" in err


@pytest.mark.parametrize("dataset", [FreqDict, StressDict], ids=lambda dataset: dataset.__name__)
def test_command_of_the_missing_dictionary(dataset, tmp_path, monkeypatch):
    """Команда из сообщения словаря есть среди наборов ruts download"""
    monkeypatch.setattr(dataset, "default_dir", tmp_path)
    with pytest.raises(DatasetNotFoundError) as error:
        dataset().check_data()
    name = re.search(r"ruts download (\w+)", str(error.value))[1]
    assert Command().datasets[name] is dataset


def test_datasets():
    command = Command()
    assert list(command.datasets) == ["freq2011", "stress_dict"]
    assert command.run(["download", "freq"]) == 2


def test_version_and_file_errors(capsys, tmp_path):
    """--version называет версии ruTS, ядра, anySeg и поставщиков, ошибки файлов - по-русски"""
    assert Command().run(["--version"]) == 0
    assert capsys.readouterr().out == (
        f"ruts {ruts.__version__} (anyTS {anyts.__version__}, anySeg {version('anyseg')}, "
        f"ruMorph {version('rumorph')}, ruSyntax {version('rusyntax')})\n"
    )
    missing = str(tmp_path / "нет.txt")
    assert Command().run(["stats", missing, str(tmp_path)]) == 1
    assert capsys.readouterr().err.splitlines() == [
        f"ruts: {missing}: нет такого файла или каталога",
        f"ruts: {tmp_path}: это каталог",
    ]


@pytest.mark.core_sync
def test_texts_are_translated():
    """Русские тексты команды и отчета полны: новый ключ ядра не выйдет по-английски"""
    assert set(_RU_CLI_TEXTS) == set(CORE_CLI_TEXTS)
    assert set(_RU_REPORT_TEXTS) == set(CORE_REPORT_TEXTS)


def test_entry_points(monkeypatch, capsys):
    """Команда ruts - точка входа пакета и python -m ruts"""
    (script,) = entry_points(group="console_scripts", name="ruts")
    assert script.value == "ruts.cli:main"
    monkeypatch.setattr(sys, "argv", ["ruts", "--help"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("ruts", run_name="__main__")
    assert exit_info.value.code == 0
    assert "Статистики русских текстов" in capsys.readouterr().out
