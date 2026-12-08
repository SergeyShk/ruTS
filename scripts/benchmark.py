"""
Бенчмарк удобочитаемости ruTS против textstat и textacy на русских текстах

Точность класса - корреляция Спирмена оценки с классом, средняя абсолютная ошибка и медиана
отклонения от класса на окнах по 500 слов учебников корпуса Иванова (2022) и на школьных
текстах TextsByGrade; скорость - время каждой библиотеки на окнах учебников. Корпус
учебников и TextsByGrade загружаются в DIRECTORY при первом запуске. textstat, textacy и
модель spaCy не входят в зависимости ruTS - их ставит uv run --with.

Использование:
    uv run --with textstat==0.7.13 --with textacy==0.13.0 \\
        --with "ru_core_news_sm @ https://github.com/explosion/spacy-models/releases/download/ru_core_news_sm-3.8.0/ru_core_news_sm-3.8.0-py3-none-any.whl" \\
        python scripts/benchmark.py DIRECTORY
"""

import csv
import json
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

import numpy as np
import spacy
import textstat
from anyts.datasets import fetch_archive
from scipy.stats import spearmanr
from textacy.text_stats import readability

from ruts import ReadabilityStats
from ruts.corpus.compare import split_windows
from ruts.datasets import TextsByGrade

CORPUS_URL = (
    "https://cloud-api.yandex.net/v1/disk/public/resources/download?"
    + urllib.parse.urlencode(
        {"public_key": "https://disk.yandex.ru/d/SMTIGk8GLx64EA", "path": "/Code/text_books.zip"}
    )
)
CORPUS_SHA256 = "160f6a693a702aab43911bcbe7baca55663198f225bba3bc3ce27053b7ad832c"
WINDOW = 500
WINDOWS_PER_BOOK = 30
Scorer = Callable[[str], dict[str, float]]
SCORES = {
    "consensus": "сводный класс",
    "fk": "тест Флеша-Кинкайда",
    "fre": "индекс Флеша",
}


def textbook_windows(directory: Path) -> list[tuple[str, float]]:
    """Окна учебников с классом учебника: полные окна по 500 слов, до 30 равномерно по книге"""
    root = directory / "ivanov_2022" / "text_books"
    labels = root / "text_grades.csv"
    if not labels.exists():
        with urllib.request.urlopen(CORPUS_URL) as response:
            href = json.load(response)["href"]
        fetch_archive(href, directory / "ivanov_2022.zip", CORPUS_SHA256, True)
    files = {path.name: path for path in (root / "school_textbooks_ru_2022").rglob("*.txt")}
    windows = []
    with labels.open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            text = files[row["file_name"]].read_text(encoding="utf-8")
            parts = split_windows(text, window=WINDOW, min_words=None)
            count = min(len(parts), WINDOWS_PER_BOOK)
            windows += [
                (parts[i], float(row["grade"]))
                for i in np.linspace(0, len(parts) - 1, count).round().astype(int)
            ]
    return windows


def tools() -> dict[str, Scorer]:
    """Оценки класса и индекс Флеша каждой библиотеки"""
    textstat.set_lang("ru")
    nlp = spacy.load("ru_core_news_sm")

    def ruts_scores(text: str) -> dict[str, float]:
        stats = ReadabilityStats(text)
        return {
            "consensus": stats.consensus_grade,
            "fk": stats.flesch_kincaid_grade,
            "fre": stats.flesch_reading_ease,
        }

    def textstat_scores(text: str) -> dict[str, float]:
        return {
            "consensus": textstat.text_standard(text, float_output=True),
            "fk": textstat.flesch_kincaid_grade(text),
            "fre": textstat.flesch_reading_ease(text),
        }

    def textacy_scores(text: str) -> dict[str, float]:
        doc = nlp(text)
        return {
            "fk": readability.flesch_kincaid_grade_level(doc),
            "fre": readability.flesch_reading_ease(doc, lang="ru"),
        }

    return {"ruTS": ruts_scores, "textstat": textstat_scores, "textacy": textacy_scores}


def accuracy(
    title: str, items: list[tuple[str, float]], scorers: dict[str, Scorer]
) -> dict[str, float]:
    """Таблица точности на текстах с классом; вывод - время каждой библиотеки, с"""
    grades = np.array([grade for _, grade in items])
    seconds = {}
    print(f"\n{title}: {len(items)} текстов, {sum(len(text) for text, _ in items)} знаков\n")
    print("| Оценка | ρ Спирмена | Ошибка, классов | Отклонение, классов |")
    print("| :----- | :--------- | :-------------- | :------------------ |")
    for name, scorer in scorers.items():
        scorer(items[0][0][:200])
        start = time.perf_counter()
        results = [scorer(text) for text, _ in items]
        seconds[name] = time.perf_counter() - start
        for key, label in SCORES.items():
            if key not in results[0]:
                continue
            values = np.array([result[key] for result in results])
            rho = spearmanr(values, grades).statistic
            if key == "fre":
                print(f"| {name}: {label} | {rho:.2f} | - | - |")
            else:
                errors = values - grades
                print(
                    f"| {name}: {label} | {rho:.2f} | {np.abs(errors).mean():.1f} | {np.median(errors):+.1f} |"
                )
    return seconds


def main() -> None:
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    texts_by_grade = TextsByGrade(data_dir=directory)
    texts_by_grade.download()
    windows = textbook_windows(directory)
    scorers = tools()
    seconds = accuracy("Учебники Иванова (2022)", windows, scorers)
    school = [
        (record["text"], record["grade"]) for record in texts_by_grade if record["grade"] <= 11
    ]
    accuracy("TextsByGrade, классы 1-11", school, scorers)
    chars = sum(len(text) for text, _ in windows)
    print("\n| Библиотека | Время, с | Тыс. знаков в секунду |")
    print("| :--------- | :------- | :-------------------- |")
    for name, value in seconds.items():
        print(f"| {name} | {value:.1f} | {chars / value / 1000:.0f} |")


if __name__ == "__main__":
    main()
