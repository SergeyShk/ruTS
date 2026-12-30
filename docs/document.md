# Разбор документа

Классы читают текст через документ [anySeg](https://sergeyshk.github.io/anySeg/document/): токены, их слова, предложения и абзацы. `parse_document` дает словам документа морфологию и синтаксис, `get_tree` - дерево зависимостей такого документа, `lemmatize` - лемму слова вне текста.

## Разбор текста { #parse_document }

``` {.python .signature}
parse_document(source)
```

Документ текста с частями речи, признаками и леммами [ruMorph](https://github.com/SergeyShk/ruMorph) в контексте предложения и деревом зависимостей [ruSyntax](https://github.com/SergeyShk/ruSyntax) в разметке [Universal Dependencies](https://universaldependencies.org/). По нему считают [`SyntaxStats`](stats/syntax_stats.md) и синтаксические слои [подсветки](visualizers/highlight.md).

`Document` с разбором зависимостей в этой разметке, например прочитанный из CoNLL-U функцией `anyseg.read_conllu`, возвращается как есть. `Document` без него разбирается копией с теми же токенами и предложениями, а леммы, части речи и признаки копии - тоже ruMorph. Копия последнего такого документа запоминается, поэтому классы и подсветка одного документа разбирают его один раз.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `source` | `str`, `Document` | - | Источник данных |

Исключения:

- `SourceTypeError` - источник, который не строка и не `Document`.

=== "Код"

    ``` python
    from ruts import parse_document

    document = parse_document("Мы стали друзьями.")
    [(word.form, word.lemma, word.upos, word.head, word.deprel) for word in document.words]
    ```

=== "Результат"

    ```
    [('Мы', 'мы', 'PRON', 2, 'nsubj'),
     ('стали', 'стать', 'VERB', 0, 'root'),
     ('друзьями', 'друг', 'NOUN', 2, 'xcomp'),
     ('.', '.', 'PUNCT', 2, 'punct')]
    ```

## Дерево зависимостей { #get_tree }

``` {.python .signature}
get_tree(document)
```

Дерево зависимостей разобранного документа, например документа `parse_document`: слова, связанные с их вершинами, и предложения - `Tree` ядра [anyTS](https://sergeyshk.github.io/anyTS/document/#get_tree). У пустого документа дерево пустое. Функция импортируется из `ruts.utils`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `document` | `Document` | - | Документ с разбором зависимостей |

Исключения:

- `SourceTypeError` - значение, которое не `Document`;
- `SourceError` - документ со словами, но без разбора зависимостей.

=== "Код"

    ``` python
    from ruts.utils import get_tree

    tree = get_tree(document)
    [(word.form, word.head and word.head.form, len(word.children)) for word in tree.words]
    ```

=== "Результат"

    ```
    [('Мы', 'стали', 0),
     ('стали', None, 3),
     ('друзьями', 'стали', 0),
     ('.', 'стали', 0)]
    ```

## Лемма слова { #lemmatize }

``` {.python .signature}
lemmatize(word, *, pos='')
```

Лемма слова вне предложения - лемма первого разбора ruMorph с заданной частью речи, а без части речи или без такого разбора - первого из всех. Функция импортируется из `ruts.utils`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `word` | `str` | - | Словоформа |
| `pos` | `str` | `""` | Часть речи Universal Dependencies |

Исключения:

- `SourceTypeError` - слово, которое не строка.

=== "Код"

    ``` python
    from ruts.utils import lemmatize

    lemmatize("друзьями"), lemmatize("ёлки")
    lemmatize("стали"), lemmatize("стали", pos="NOUN")
    ```

=== "Результат"

    ```
    ('друг', 'ёлка')
    ('стать', 'сталь')
    ```
