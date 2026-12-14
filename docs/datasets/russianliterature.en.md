# Russian classical literature

``` {.python .signature}
RussianLiterature(*, data_dir=DEFAULT_DATASET_DIR)
```

The [RusLit](https://github.com/d0rj/RusLit) collection of Russian classical literature (on Kaggle - [russian-literature](https://www.kaggle.com/datasets/d0rj3228/russian-literature)): 373 works by 12 authors of the 19th - early 20th century, 37 million characters, four genres:

| Genre | Key | Authors | Works |
| :---- | :-- | :------ | :---- |
| Prose | `prose` | Chekhov (75), Tolstoy (42), Dostoevsky (33), Gorky (31), Bryusov (30), Gogol (15), Herzen (11), Pushkin (10), Turgenev (10), Blok (4), Lermontov (3) | 264 |
| Poetry | `poems` | Pushkin (30), Lermontov (18), Nekrasov (15), Blok (10) | 73 |
| Publicism | `publicism` | Tolstoy | 26 |
| Drama | `drama` | Pushkin (5), Chekhov (2), Gorky (2), Gogol (1) | 10 |

The texts are in the public domain (Kaggle states the PDDL license), collected from LitLib, Wikisource and Ilibrary. All works but 27 have a year of writing (`1825` or `1824-1825`). Records give authors by their Russian names instead of folder names (`Chekhov` → «Антон Чехов»). The plays of the collection lie in the folders of prose and poetry, the dataset assigns them to drama. The texts are freed of the notes and footnotes, the author's ones included, the commentaries and articles of the editions, the variants, the tables of contents and the translations, and eleven files of the imprint and the contents of an edition, of publishers' prefaces, of articles of the edition and of repeated other works. «Ночь перед Рождеством» is also part of «Вечера на хуторе близ Диканьки», and «Соловьиный сад» of «Стихотворения. Книга третья (1907-1916)». The collection suits authorship attribution and genre comparison.

The repository archive (20 MB) is downloaded at a pinned commit, texts are read one at a time.

Raises:

- `SourceTypeError` - a `data_dir` that is neither a string nor a `Path`.

=== "Code"

    ``` python
    from ruts.datasets import RussianLiterature

    rl = RussianLiterature()
    rl.download()
    rl.info
    ```

=== "Result"

    ```
    {'Наименование': 'russian_literature',
     'url': 'https://github.com/d0rj/RusLit',
     'description': 'Собрание русской классической литературы RusLit',
     'author': 'd0rj',
     'license': 'Общественное достояние (PDDL)'}
    ```

## Parameters

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `data_dir` | `str` / `Path` | `DEFAULT_DATASET_DIR` | Path to the dataset directory; `texts` in `DEFAULT_DATA_DIR` by default |

## Attributes

| Attribute | Type | Description |
| :-------- | :--- | :---------- |
| `genres` | `tuple[str]` | Tuple of genres: `prose`, `poems`, `publicism`, `drama` |
| `authors` | `dict[str, str]` | Russian author names by folder name |
| `info` | `dict[str, str]` | Name of the dataset and reference information about it |

## Methods

`download(force=False)` downloads the archive from the network with checksum verification, extracts the files and deletes the archive.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `force` | `bool` | `False` | Download the dataset even if it is already downloaded |

An archive that cannot be downloaded or fails the checksum twice raises `DownloadError`, an archive that cannot be extracted `DataFileError`.

`check_data()` checks that the dataset is downloaded completely and returns `True`; a dataset that is not downloaded or incomplete raises `DatasetNotFoundError` with the commands to download it.

`get_texts(genre=None, author=None, title=None, year_from=None, year_to=None, min_len=None, max_len=None, limit=None)` extracts texts (without headers) from the dataset.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `genre` | `str` | `None` | Genre: `prose`, `poems`, `publicism` or `drama` |
| `author` | `str` | `None` | Author (words of the name or a name with initials: «Лев Толстой» finds «Л. Толстой»; ignoring case and ё) |
| `title` | `str` | `None` | Title (substring, ignoring case, ё and punctuation) |
| `year_from` | `int` | `None` | Earliest year of writing |
| `year_to` | `int` | `None` | Latest year of writing |
| `min_len` | `int` | `None` | Minimum text length (in characters) |
| `max_len` | `int` | `None` | Maximum text length (in characters) |
| `limit` | `int` | `None` | Number of texts |

Works without a year do not pass the year filters. An unknown genre, an `author` or a `title` that is not a string, an earliest year above the latest, a length bound that is not a positive integer, a minimum above the maximum and a `limit` that is not a non-negative integer raise `ParameterError`; a dataset that is not downloaded `DatasetNotFoundError`, a file that cannot be read `DataFileError`.

=== "Code"

    ``` python
    for text in rl.get_texts(genre="poems", author="Пушкин", limit=1):
        print(text[:57])
    ```

=== "Result"

    ```
    Роняет лес багряный свой убор,
    Сребрит мороз увянувшее по
    ```

!!! warning "Author name in the text"
    Most files of the source begin with the author's name and the title («Александр Пушкин» and «19 ОКТЯБРЯ», «Валерий Брюсов. Бемоль»), which is a feature leak for authorship attribution. Unambiguous headers are stripped, which cleans 288 of 373 texts. In 7 texts the author's surname remains within the first 200 characters - in headers of other forms («Антон Павлович Чехов. Палата No 6») and dedications («Посвящается графине М. Н. Толстой»). For strict attribution check the beginnings of the texts or drop the first lines.

`get_records` with the same parameters extracts records (with headers) from the dataset. Record fields: `id` - record key, the path of the text in the dataset (`prose/Blok/Девушка розовой калитки и муравьиный царь.txt`), `genre` - genre, `author` - author, `title` - title, `year_from` and `year_to` - years of writing (`None` without a date), `text` - the cleaned text without the author-and-title header, `file` - path to the file.

=== "Code"

    ``` python
    for record in rl.get_records(author="Некрасов", year_from=1860, year_to=1870):
        print(record["title"], record["year_from"], record["year_to"], len(record["text"]))
    ```

=== "Result"

    ```
    Дедушка 1870 1870 11408
    Железная дорога 1864 1864 4952
    Мороз, красный нос 1862 1864 28771
    ```
