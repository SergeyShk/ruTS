# Corpus plots

Plots for the [corpus measures](../corpus/keyness.md): lexical dispersion - where in the text a word occurs, a keyness chart from the results of [`keyness`](../corpus/keyness.md) and a collocation network from the results of [`collocations`](../corpus/collocations.md). The matplotlib functions take axes `ax`, a new figure without them, and return `Axes`; the collocation network is a graphviz `Graph`, as the [word tree](word_tree.md) is a `Digraph`.

The functions are those of the [anyTS](https://sergeyshk.github.io/anyTS/visualizers/corpus/) core with the Russian labels of the matplotlib plots of `ruts.constants.VISUALIZER_LABELS` by default; `labels` puts the given labels over them. `dispersion_plot` strips stress marks from the words and from `targets`.

## Lexical dispersion { #dispersion_plot }

--8<-- "visualizers/corpus.md:dispersion_plot"

The words are extracted by [`WordsExtractor`](../extractors/words.md): lower case with `lowercase=True`, lemmas with `use_lexemes=True`.

## Chart of keywords { #keyness_plot }

--8<-- "visualizers/corpus.md:keyness_plot"

## Network of collocations { #collocation_network }

--8<-- "visualizers/corpus.md:collocation_network"

The plots of 12 texts of the [StalinWorks](../datasets/stalinworks.md) dataset:

``` python
from ruts import WordsExtractor
from ruts.corpus import collocations, keyness
from ruts.datasets import FreqDict, StalinWorks
from ruts.visualizers import collocation_network, dispersion_plot, keyness_plot

sw = StalinWorks()
sw.download()
texts = list(sw.get_texts(limit=12))
we = WordsExtractor(use_lexemes=True, lowercase=True, filter_nums=True)
lemmas = [lemma for text in texts for lemma in we.extract(text)]
words = [word for text in texts for word in WordsExtractor(filter_nums=True).extract(text)]

dispersion_plot(lemmas, ["партия", "рабочий", "революция", "царь"])

freq_dict = FreqDict()
freq_dict.download()
keyness_plot(
    keyness(words, freq_dict, min_freq=5, top_n=10),
    keyness(words, freq_dict, positive=False, min_freq=5, top_n=10),
    labels=("тексты Сталина", "частотный словарь"),
)

graph = collocation_network(collocations(lemmas, window=3, min_freq=5, top_n=25))
graph.render("network", format="png")
```

![ruts](../img/dispersion.png){: .center }

![ruts](../img/keyness.png){: .center }
