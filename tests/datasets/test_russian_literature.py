import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

import anyts.datasets
import pytest
from anyts.datasets import sha256

from ruts.datasets import RussianLiterature, russian_literature as russian_literature_module
from ruts.datasets.russian_literature import (
    ARCHIVE,
    AUTHORS,
    DRAMA,
    GENRES,
    NAME,
    TEXT_COUNTS,
    WITHOUT_INFO,
    clean_text,
    load_years,
    parse_years,
    read_text,
    strip_header,
    trim_work,
)
from ruts.exceptions import DatasetNotFoundError

TEXTS = {
    "prose/Chekhov/Агафья.txt": "Антон Чехов\nАГАФЬЯ\nАгафья. Рассказ о деревне.",
    "prose/Chekhov/Альбом.txt": "Альбом. Короткий рассказ.[1]\n\nПримечания\n\n1\n\nСноска.",
    "poems/Pushkin/19 октября.txt": "Роняет лес багряный свой убор.",
    "poems/Pushkin/Борис Годунов.txt": "Драма в стихах о смутном времени.",
    "poems/Lermontov/Парус.txt": "Белеет парус одинокий (1).",
    "publicism/Tolstoy/Не могу молчать.txt": "Статья {о смертной} казни.",
}
INFOS = {
    "prose/Chekhov/info.csv": "name,year\nАгафья,1886\nАЛЬБОМ,1885\nНет файла,1887\n",
    "poems/Pushkin/info.csv": 'name,year\n19 октября,1825\n"Борис Годунов",1824-1825\n',
    "publicism/Tolstoy/info.csv": "name,year\nНе могу молчать,без даты\n",
}

SYNTHETIC_COUNTS = {
    "prose/Chekhov": 2,
    "poems/Lermontov": 1,
    "poems/Pushkin": 2,
    "publicism/Tolstoy": 1,
}


@pytest.fixture(autouse=True)
def synthetic_counts(monkeypatch):
    monkeypatch.setattr(russian_literature_module, "TEXT_COUNTS", SYNTHETIC_COUNTS)


def write_dataset(path: Path) -> Path:
    root = path / NAME
    for name, text in TEXTS.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    for name, content in INFOS.items():
        (root / name).write_text(content, encoding="utf-8")
    (root / "poems/Pushkin/Руслан и Людмила.txt").write_bytes("Поэма.".encode("cp1251"))
    return root


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    path = tmp_path_factory.mktemp("literature")
    write_dataset(path)
    return RussianLiterature(data_dir=path)


@pytest.fixture(scope="module")
def network_dataset():
    path = Path(tempfile.gettempdir()) / "ruts_data_literature"
    path.mkdir(parents=True, exist_ok=True)
    return RussianLiterature(data_dir=path)


@pytest.mark.network
def test_download(network_dataset):
    if network_dataset.filepath:
        pytest.skip(
            f"Не нужно загружать набор данных при каждом запуске теста {network_dataset.filepath}"
        )
    network_dataset.download()
    assert not (network_dataset.data_dir / ARCHIVE).exists()
    records = list(network_dataset)
    assert len(records) == 373
    assert {record["author"] for record in records} == set(AUTHORS.values())


def test_oserror(tmp_path):
    dataset = RussianLiterature(data_dir=tmp_path)
    assert dataset.filepath is None
    with pytest.raises(OSError):
        _ = list(dataset.get_texts())


def test_text_counts():
    assert sum(TEXT_COUNTS.values()) == 373
    assert {
        genre: sum(n for name, n in TEXT_COUNTS.items() if name.startswith(genre))
        for genre in GENRES
    } == {
        "prose": 269,
        "poems": 78,
        "publicism": 26,
        "drama": 0,
    }
    assert sum(len(titles) for titles in DRAMA.values()) == 10
    assert {name.split("/")[1] for name in TEXT_COUNTS} == set(AUTHORS)
    assert set(DRAMA) <= set(AUTHORS)
    assert set(WITHOUT_INFO) <= set(TEXT_COUNTS)


def test_incomplete_dataset(tmp_path):
    dataset = RussianLiterature(data_dir=tmp_path)
    root = write_dataset(tmp_path)
    assert dataset.check_data()
    (root / "prose/Chekhov/info.csv").unlink()
    with pytest.raises(DatasetNotFoundError, match="неполон"):
        dataset.check_data()
    write_dataset(tmp_path)
    (root / "publicism/Tolstoy/Не могу молчать.txt").unlink()
    with pytest.raises(DatasetNotFoundError, match="неполон"):
        list(dataset.get_texts())
    shutil.rmtree(root / "poems/Lermontov")
    write_dataset(tmp_path)
    assert dataset.check_data()


