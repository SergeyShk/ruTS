# Sentence lengths

``` {.python .signature}
sentence_lengths_plot(source, *, window=10, inset=True, ax=None, labels=None, sents_extractor=None, words_extractor=None)
```

--8<-- "visualizers/sentences.md:sentence_lengths_plot"

The functions are those of the [anyTS](https://sergeyshk.github.io/anyTS/visualizers/sentences/) core; ruTS splits a string into sentences and words with the [anySeg](https://github.com/SergeyShk/anySeg) segmenter, and with one extractor given the other is the Russian [`SentsExtractor`](../extractors/sentences.md) or [`WordsExtractor`](../extractors/words.md). The default labels are the Russian ones of `ruts.constants.VISUALIZER_LABELS`; `labels` puts the given labels over them.

The curve of the first text of the [StalinWorks](../datasets/stalinworks.md) dataset:

``` python
from ruts.datasets import StalinWorks
from ruts.visualizers import sentence_lengths_plot

sw = StalinWorks()
sw.download()
text = next(sw.get_texts(limit=1))
sentence_lengths_plot(text, window=10)
```

![ruts](../img/sentences.png){: .center }

## Parameters

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `source` | `str` / `Document` / `Iterable[int]` | - | Text or Document object or lengths of the sentences (a list, a numpy array, a Series) |
| `window` | `int` | `10` | Window of the moving average in sentences |
| `inset` | `bool` | `True` | Show the inset with the histogram |
| `ax` | `Axes` | `None` | Axes for the plot |
| `labels` | `dict[str, str]` | `None` | Labels over the defaults: `title`, `xlabel`, `ylabel`, `length` (the curve), `average` (a format string with `window`), `distribution` (the inset) |
| `sents_extractor` | `SentsExtractor` | `None` | Extractor of the sentences of a string, used in place of those of the document |
| `words_extractor` | `WordsExtractor` | `None` | Extractor of the words of a sentence of a string, used in place of those of the document |

The source and the extractors raise the errors of `sentence_lengths`, and no sentences raise `SourceError`; a `window` that is not an integer of at least one, labels that `merge_labels` refuses and an `ax` that is not a matplotlib `Axes` raise `ParameterError`.

## Lengths of the sentences { #sentence_lengths }

``` {.python .signature}
sentence_lengths(source, *, sents_extractor=None, words_extractor=None)
```

--8<-- "visualizers/sentences.md:sentence_lengths"

=== "Code"

    ``` python
    from ruts.visualizers import sentence_lengths

    sentence_lengths("Кот спит. Где пёс? - Ест, - сказала она.")
    sentence_lengths(text)[:5]
    ```

=== "Result"

    ```
    [2, 2, 3]
    [66, 9, 16, 9, 21]
    ```
