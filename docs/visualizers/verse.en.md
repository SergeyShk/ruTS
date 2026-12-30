# Rhythm of the lines

--8<-- "visualizers/verse.md:rhythm_plot"

The function is that of the [anyTS](https://sergeyshk.github.io/anyTS/visualizers/verse/) core with the Russian labels of `ruts.constants.VISUALIZER_LABELS` by default; `labels` puts the given labels over them. The patterns of the lines are the `patterns` of [`VerseStats`](../stats/verse_stats.md), the character of a stressed syllable is `PATTERN_STRESSED` of `ruts.verse_stats`.

Two stanzas of Pushkin's «Winter Morning» - iambic tetrameter with the stress skipped on the sixth syllable:

``` python
from ruts import VerseStats
from ruts.datasets import PoetryCorpus, StressDict
from ruts.verse_stats import PATTERN_STRESSED
from ruts.visualizers import rhythm_plot

StressDict().download()
pc = PoetryCorpus()
pc.download()
records = pc.get_records(author="Александр Пушкин")
poem = next(record["text"] for record in records if record["title"] == "Зимнее утро")
vs = VerseStats("\n".join(poem.split("\n")[:12]))
rhythm_plot(vs.patterns, PATTERN_STRESSED)
```

![ruts](../img/rhythm.png){: .center }