def test_info(dataset):
    assert dataset.info["Наименование"] == "russian_literature"
    assert dataset.info["url"] == "https://github.com/d0rj/RusLit"
    assert dataset.genres == GENRES
    assert dataset.authors["Chekhov"] == "Антон Чехов"


def test_records(dataset):
    records = list(dataset)
    assert [record["title"] for record in records] == [
        "Агафья",
        "Альбом",
        "Парус",
        "19 октября",
        "Руслан и Людмила",
        "Не могу молчать",
        "Борис Годунов",
    ]
    assert records[0] == {
        "id": "prose/Chekhov/Агафья.txt",
        "genre": "prose",
        "author": "Антон Чехов",
        "title": "Агафья",
        "year_from": 1886,
        "year_to": 1886,
        "text": "Агафья. Рассказ о деревне.",
        "file": dataset.dirpath / "prose/Chekhov/Агафья.txt",
    }
    assert (records[1]["year_from"], records[1]["year_to"]) == (1885, 1885)
    assert (records[2]["year_from"], records[2]["year_to"]) == (None, None)
    assert records[1]["text"] == "Альбом. Короткий рассказ."
    assert records[4]["text"] == "Поэма."
    assert (records[5]["year_from"], records[5]["year_to"]) == (None, None)
    assert (records[6]["genre"], records[6]["year_from"], records[6]["year_to"]) == (
        "drama",
        1824,
        1825,
    )
    assert list(dataset.get_records()) == records


def test_filters(dataset):
    assert [r["title"] for r in dataset.get_records(genre="publicism")] == ["Не могу молчать"]
    assert [r["title"] for r in dataset.get_records(author="лермонтов")] == ["Парус"]
    assert [r["title"] for r in dataset.get_records(author="М. Лермонтов")] == ["Парус"]
    assert [r["author"] for r in dataset.get_records(title="годунов")] == ["Александр Пушкин"]
    with pytest.raises(ValueError):
        _ = list(dataset.get_records(title=1))
    assert [r["title"] for r in dataset.get_records(year_from=1885)] == ["Агафья", "Альбом"]
    assert [r["title"] for r in dataset.get_records(year_to=1825)] == [
        "19 октября",
        "Борис Годунов",
    ]
    assert [r["title"] for r in dataset.get_records(year_from=1825, year_to=1825)] == [
        "19 октября"
    ]
    assert list(dataset.get_texts(genre="poems", min_len=30, limit=1)) == [
        "Роняет лес багряный свой убор."
    ]
    assert len(list(dataset.get_texts(max_len=10))) == 1
    assert [r["title"] for r in dataset.get_records(genre="drama")] == ["Борис Годунов"]
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(genre="comedy"))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(year_from=1900, year_to=1800))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(min_len=-1))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(max_len=-1))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(min_len=5, max_len=1))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(max_len=0))
    with pytest.raises(ValueError):
        _ = list(dataset.get_texts(limit=-1))


