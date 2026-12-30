# Document parse

The classes read a text through a document of [anySeg](https://sergeyshk.github.io/anySeg/document/): its tokens, the words of the tokens, the sentences and the paragraphs. `parse_document` gives the words of a document their morphology and syntax, `get_tree` the dependency tree of such a document, `lemmatize` the lemma of a word apart from a text.

## Parsing a text { #parse_document }

``` {.python .signature}
parse_document(source)
```

The document of a text with the parts of speech, the features and the lemmas of [ruMorph](https://github.com/SergeyShk/ruMorph) in the context of the sentence and the dependency tree of [ruSyntax](https://github.com/SergeyShk/ruSyntax), in the annotation of [Universal Dependencies](https://universaldependencies.org/). [`SyntaxStats`](stats/syntax_stats.md) and the syntactic layers of the [highlighting](visualizers/highlight.md) count it.

A `Document` with a dependency parse in this annotation, such as one read from CoNLL-U by `anyseg.read_conllu`, is returned as it is. One without it is parsed as a copy with the same tokens and sentences, whose lemmas, parts of speech and features are those of ruMorph too. The copy of the last such `Document` is kept, so that the classes and the highlighting of one document parse it once.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `source` | `str`, `Document` | - | Data source |

Raises:

- `SourceTypeError` - a source that is neither a string nor a `Document`.

=== "Code"

    ``` python
    from ruts import parse_document

    document = parse_document("Мы стали друзьями.")
    [(word.form, word.lemma, word.upos, word.head, word.deprel) for word in document.words]
    ```

=== "Result"

    ```
    [('Мы', 'мы', 'PRON', 2, 'nsubj'),
     ('стали', 'стать', 'VERB', 0, 'root'),
     ('друзьями', 'друг', 'NOUN', 2, 'xcomp'),
     ('.', '.', 'PUNCT', 2, 'punct')]
    ```

## Dependency tree { #get_tree }

``` {.python .signature}
get_tree(document)
```

The dependency tree of a parsed document, such as one of `parse_document`: its words, linked to their heads, and its sentences, a `Tree` of the [anyTS](https://sergeyshk.github.io/anyTS/document/#get_tree) core. An empty document has an empty tree. The function is imported from `ruts.utils`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `document` | `Document` | - | Document with a dependency parse |

Raises:

- `SourceTypeError` - a value that is not a `Document`;
- `SourceError` - a document with words but without a dependency parse.

=== "Code"

    ``` python
    from ruts.utils import get_tree

    tree = get_tree(document)
    [(word.form, word.head and word.head.form, len(word.children)) for word in tree.words]
    ```

=== "Result"

    ```
    [('Мы', 'стали', 0),
     ('стали', None, 3),
     ('друзьями', 'стали', 0),
     ('.', 'стали', 0)]
    ```

## Lemma of a word { #lemmatize }

``` {.python .signature}
lemmatize(word, *, pos='')
```

The lemma of a word taken apart from its sentence, that of the first analysis of ruMorph with the given part of speech, or of the first one of all without the part of speech or such an analysis. The function is imported from `ruts.utils`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `str` | - | Word form |
| `pos` | `str` | `""` | Part of speech of Universal Dependencies |

Raises:

- `SourceTypeError` - a word that is not a string.

=== "Code"

    ``` python
    from ruts.utils import lemmatize

    lemmatize("друзьями"), lemmatize("ёлки")
    lemmatize("стали"), lemmatize("стали", pos="NOUN")
    ```

=== "Result"

    ```
    ('друг', 'ёлка')
    ('стать', 'сталь')
    ```
