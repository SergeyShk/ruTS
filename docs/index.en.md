# Russian Texts Statistics (ruTS)

![ruTS](img/ruts.svg)

**ruTS** computes for Russian texts what usually takes several different tools: from basic statistics, readability and lexical diversity to morphology, syntax, cohesion, stylometry and corpus measures - by published formulas adapted to the Russian language.

The source is a string or an [anySeg](https://github.com/SergeyShk/anySeg) document; the morphology comes from the [ruMorph](https://github.com/SergeyShk/ruMorph) analyzer, the dependency tree from the [ruSyntax](https://github.com/SergeyShk/ruSyntax) parser.

![How ruTS computes the statistics](img/pipeline.svg)

Try it without installing in the [demo on Hugging Face Spaces](https://huggingface.co/spaces/SergeyShk/ruTS): the readability grade, metrics, plots and highlighted fragments of a pasted text.

## Features

<div class="grid cards" markdown>

-   :material-scissors-cutting:{ .lg .middle } __Extraction__

    ---

    Tokenizers of [words](extractors/words.md), [sentences](extractors/sentences.md) and [character N-grams](extractors/char_ngrams.md) with filters, lemmatization and N-grams

    [:octicons-arrow-right-24: Extraction](extractors/sentences.md)

-   :material-file-tree:{ .lg .middle } __Document parse__

    ---

    The lemmas, the parts of speech and the features of the words in the context of the sentence and the dependency tree, in the annotation of Universal Dependencies

    [:octicons-arrow-right-24: Document parse](document.md)

-   :material-format-letter-case:{ .lg .middle } __Syllables and stress__

    ---

    Syllabification of words, the number of syllables, the stressed syllable by the dictionary and the type of the ending

    [:octicons-arrow-right-24: Syllables and stress](syllables.md)

-   :material-counter:{ .lg .middle } __Basic statistics__

    ---

    Numbers of words, sentences, syllables, punctuation marks and their distributions

    [:octicons-arrow-right-24: Basic statistics](stats/basic_stats.md)

-   :material-book-open-variant:{ .lg .middle } __Readability__

    ---

    Flesch-Kincaid test, SMOG index, LIX and other metrics with coefficients for Russian, formulas of other languages

    [:octicons-arrow-right-24: Readability metrics](stats/readability_stats.md)

-   :material-chart-bell-curve:{ .lg .middle } __Lexical diversity__

    ---

    Type-Token Ratio, Measure of Textual Lexical Diversity, hapax index and other metrics

    [:octicons-arrow-right-24: Lexical diversity metrics](stats/diversity_stats.md)

-   :material-alphabetical-variant:{ .lg .middle } __Morphology__

    ---

    Morphological features in Universal Dependencies terms: part of speech, case, mood, transitivity and others

    [:octicons-arrow-right-24: Morphological statistics](stats/morph_stats.md)

-   :material-feather:{ .lg .middle } __Style__

    ---

    SEO metrics: nausea, water content, spam score, naturalness by Zipf's law, keyword density

    [:octicons-arrow-right-24: SEO style metrics](stats/style_stats.md)

-   :material-waveform:{ .lg .middle } __Phonetics__

    ---

    Shares of sound classes, consonant clusters, alliteration and assonance, syllables

    [:octicons-arrow-right-24: Phonostatistics](stats/phon_stats.md)

-   :material-file-tree:{ .lg .middle } __Syntax__

    ---

    Statistics of the ruSyntax dependency tree: dependency distances, tree depth, clauses, participial clauses, passive voice, genitive chains, word order

    [:octicons-arrow-right-24: Syntactic statistics](stats/syntax_stats.md)

-   :material-link-variant:{ .lg .middle } __Cohesion__

    ---

    Word overlap between sentences and paragraphs, givenness, temporal cohesion, connectives

    [:octicons-arrow-right-24: Cohesion statistics](stats/cohesion_stats.md)

-   :material-school:{ .lg .middle } __Lexical sophistication__

    ---

    Word frequency by the Lyashevskaya-Sharoff dictionary, frequency bands, surprisal, lexical density, shares of proper nouns and abbreviations

    [:octicons-arrow-right-24: Lexical sophistication statistics](stats/lexical_stats.md)

-   :material-music-note:{ .lg .middle } __Verse__

    ---

    Stresses by the Koziev dictionary, meter, stress profile, rhyme schemes and stanzas

    [:octicons-arrow-right-24: Verse statistics](stats/verse_stats.md)

-   :material-bookshelf:{ .lg .middle } __Corpus measures__

    ---

    [Keywords](corpus/keyness.md), [collocations](corpus/collocations.md), [word dispersion](corpus/dispersion.md), [KWIC concordance](corpus/kwic.md), [stylometry](corpus/stylometry.md) measures (Burrows's Delta, Zeta, Kilgarriff's chi-square) and the [comparison of corpora](corpus/compare.md) across all features at once

    [:octicons-arrow-right-24: Corpus measures](corpus/keyness.md)

-   :material-database:{ .lg .middle } __Datasets__

    ---

    [Soviet literature readers](datasets/sovchlit.md), [Collected works of Stalin](datasets/stalinworks.md), [Texts with grade labels](datasets/textsbygrade.md), [Lyashevskaya and Sharoff frequency dictionary](datasets/freq2011.md), [Russian poetry corpus](datasets/poetrycorpus.md), [Russian classical literature](datasets/russianliterature.md), [Koziev stress dictionary](datasets/stressdict.md)

    [:octicons-arrow-right-24: Datasets](datasets/sovchlit.md)

-   :material-chart-scatter-plot:{ .lg .middle } __Visualization__

    ---

    [Zipf's law](visualizers/zipf.md), [literature fingerprinting](visualizers/fingerprinting.md), [word tree](visualizers/word_tree.md), [text highlighting](visualizers/highlight.md), [corpus](visualizers/corpus.md) and [stylometric](visualizers/stylometry.md) plots, [vocabulary growth and frequency spectrum](visualizers/vocabulary.md), [sentence lengths](visualizers/sentences.md), the [rhythm of the lines](visualizers/verse.md) of a verse

    [:octicons-arrow-right-24: Visualizations](visualizers/zipf.md)

-   :material-console:{ .lg .middle } __Command line__

    ---

    Statistics of files as a table, JSON or CSV, by parts of a text, and an HTML report with the command `ruts`

    [:octicons-arrow-right-24: Command line](cli.md)

-   :material-alert-circle-outline:{ .lg .middle } __Exceptions__

    ---

    One error hierarchy compatible with built-in Python exceptions

    [:octicons-arrow-right-24: Exceptions and logging](exceptions.md)

</div>

## Installation

Requires Python 3.11 or newer.

``` bash
pip install ruts
```

More on dependencies and installing from the repository - on the [Installation](installation.md) page.

## Quick start

=== "Code"

    ``` python
    from ruts import BasicStats, DiversityStats, ReadabilityStats

    text = "Существуют три вида лжи: ложь, наглая ложь и статистика"

    bs = BasicStats(text)
    bs.n_words, bs.n_syllables, bs.n_complex_words
    ReadabilityStats(text).flesch_reading_ease
    DiversityStats(text).ttr
    ```

=== "Result"

    ```
    (9, 18, 2)
    74.93500000000003
    0.8888888888888888
    ```

All the statistics of a class come as a dictionary from `get_stats()` and as a printed table from `print_stats()`:

=== "Code"

    ``` python
    BasicStats(text).print_stats()
    ```

=== "Result"

    ```
                Статистика            | Значение
    ---------------------------------------------
    Предложения                       |    1
    Слова                             |    9
    Уникальные слова                  |    8
    Длинные слова                     |    3
    Сложные слова                     |    2
    Простые слова                     |    7
    Односложные слова                 |    5
    Многосложные слова                |    4
    Символы                           |    55
    Буквы                             |    45
    Пробелы                           |    8
    Слоги                             |    18
    Знаки препинания                  |    2
    Энтропия длин слов в буквах (бит) |   2.20
    Энтропия длин слов в слогах (бит) |   1.66
    ```

A walkthrough of one short story with the tools of the library is in the notebook [examples/01_text_walkthrough.ipynb](https://github.com/SergeyShk/ruTS/blob/master/examples/01_text_walkthrough.ipynb) (opens in [Colab](https://colab.research.google.com/github/SergeyShk/ruTS/blob/master/examples/01_text_walkthrough.ipynb)), the other notebooks are on the [examples](examples.md) page.