def test_strip_header():
    author, title = "Фёдор Достоевский", "Ёлка и свадьба"
    assert strip_header("Федор Достоевский\nЕлка и свадьба\n\nТекст", author, title) == "Текст"
    assert (
        strip_header("Федор Михайлович Достоевский. Елка и свадьба\nТекст", author, title)
        == "Текст"
    )
    assert strip_header("Ф.М.Достоевский\n\n  ЕЛКА И СВАДЬБА.\nТекст", author, title) == "Текст"
    assert strip_header("Ф. Достоевский\nТекст", author, title) == "Текст"
    assert strip_header("Ф. Достоевский\n", author, title) == ""
    assert strip_header("Достоевский Федор\n«Ёлка и свадьба»\nТекст", author, title) == "Текст"
    assert (
        strip_header(
            "Горький Максим\nМещане\n\n М.Горький \nМещане \nТекст", "Максим Горький", "Мещане"
        )
        == "Текст"
    )
    assert strip_header("Антон Чехов. Палата No 6\nТекст", "Антон Чехов", "Палата №6") == (
        "Антон Чехов. Палата No 6\nТекст"
    )
    assert strip_header("Александр Пушкин и его время\nТекст", "Александр Пушкин", "Другое") == (
        "Александр Пушкин и его время\nТекст"
    )
    assert strip_header("Иван Тургенев\nДругое название\nТекст", "Иван Тургенев", "Ася") == (
        "Другое название\nТекст"
    )
    assert strip_header("Текст без заголовка", author, title) == "Текст без заголовка"
    assert strip_header("", author, title) == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("G&#234;nes, A &amp; B", "Gênes, A & B"),
        ("Текст.\n\nПримечания\n\n1\n\nСноска.", "Текст."),
        ("Поэма.\n    Комментарий\nСтатья.", "Поэма."),
        ("Конец\n\nО романе\nСтатья.", "Конец"),
        ("Повесть.\n—\xa0Впервые опубликовано: «Отечественные записки».", "Повесть."),
        ("Роман.\n   * * *   Впервые опубликован в журнале «Время».", "Роман."),
        ("Текст.\n\n    Комментарии\nКомментарий.\n\nПримечания\nСноска.", "Текст."),
        (
            "Начало.\n  Примечания\n  (1) турнюр\n  (2) красавица\n\nЧАСТЬ ВТОРАЯ",
            "Начало.\n\n\nЧАСТЬ ВТОРАЯ",
        ),
        (
            'СОДЕРЖАНИЕ:\n\n  Вступление\n  "Ты в поля отошла"\n\nВСТУПЛЕНИЕ\n\nТы в поля отошла.',
            "ВСТУПЛЕНИЕ\n\nТы в поля отошла.",
        ),
        ("Оглавление\nГлава первая\nГлава вторая", "Оглавление\nГлава первая\nГлава вторая"),
        ('#01  Сфинкс\n#02  "Еще бледные зори"\nСфинкс', "Сфинкс"),
        ("Сверка произведена по изданию,\nЛенинград, 1955 г.\n\nСтих.", "Стих."),
        (
            "-- Vous?\n   ----------\n   (1) -- Ты?\n\nДалее.\n----------\nТекст после черты.",
            "-- Vous?\n\nДалее.\n----------\nТекст после черты.",
        ),
        (
            "A la guerre! [На войне! (фр.)] Далее [Белкин], terrain {почве (франц.).-- Ред.}"
            " и Elle? [Красива? -- фр] Да [щенки. (Прим. Л. Н. Толстого.)].",
            "A la guerre! Далее [Белкин], terrain и Elle? Да.",
        ),
        (
            "Разъехались.\n1\nмосковскую Венеру (франц.).\n2\nПредпочитаете камеристок.\n"
            "Они свежее (франц.).\n\nII\n     1 серо-жемчужного цвета (франц.).\nДалее.",
            "Разъехались.\n\nII\nДалее.",
        ),
        ("6 июня 1914\n\n\nEcce homo! (лат.).", "6 июня 1914\n\n\nEcce homo! (лат.)."),
        (
            "лакея[1] возбуждал, сан-фасон [1], что {311} все,<<8>> в court*[257]. уметам(10)",
            "лакея возбуждал, сан-фасон, что все, в court. уметам",
        ),
        (
            "19(31) октября, Аракчееву*, князь Р***, N*, 18** года",
            "19(31) октября, Аракчееву, князь Р***, N*, 18** года",
        ),
        (
            "Бирюк38. кунаком.6\nKrasnogorie!48 – 2x2, А.12 июля",
            "Бирюк. кунаком.\nKrasnogorie! – 2x2, А.12 июля",
        ),
        ("Князья Ш\xa0у\xa0й\xa0с\xa0к\xa0и\xa0й. А\xa0б", "Князья Шуйский. А\xa0б"),
        (
            "Он повернул гасту {Гаста - копье.} и ударил. Хоть брось! [*1] Да.",
            "Он повернул гасту и ударил. Хоть брось! Да.",
        ),
        (
            "Йок.\n     2 плохо (тюрк.)\n     6 Кунак - приятель. (Прим. Лермонтова.)\nДалее.",
            "Йок.\nДалее.",
        ),
        (
            "Часы [Усовершенствовали [в настоящее время (фр.)] часы. (Примеч. А. И. Герцена.)]"
            " идут zu sein2*.",
            "Часы идут zu sein.",
        ),
        (
            "Сыскался.\n\nПримечания к главе первой\n\n1\n\nСноска.\nГлава вторая\nКазнь.\n\n"
            "Примечания к главе осьмой\n\n1\n\nСноска.",
            "Сыскался.\n\nГлава вторая\nКазнь.",
        ),
        ("Посвящение {" + "Копия посвящения. " * 60 + "} Сидеть.", "Посвящение Сидеть."),
        (
            "конскрипции [воинской повинности {от лат, conscriptio)] - та, vieux-saxe [фарфоре --"
            ' фр.)], Brunnen (источник (нем.)) такой-то, <"Отче наш" (лат.)> после.\n'
            "ANTE LUCEM (До света - лат.)\n   1 Беранже. <Мир терпит крушение (франц.)>\nДалее.",
            "конскрипции - та, vieux-saxe, Brunnen такой-то, после.\nANTE LUCEM\nДалее.",
        ),
        (
            "Стих.\n\nVenena - Яд (лат.).\n1) - Благочестие (лат.)\n"
            "Bella - Прекрасная (итал.) - название Флоренции.\n- Как звать господина? (франц.)\n"
            "Sic... - Так незаметно многих уничтожают годы,//\nУвы, торопится смерть. (лат.).\n"
            "Ecce homo! (лат.).",
            "Стих.\n\nEcce homo! (лат.).",
        ),
        (
            "danno[*].\n   [*] -- Моя жена! (искаженное нем. -- Meine Frau!).\nДалее.",
            "danno.\nДалее.",
        ),
        (
            "Монрепо [Мой отдых (о.т фр. mon repos)], стихи [Ваши (Пер. с англ. Б. Пастернака)],"
            " boeuf [Истое выражение [не так решительно] (фр.).], in toto <без пропусков — лат.>,"
            ' событию" ("Праздник\n  святого Роха" - нем.). Далее [Белкин [Пушкин]].',
            'Монрепо, стихи, boeuf, in toto, событию". Далее [Белкин [Пушкин]].',
        ),
        (
            "Она предает нас.* Россия. Иверскую!..* Грохот (*1). — Entrez! 4\n— Amen! 2 — так."
            ' "Якши!"3 nage!1* хорошо! 21 рубль, 50? видишь? 20.',
            "Она предает нас. Россия. Иверскую!.. Грохот. — Entrez!\n— Amen! — так."
            ' "Якши!" nage! хорошо! 21 рубль, 50? видишь? 20.',
        ),
        (
            "кабак «Притынным»50. Ultima volta! 1 Слышите? Раз? 22. Иисус"
            ' "Ce vieux coquin",*[Вот старый плут] и pardon *[извини].\nLeben\n*[Они лелеют].\n\nОна',
            'кабак «Притынным». Ultima volta! Слышите? Раз? 22. Иисус "Ce vieux coquin", и pardon.'
            "\nLeben\n\nОна",
        ),
        ("В ноч_и_, когда _там_ кр_у_гом.", "В ночи\u0301, когда там кру\u0301гом."),
        ("19 окт. 1836.\n\n\nПРИЛОЖЕНИЕ\nПРОПУЩЕННАЯ ГЛАВА *\nМы приближались.", "19 окт. 1836."),
        (
            "ГЛАВА I\n1\nСчастливое время,\nКогда безумие\nЛегкими стопами\nКогда ни один\n"
            "Когда готовы на все (франц.).\n\nГЛАВА II",
            "ГЛАВА I\n\nГЛАВА II",
        ),
    ],
)
def test_clean_text(text, expected):
    assert clean_text(text) == expected


