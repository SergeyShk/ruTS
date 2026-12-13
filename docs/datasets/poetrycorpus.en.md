# Russian poetry corpus

``` {.python .signature}
PoetryCorpus(*, data_dir=DEFAULT_DATASET_DIR)
```

The Russian poetry corpus [PoetryCorpus](https://github.com/IlyaGusev/PoetryCorpus) collected by Ilya Gusev for the [rupo](https://github.com/IlyaGusev/rupo) library: 16,405 poems by 194 authors of the 18th-20th centuries, 13 million characters. Every poem has an author and a title (or its first line), 12,629 have years of writing (from 1725 to 1996), 3,889 have themes, 20 themes in total:

| Theme | Poems | Theme | Poems |
| :---- | :---- | :---- | :---- |
| О любви (love) | 2,825 | О природе (nature) | 76 |
| Военные (war) | 724 | Патриотические (patriotic) | 72 |
| О дружбе (friendship) | 154 | Посвящения (dedications) | 38 |
| Детские (children's) | 106 | Спортивные (sports) | 36 |
| О животных (animals) | 78 | the other 11 themes | up to 21 each |

The most poems are by Vysotsky (539), Pushkin (365), Blok (279), Akhmatova (276), Tyutchev and Ehrenburg (237 each). License - [Apache-2.0](https://github.com/IlyaGusev/PoetryCorpus/blob/master/LICENSE). The corpus suits [stylometry](../corpus/stylometry.md), verse studies and model training.

The corpus file (27 MB) is downloaded from the repository at a pinned commit and read as a stream. Repeated texts (289) are merged into one record, and the Latin look-alikes of Russian letters in Russian words are replaced with Cyrillic.

Raises:

- `SourceTypeError` - a `data_dir` that is neither a string nor a `Path`.

=== "Code"

    ``` python
    from ruts.datasets import PoetryCorpus

    pc = PoetryCorpus()
    pc.download()
    pc.info
    ```

=== "Result"

    ```
    {'Наименование': 'poetry_corpus',
     'url': 'https://github.com/IlyaGusev/PoetryCorpus',
     'description': 'Корпус русской поэзии PoetryCorpus',
     'author': 'Гусев И.О.',
     'license': 'Apache-2.0'}
    ```

## Parameters

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `data_dir` | `str` / `Path` | `DEFAULT_DATASET_DIR` | Path to the dataset directory; `texts` in `DEFAULT_DATA_DIR` by default |

## Attributes

| Attribute | Type | Description |
| :-------- | :--- | :---------- |
| `authors` | `Counter` | Number of poems per author |
| `themes` | `Counter` | Number of poems per theme |
| `info` | `dict[str, str]` | Name of the dataset and reference information about it |

## Methods

`download(force=False)` downloads the corpus file from the network with checksum verification; a corrupted or replaced file is deleted and downloaded again in the same call.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `force` | `bool` | `False` | Download the dataset even if it is already downloaded |

A file that cannot be downloaded or fails the checksum twice raises `DownloadError`.

`check_data()` checks that the corpus file is in place and returns `True`; a corpus that is not downloaded raises `DatasetNotFoundError` with the commands to download it.

`get_texts(author=None, title=None, theme=None, year_from=None, year_to=None, min_len=None, max_len=None, limit=None)` extracts texts (without headers) from the dataset.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `author` | `str` | `None` | Author (words of the name or a name with initials: «Лев Толстой» finds «Л. Толстой»; ignoring case and ё) |
| `title` | `str` | `None` | Title or first line (substring, ignoring case, ё and punctuation) |
| `theme` | `str` | `None` | Theme (substring, ignoring case, ё and punctuation) |
| `year_from` | `int` | `None` | Earliest year of writing |
| `year_to` | `int` | `None` | Latest year of writing |
| `min_len` | `int` | `None` | Minimum text length (in characters) |
| `max_len` | `int` | `None` | Maximum text length (in characters) |
| `limit` | `int` | `None` | Number of texts |

Poems without a year do not pass the year filters. An `author`, a `title` or a `theme` that is not a string, an earliest year above the latest, a length bound that is not a positive integer, a minimum above the maximum and a `limit` that is not a non-negative integer raise `ParameterError`; a corpus that is not downloaded `DatasetNotFoundError`, a file the records cannot be extracted from `DataFileError`.

=== "Code"

    ``` python
    for text in pc.get_texts(author="Лермонтов", theme="О любви", limit=1):
        print(text[:60])
    ```

=== "Result"

    ```
    Благодарю!.. Вчера мое признанье
    И стих мой ты без смеха при
    ```

`get_records` with the same parameters extracts records (with headers) from the dataset. Record fields: `id` - record key, the number of the poem in the corpus file from 1, `author` - author, `title` - title or first line, `themes` - tuple of themes (empty without annotation), `year_from` and `year_to` - years of writing (`None` without a date), `text` - text. The texts of the dataset have no blank lines between stanzas, so a poem in them is one stanza.

=== "Code"

    ``` python
    record = next(pc.get_records(author="Лермонтов", theme="О любви", limit=1))
    record["title"], record["themes"], record["year_from"], record["year_to"]
    ```

=== "Result"

    ```
    ('Благодарю!', ('О любви',), 1830, 1830)
    ```

Burrows's Delta between poets over all their poems:

=== "Code"

    ``` python
    from ruts import WordsExtractor
    from ruts.corpus import delta

    we = WordsExtractor(lowercase=True)
    corpus = {
        author: we.extract("\n".join(pc.get_texts(author=author)))
        for author in ("Александр Пушкин", "Михаил Лермонтов", "Анна Ахматова", "Владимир Высоцкий")
    }
    print(delta(corpus, n_mfw=200, variant="cosine").round(2).to_string())
    ```

=== "Result"

    ```
                       Александр Пушкин  Михаил Лермонтов  Анна Ахматова  Владимир Высоцкий
    Александр Пушкин               0.00              1.04           1.36               1.43
    Михаил Лермонтов               1.04              0.00           1.39               1.51
    Анна Ахматова                  1.36              1.39           0.00               1.25
    Владимир Высоцкий              1.43              1.51           1.25               0.00
    ```