def test_author_braces(dataset, monkeypatch):
    """Фигурные скобки - сноска, а в файлах AUTHOR_BRACES - авторский текст без скобок"""
    assert list(dataset.get_texts(genre="publicism")) == ["Статья казни."]
    monkeypatch.setattr(
        russian_literature_module, "AUTHOR_BRACES", {("Tolstoy", "Не могу молчать")}
    )
    assert list(dataset.get_texts(genre="publicism")) == ["Статья о смертной казни."]


def test_numbered_notes(dataset, monkeypatch):
    """Число в скобках через пробел - метка сноски только в файлах NUMBERED_NOTES"""
    assert list(dataset.get_texts(author="Лермонтов")) == ["Белеет парус одинокий (1)."]
    monkeypatch.setattr(russian_literature_module, "NUMBERED_NOTES", {("Lermontov", "Парус")})
    assert list(dataset.get_texts(author="Лермонтов")) == ["Белеет парус одинокий."]


def test_trim_work():
    assert trim_work("Статья\nДЕКАДЕНТ\nПовесть", start="ДЕКАДЕНТ") == "Повесть"
    assert trim_work("Пьеса\n  Конец\nДругая пьеса", end="Конец") == "Пьеса"
    assert trim_work("Текст", start="ДЕКАДЕНТ", end="Конец") == "Текст"


def test_helpers(tmp_path):
    assert parse_years("1825") == (1825, 1825)
    assert parse_years(" 1824-1825 ") == (1824, 1825)
    assert parse_years("") == (None, None)
    assert parse_years("около 1830") == (None, None)
    info = tmp_path / "info.csv"
    info.write_text(
        'name,year\nВчерашний день, часу в шестом...,1848\n"Мороз, красный нос",1862-1864\nбез запятой\n',
        encoding="utf-8",
    )
    assert load_years(info) == {
        "Вчерашний день, часу в шестом...": (1848, 1848),
        "Мороз, красный нос": (1862, 1864),
    }
    assert load_years(tmp_path / "missing.csv") == {}
    bom = tmp_path / "bom.txt"
    bom.write_bytes("﻿Текст ".encode())
    assert read_text(bom) == "Текст"
    binary = tmp_path / "binary.txt"
    binary.write_bytes(bytes(range(256)))
    with pytest.raises(ValueError):
        read_text(binary)


def make_archive(path: Path) -> Path:
    archive = path / ARCHIVE
    with zipfile.ZipFile(archive, "w") as zip_file:
        for name, text in TEXTS.items():
            zip_file.writestr(f"RusLit-abc/{name}", text)
        for name, content in INFOS.items():
            zip_file.writestr(f"RusLit-abc/{name}", content)
    return archive


def test_download_extracts(tmp_path, monkeypatch):
    dataset = RussianLiterature(data_dir=tmp_path)
    archive = make_archive(tmp_path)
    calls = []

    def fake_download(**kwargs):
        calls.append(kwargs["force"])
        if not archive.exists():
            make_archive(tmp_path)
        return str(archive)

    monkeypatch.setattr(anyts.datasets, "download_file", fake_download)
    with pytest.raises(RuntimeError):
        dataset.download()
    assert calls == [False, True]
    assert dataset.filepath is None
    archive = make_archive(tmp_path)
    content = archive.read_bytes()
    monkeypatch.setattr(RussianLiterature, "checksum", sha256(archive))
    dataset.download()
    assert dataset.filepath is not None
    assert not archive.exists()
    assert [record["title"] for record in dataset.get_records(genre="poems")] == [
        "Парус",
        "19 октября",
    ]
    assert len(list(dataset)) == len(TEXTS)
    monkeypatch.setattr(anyts.datasets, "download_file", lambda **kwargs: "")
    dataset.download()
    assert len(list(dataset)) == len(TEXTS)

    def download_again(**kwargs):
        archive.write_bytes(content)
        return str(archive)

    monkeypatch.setattr(anyts.datasets, "download_file", download_again)
    dataset.download(force=True)
    assert sorted(path.name for path in dataset.dirpath.iterdir()) == [
        "poems",
        "prose",
        "publicism",
    ]
    assert len(list(dataset)) == len(TEXTS)
    shutil.rmtree(dataset.dirpath / "poems")
    dataset.download()
    assert len(list(dataset)) == len(TEXTS)
    (dataset.dirpath / "prose/Chekhov/Альбом.txt").unlink()
    (dataset.dirpath / "poems/Pushkin/info.csv").unlink()
    dataset.download()
    assert len(list(dataset)) == len(TEXTS)
    assert dataset.dirpath.joinpath("poems/Pushkin/info.csv").is_file()


def test_download_retries_corrupted_archive(tmp_path, monkeypatch):
    dataset = RussianLiterature(data_dir=tmp_path)
    (tmp_path / "good").mkdir()
    good = make_archive(tmp_path / "good").read_bytes()
    archive = tmp_path / ARCHIVE
    calls = []

    def fake_download(**kwargs):
        calls.append(kwargs["force"])
        archive.write_bytes(good[:100] if len(calls) == 1 else good)
        return str(archive)

    monkeypatch.setattr(anyts.datasets, "download_file", fake_download)
    monkeypatch.setattr(RussianLiterature, "checksum", sha256(tmp_path / "good" / ARCHIVE))
    dataset.download()
    assert calls == [False, True]
    assert len(list(dataset)) == len(TEXTS)


def test_sha256_helper(tmp_path):
    path = tmp_path / "file"
    path.write_bytes(b"ruts")
    assert sha256(path) == hashlib.sha256(b"ruts").hexdigest()


def test_field_filters_before_reading(dataset, monkeypatch):
    reads = []
    read_text = russian_literature_module.read_text

    def counting_read_text(filepath):
        if Path(filepath).suffix == ".txt":
            reads.append(Path(filepath).name)
        return read_text(filepath)

    monkeypatch.setattr(russian_literature_module, "read_text", counting_read_text)
    titles = [record["title"] for record in dataset.get_records(author="Пушкин")]
    assert sorted(reads) == sorted(f"{title}.txt" for title in titles)
    reads.clear()
    assert list(dataset.get_texts(genre="prose", max_len=25)) == ["Альбом. Короткий рассказ."]
    assert sorted(reads) == ["Агафья.txt", "Альбом.txt"]
