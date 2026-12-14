<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/ruTS/master/docs/img/ruts.png" alt="ruTS" width="360">
</p>

<h1 align="center">ruTS</h1>

<p align="center">
  <b>Russian Texts Statistics</b> - a library for statistics extraction from texts in Russian
</p>

<p align="center">
  <a href="https://sergeyshk.github.io/ruTS/en/">Documentation</a> ·
  <a href="https://huggingface.co/spaces/SergeyShk/ruTS">Demo</a> ·
  <a href="https://pypi.org/project/ruts/">PyPI</a> ·
  <a href="https://github.com/SergeyShk/ruTS/blob/master/README.md">Русский</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/ruts/"><img src="https://img.shields.io/pypi/v/ruTS?logo=pypi&logoColor=FFE873" alt="Version"></a>
  <a href="https://pypi.org/project/ruts/"><img src="https://img.shields.io/pypi/pyversions/ruts.svg?logo=python&logoColor=FFE873" alt="Supported Python versions"></a>
  <a href="https://github.com/SergeyShk/ruTS/actions/workflows/ci.yml"><img src="https://github.com/SergeyShk/ruTS/actions/workflows/ci.yml/badge.svg" alt="Build"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://github.com/SergeyShk/ruTS/blob/master/LICENSE.txt"><img src="https://img.shields.io/github/license/sergeyshk/ruts.svg" alt="License"></a>
  <img src="https://img.shields.io/pypi/dm/ruTS" alt="Downloads">
  <a href="https://huggingface.co/spaces/SergeyShk/ruTS"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20Spaces-demo-blue" alt="Demo on Hugging Face Spaces"></a>
  <a href="https://colab.research.google.com/github/SergeyShk/ruTS/blob/master/examples/01_text_walkthrough.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open in Colab"></a>
  <a href="https://doi.org/10.5281/zenodo.22837587"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.22837587.svg" alt="DOI"></a>
</p>

---

**ruTS** computes for Russian texts what usually takes several different tools: from basic statistics, readability and lexical diversity to morphology, syntax, cohesion, stylometry and corpus measures - by published formulas adapted to the Russian language.

The source is a string or an [anySeg](https://github.com/SergeyShk/anySeg) document; the morphology comes from the [ruMorph](https://github.com/SergeyShk/ruMorph) analyzer, the dependency tree from the [ruSyntax](https://github.com/SergeyShk/ruSyntax) parser.

<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/ruTS/master/docs/img/pipeline.en.svg" alt="How ruTS computes the statistics" width="760">
</p>

Try it without installing in the [demo on Hugging Face Spaces](https://huggingface.co/spaces/SergeyShk/ruTS): the readability grade, metrics, plots and highlighted fragments of a pasted text.

* **[Object extraction](https://sergeyshk.github.io/ruTS/en/extractors/words/)** - configurable word, sentence and character n-gram tokenizers
* **[Basic statistics](https://sergeyshk.github.io/ruTS/en/stats/basic_stats/)** - counts of words, sentences, syllables, punctuation marks and their distributions
* **[Readability metrics](https://sergeyshk.github.io/ruTS/en/stats/readability_stats/)** - Flesch-Kincaid, SMOG, LIX and others with coefficients for Russian, formulas of other languages
* **[Lexical diversity metrics](https://sergeyshk.github.io/ruTS/en/stats/diversity_stats/)** - TTR and its variations, MTLD, HD-D, Simpson's and Yule's indices, entropy, Zipf's and Heaps' laws
* **[Morphological statistics](https://sergeyshk.github.io/ruTS/en/stats/morph_stats/)** - part of speech, case, mood, transitivity and other features in Universal Dependencies terms
* **[SEO style metrics](https://sergeyshk.github.io/ruTS/en/stats/style_stats/)** - nausea, water content, spam score, naturalness by Zipf's law, keyword density, officialese markers
* **[Phonostatistics](https://sergeyshk.github.io/ruTS/en/stats/phon_stats/)** - sound classes, clusters, hiatus and junctions of words, alliteration and assonance, syllables
* **[Syntactic statistics](https://sergeyshk.github.io/ruTS/en/stats/syntax_stats/)** - dependency distances, tree depth, clauses, participial clauses, passive voice, genitive chains and other officialese markers over the ruSyntax parse
* **[Cohesion statistics](https://sergeyshk.github.io/ruTS/en/stats/cohesion_stats/)** - word overlap between sentences, givenness, temporal cohesion, connectives
* **[Lexical sophistication statistics](https://sergeyshk.github.io/ruTS/en/stats/lexical_stats/)** - word frequency by the Lyashevskaya-Sharoff dictionary, frequency bands, surprisal, lexical density, shares of proper nouns and abbreviations
* **[Verse statistics](https://sergeyshk.github.io/ruTS/en/stats/verse_stats/)** - stresses by the Koziev dictionary, meter, stress profile, rhyme schemes, stanzas
* **[Corpus measures](https://sergeyshk.github.io/ruTS/en/corpus/keyness/)** - keywords, collocations, word dispersion, KWIC concordance, stylometry, corpus comparison across all features with effect sizes
* **[Datasets](https://sergeyshk.github.io/ruTS/en/datasets/sovchlit/)** - ready-to-use preprocessed corpora with filtering
* **[Visualizations](https://sergeyshk.github.io/ruTS/en/visualizers/zipf/)** - Zipf's law, Literature Fingerprinting, Word Tree, text highlighting by readability and style layers, corpus and stylometry plots, vocabulary growth and frequency spectrum, sentence lengths, the rhythm of verse lines

## Installation

Requires Python 3.11 or newer.

```bash
pip install ruts
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add ruts
```

The plots need matplotlib and graphviz of the extra `viz`: `pip install "ruts[viz]"`. What a version promises is in [Compatibility](https://sergeyshk.github.io/ruTS/en/installation/#compatibility).

## Quick start

```python
>>> from ruts import BasicStats, DiversityStats, ReadabilityStats

>>> text = "Существуют три вида лжи: ложь, наглая ложь и статистика"

>>> bs = BasicStats(text)
>>> bs.n_words, bs.n_syllables, bs.n_complex_words
(9, 18, 2)

>>> ReadabilityStats(text).flesch_reading_ease
74.93500000000003

>>> DiversityStats(text).ttr
0.8888888888888888
```

All the statistics of a class come as the dictionary `get_stats()` and the table `print_stats()`, those of every sentence, line or paragraph as the table `BasicStats.by_parts(text, kind="sentences")` with a row per part; and so for the other classes.

The same statistics without Python - with the command `ruts` (a table, JSON or CSV, by parts of a text) and an HTML report in one page:

```bash
ruts download  # the frequency and stress dictionaries, once
ruts stats -f json text.txt
ruts report text.txt -o report.html
```

<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/ruTS/master/docs/img/cli.gif" alt="The ruts command in a terminal" width="760">
</p>

A walkthrough of one short story with the tools of the library is in the notebook [examples/01_text_walkthrough.ipynb](https://github.com/SergeyShk/ruTS/blob/master/examples/01_text_walkthrough.ipynb) (opens in [Colab](https://colab.research.google.com/github/SergeyShk/ruTS/blob/master/examples/01_text_walkthrough.ipynb)), the other notebooks are on the [examples](https://sergeyshk.github.io/ruTS/en/examples/) page.

## Comparison with textstat and textacy

On 915 windows of the textbooks of grades 1-11 ([Ivanov, 2022](https://doi.org/10.3389/frai.2022.1008411)) textstat and textacy compute the grade with the English coefficients and overstate it by 9-11 grades:

| Library | Spearman's ρ | Error, grades | Thousand characters per second |
| :------ | :----------- | :------------ | :----------------------------- |
| ruTS, consensus grade | 0.81 | 3.6 | 2229 |
| textstat, consensus grade | 0.74 | 9.1 | 964 |
| textacy, Flesch-Kincaid test | 0.81 | 10.7 | 44 |

The second corpus, the method and the run are on the [comparison](https://sergeyshk.github.io/ruTS/en/benchmark/) page.

## Features

### Object extraction

```python
>>> import re
>>> from ruts import CharNgramsExtractor, SentsExtractor, WordsExtractor

>>> text = "Не имей 100 рублей, а имей 100 друзей"

>>> se = SentsExtractor(tokenizer=re.compile(r', '))
>>> se.extract(text)
('Не имей 100 рублей', 'а имей 100 друзей')

>>> we = WordsExtractor(use_lexemes=True, stopwords=["не", "а"], filter_nums=True, ngram_range=(1, 2))
>>> we.extract(text)
('иметь', 'рубль', 'иметь', 'друг', 'иметь_рубль', 'рубль_иметь', 'иметь_друг')

>>> we.get_most_common(top_n=3)
[('иметь', 2), ('рубль', 1), ('друг', 1)]

>>> ce = CharNgramsExtractor(n=3, lowercase=True)
>>> ce.extract(text)[:5]
('не ', 'е и', ' им', 'име', 'мей')
>>> ce.get_most_common(top_n=2)
[(' им', 2), ('име', 2)]
```

See the docs for [words](https://sergeyshk.github.io/ruTS/en/extractors/words/), [sentences](https://sergeyshk.github.io/ruTS/en/extractors/sentences/) and [character n-grams](https://sergeyshk.github.io/ruTS/en/extractors/char_ngrams/).

<details>
<summary><b>Basic statistics</b></summary>

<br>

```python
>>> from ruts import BasicStats

>>> text = "Существуют три вида лжи: ложь, наглая ложь и статистика"
>>> BasicStats(text).print_stats()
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

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/basic_stats/).

</details>

<details>
<summary><b>Readability metrics</b></summary>

<br>

Twelve formulas (the full list is in the `print_stats` output below), a consensus grade, the reader's age, the scales of the Flesch index, LIX and RIX, reading time and the school [stage norms](https://sergeyshk.github.io/ruTS/en/stats/readability_stats/#level_norms) for literary and educational texts. The coefficients are selected by the [preset](https://sergeyshk.github.io/ruTS/en/stats/readability_stats/#presets) `preset`: `plainrussian` (the default, the [Plain Russian Language](https://github.com/infoculture/plainrussian) project), `fiction` (Oborneva, fiction) and `academic` (Solovyev, Ivanov, Solnyshkina, textbooks). The [formulas of other languages](https://sergeyshk.github.io/ruTS/en/stats/unadapted_readability_stats/) (`UnadaptedReadabilityStats`) use their original coefficients: they suit comparing texts, not a grade of the Russian school.

```python
>>> from ruts import ReadabilityStats

>>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
>>> rs = ReadabilityStats(text)

>>> rs.print_stats()
                Метрика                 | Значение
---------------------------------------------------
Тест Флеша-Кинкайда                     |  -2.06
Индекс удобочитаемости Флеша            |  87.17
Индекс Колман-Лиау                      |   1.17
Индекс SMOG                             |   0.05
Автоматический индекс удобочитаемости   |   0.29
Индекс удобочитаемости LIX              |  28.33
Индекс удобочитаемости RIX              |   2.00
Формула Соловьёва, Иванова, Солнышкиной |   1.52
Формула Мацковского                     |   9.35
Формула Тулдавы                         |   1.96
Индекс Дейла-Чейла                      |   4.10
Индекс Ганнинга                         |   6.00
Сводный класс                           |   1.50
Время чтения (мин.)                     |   0.08

>>> rs.describe_grade()
'1-3-й класс (6-8 лет)'

>>> rs.describe("flesch_reading_ease"), rs.describe("lix")
('6-й класс', 'очень простые тексты, детские книги')
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/readability_stats/).

</details>

<details>
<summary><b>Lexical diversity metrics</b></summary>

<br>

Any measure can be computed over windows with a confidence interval via the `windowed` method. Some of the implementations were borrowed from the [lexical_diversity](https://github.com/kristopherkyle/lexical_diversity) project.

```python
>>> from ruts import DiversityStats

>>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"

>>> ds = DiversityStats(text)

>>> ds.mattr, ds.mtld, ds.yule_k
(0.7333333333333333, 15.0, 444.44444444444446)

>>> ds.windowed("ttr", window_len=5)
WindowStats(mean=0.9333333333333332, std=0.11547005383792512, lower=0.6464898180167025, upper=1.220176848649964, n_windows=3)
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/diversity_stats/).

</details>

<details>
<summary><b>Morphological statistics</b></summary>

<br>

```python
>>> from ruts import MorphStats

>>> text = "Постарайтесь получить то, что любите, иначе придется полюбить то, что получили"
>>> ms = MorphStats(text)

>>> ms.pos
('VERB', 'VERB', 'PRON', 'PRON', 'VERB', 'ADV', 'VERB', 'VERB', 'PRON', 'PRON', 'VERB')

>>> ms.print_stats('mood')
---------------Наклонение---------------
Неизвестно                    |    7
Изъявительное                 |    3
Повелительное                 |    1
>>> ms.print_stats('tense')
-----------------Время------------------
Неизвестно                    |    8
Настоящее                     |    1
Будущее                       |    1
Прошедшее                     |    1
```

`ms.explain_text(filter_none=True)` gives the features of every word.

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/morph_stats/).

</details>

<details>
<summary><b>SEO style metrics</b></summary>

<br>

The metrics follow the commonly accepted definitions (the formulas of the services are not published), `describe` reads them by the norms of [Advego](https://advego.com/text/seo/) and [Text.ru](https://text.ru/seo):

```python
>>> from pprint import pprint
>>> from ruts import StyleStats

>>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
>>> ss = StyleStats(text)

>>> pprint(ss.get_stats())
{'academic_nausea': 53.333333333333336,
 'classic_nausea': 1.7320508075688772,
 'cliches': 0.0,
 'compound_prepositions': 0.0,
 'parentheticals': 0.0,
 'spam': 26.666666666666668,
 'verbal_nouns': 0.0,
 'water': 33.333333333333336,
 'zipf_naturalness': 33.333333333333336}

>>> ss.keyword_density("когда", "нет а")
{'когда': 20.0, 'нет а': 13.333333333333334}

>>> ss.describe("water"), ss.describe("academic_nausea")
('высокая водность по Text.ru', 'выше нормы Advego')

>>> ss = StyleStats("В целях повышения качества в кратчайшие сроки, как правило, проводится проверка")
>>> ss.verbal_nouns, ss.compound_prepositions, ss.parentheticals, ss.cliches
(16.666666666666664, 9.090909090909092, 9.090909090909092, 9.090909090909092)
>>> ss.markers()
{'verbal_nouns': ('повышения',),
 'compound_prepositions': ('в целях',),
 'parentheticals': ('как правило',),
 'cliches': ('в кратчайшие сроки',)}
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/style_stats/).

</details>

<details>
<summary><b>Phonostatistics</b></summary>

<br>

By letters, without devoicing or stress:

```python
>>> from pprint import pprint
>>> from ruts import PhonStats
>>> from ruts.syllables import syllabify

>>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
>>> ps = PhonStats(text)

>>> pprint(ps.get_stats())
{'alliteration': 1.0916179337231968,
 'assonance': 0.8305084745762712,
 'consonant_vowel_ratio': 1.48,
 'cv_entropy': 3.1395722619867223,
 'hardness': 0.5625,
 'hiatuses_per_word': 0.0,
 'mean_syllable_len': 2.48,
 'p_heavy_clusters': 0.034482758620689655,
 'p_junction_clusters': 0.0,
 'p_junction_hiatus': 0.0,
 'p_open_syllables': 0.76,
 'p_sonorants': 0.11290322580645161,
 'p_voiced': 0.1935483870967742,
 'p_voiceless': 0.2903225806451613,
 'p_vowels': 0.4032258064516129}

>>> syllabify("здравствуйте")
['здра', 'вствуй', 'те']
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/phon_stats/).

</details>

<details>
<summary><b>Syntactic statistics</b></summary>

<br>

```python
>>> from ruts import SyntaxStats

>>> text = "Дом, построенный рабочими в прошлом году, был продан. Он сказал, что не придёт, и ушёл, хлопнув дверью."
>>> ss = SyntaxStats(text)

>>> ss.tree_depth, ss.mean_dependency_distance
(3.5, 2.1333333333333333)
>>> ss.clauses_per_sent, ss.subordinate_clauses_per_sent
(2.0, 0.5)
>>> ss.participle_clauses_per_sent, ss.converb_clauses_per_sent, ss.p_passive
(0.5, 0.5, 0.3333333333333333)
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/syntax_stats/).

</details>

<details>
<summary><b>Cohesion statistics</b></summary>

<br>

Without a dependency parse, after Coh-Metrix and TAACO; the connectives come from an own dictionary of 316 entries:

```python
>>> from ruts import CohesionStats

>>> text = "Кот сидел на окне. Он смотрел на птиц. Птицы улетели, и кот уснул. Завтра он снова будет сидеть на этом окне."
>>> cs = CohesionStats(text)

>>> cs.noun_overlap_adjacent, cs.noun_overlap_all
(0.3333333333333333, 0.5)
>>> cs.argument_overlap_all, cs.content_overlap_prop_adjacent
(0.6666666666666666, 0.1111111111111111)
>>> cs.p_pronouns, cs.p_given, cs.temporal_cohesion
(0.14285714285714285, 0.2857142857142857, 0.5)

>>> cs = CohesionStats("Кот ждал птиц, потому что был голоден. Однако птицы улетели, и всё же кот не ушёл.")
>>> cs.connectors_causal, cs.connectors_adversative, cs.connectors_concessive
(62.5, 62.5, 62.5)
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/cohesion_stats/).

</details>

<details>
<summary><b>Lexical sophistication statistics</b></summary>

<br>

How rare the words of a text are relative to the language, in the spirit of TAALES. The frequency dictionary is downloaded once, and the frequency bands need none - they use the embedded Sharoff list:

```python
>>> from ruts import LexicalStats
>>> from ruts.datasets import FreqDict

>>> FreqDict().download()
>>> ls = LexicalStats("Кот сидел на окне и смотрел на птиц")

>>> ls.mean_ipm_content, ls.mean_log_ipm, ls.surprisal
(324.18, 3.0674194359404705, 9.74182176626998)
>>> ls.p_top1000, ls.p_top10000, ls.lexical_density
(0.75, 1.0, 0.625)

>>> LexicalStats("Фелинолог пребывал на подоконнике").p_beyond_top10000
0.25
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/lexical_stats/).

</details>

<details>
<summary><b>Verse statistics</b></summary>

<br>

The meter of syllabo-tonic verse follows the Barakhnin algorithm and is `None` for dolnik, free verse and prose. On the RIFMA dataset stresses agree with the manual annotation for 97% of words, rhymes are found with 94% precision and 91% recall:

```python
>>> from ruts import VerseStats
>>> from ruts.datasets import StressDict

>>> StressDict().download()
>>> text = """Тучки небесные, вечные странники!
... Степью лазурною, цепью жемчужною
... Мчитесь вы, будто как я же, изгнанники,
... С милого севера в сторону южную."""
>>> vs = VerseStats(text)

>>> vs.meter, vs.n_feet, vs.rhyme_schemes, vs.c_clausulas
('дактиль', 4, ('ABAB',), {'дактилическая': 4})
>>> vs.patterns[0]
'CccCccCccCcc'
>>> print(vs.accentuate())
Ту́чки небе́сные, ве́чные стра́нники!
Сте́пью лазу́рною, це́пью жемчу́жною
Мчи́тесь вы, бу́дто как я́ же, изгна́нники,
С ми́лого се́вера в сто́рону ю́жную.
```

More in the [documentation](https://sergeyshk.github.io/ruTS/en/stats/verse_stats/).

</details>

<details>
<summary><b>Corpus measures</b></summary>

<br>

Functions of the `ruts.corpus` subpackage over word lists return lists of named tuples (`pd.DataFrame(result)` gives a table) or tables right away:

```python
>>> from ruts import WordsExtractor
>>> from ruts.corpus import keyness, collocations, dispersion, kwic, print_kwic, delta, zeta

>>> we = WordsExtractor(use_lexemes=True, lowercase=True)
>>> text = "Кот сидел на окне и смотрел на птиц. Птицы улетели, и кот уснул на окне. Завтра кот снова будет сидеть на окне и смотреть на птиц."
>>> target = we.extract(text)
>>> reference = we.extract("Собака лежала на полу и дремала. Потом собака ела и снова дремала. Завтра собака будет гулять.")

>>> [(k.word, round(k.g2, 2), round(k.log_ratio, 2)) for k in keyness(target, reference, top_n=2)]
[('кот', 2.88, 1.88), ('окно', 2.88, 1.88)]
>>> [(c.left, c.right, c.freq_pair, round(c.score, 2)) for c in collocations(target, window=2, top_n=2)]
[('птица', 'улететь', 2, 13.0), ('и', 'смотреть', 2, 12.68)]
>>> [(d.word, round(d.dp, 2)) for d in dispersion(target, parts=3, min_freq=3)][:3]
[('на', 0.15), ('кот', 0.32), ('окно', 0.03)]
>>> print_kwic(kwic(text, "окно", by_lemma=True, window=2), width=16)
        сидел на  окне  и смотрел
        уснул на  окне  . Завтра кот
       сидеть на  окне  и смотреть

>>> both = we.extract("Кот и собака дремали на окне. Завтра кот будет смотреть на птиц, а собака - спать на полу.")
>>> delta({"кот": target, "собака": reference, "кот и собака": both}, n_mfw=10).round(2)
               кот  собака  кот и собака
кот           0.00    1.74          0.96
собака        1.74    0.00          1.11
кот и собака  0.96    1.11          0.00
>>> [(z.word, round(z.zeta, 2)) for z in zeta(target, reference, segment_size=5, top_n=2)]
[('на', 0.67), ('кот', 0.6)]
```

More in the docs: [corpus measures](https://sergeyshk.github.io/ruTS/en/corpus/keyness/), [stylometry](https://sergeyshk.github.io/ruTS/en/corpus/stylometry/).

</details>

<details>
<summary><b>Datasets</b></summary>

<br>

Preprocessed datasets:

*   [sov_chrest_lit](https://sergeyshk.github.io/ruTS/en/datasets/sovchlit/) - soviet reading-books for literature classes
*   [stalin_works](https://sergeyshk.github.io/ruTS/en/datasets/stalinworks/) - the collected works of Stalin
*   [freq2011](https://sergeyshk.github.io/ruTS/en/datasets/freq2011/) - the Lyashevskaya-Sharoff frequency dictionary: 52,138 lemmas of the Russian National Corpus
*   [texts_by_grade](https://sergeyshk.github.io/ruTS/en/datasets/textsbygrade/) - texts with grade labels from the Plain Russian Language project (CC0)
*   [poetry_corpus](https://sergeyshk.github.io/ruTS/en/datasets/poetrycorpus/) - Ilya Gusev's PoetryCorpus: 16,405 poems by 194 authors (Apache-2.0)
*   [russian_literature](https://sergeyshk.github.io/ruTS/en/datasets/russianliterature/) - the RusLit collection of Russian classics: 373 works by 12 authors (public domain)
*   [stress_dict](https://sergeyshk.github.io/ruTS/en/datasets/stressdict/) - Ilya Koziev's stress dictionary: 1.68 million word forms (CC0)

Texts come plain or as records with metadata, filtered by various criteria.

```python
>>> from pprint import pprint
>>> from ruts.datasets import SovChLit

>>> sc = SovChLit()
>>> sc.info
{'Наименование': 'sov_chrest_lit',
 'url': 'https://dataverse.harvard.edu/file.xhtml?fileId=3670902&version=DRAFT',
 'description': 'Корпус советских хрестоматий по литературе',
 'author': 'Шкарин С.С.'}

>>> for record in sc.get_records(max_len=100, category='Весна', limit=1):
...     pprint(record)
{'author': 'С. Маршак',
 'book': 'Родная речь. Книга для чтения в I классе начальной школы',
 'category': 'Весна',
 'file': PosixPath('.../ruts_data/texts/sov_chrest_lit_v1/grade_1/114'),
 'grade': 1,
 'id': 'grade_1/114',
 'text': 'Рыхлый снег темнеет в марте, тают льдинки на окне.\n'
         'Зайчик бегает по парте и по карте на стене.',
 'title': 'Март',
 'type': 'Стихотворение',
 'year': 1963}
```

A dataset is downloaded once by the `download()` method; before the download `get_texts()` and `get_records()` raise `DatasetNotFoundError` with a hint.

</details>

<details>
<summary><b>Visualizations</b></summary>

<br>

Matplotlib plots accept `ax` and return `Axes`. [Text highlighting](https://sergeyshk.github.io/ruTS/en/visualizers/highlight/) by 15 layers in five groups - readability, syntax, officialese, style, phonics - is rendered in Jupyter as HTML with a legend; six layers are on by default, `layers="all"` enables every layer:

```python
>>> from ruts.visualizers import highlight

>>> text = (
...     "Проект, подготовленный за неделю, был одобрен советом без обсуждения. "
...     "Повышение эффективности использования бюджетных средств обсуждалось, не выходя за рамки регламента. "
...     "Участники, представлявшие региональные министерства, не смогли согласовать позиции по вопросам "
...     "финансирования и распределения ответственности между ведомствами, поскольку каждое из них "
...     "настаивало на собственной трактовке положений соглашения. "
...     "Споры стихли, в кулуарах шумно шептались и шушукались, а решение было отложено до следующего заседания."
... )
>>> ht = highlight(text)
>>> ht.counts
{'long_sents': 1, 'complex_words': 26, 'passive': 3, 'genitive_chains': 2, 'split_predicates': 0, 'cliches': 1}
>>> highlight(text, layers=["verbal_nouns", "connectors", "rare_words"]).counts
{'rare_words': 3, 'verbal_nouns': 9, 'connectors': 4}
>>> ht  # rendered as highlighted text in Jupyter, the markup is available via ht.to_html()
HighlightedText(counts={...})
```

<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/ruTS/master/docs/img/highlight.png" alt="Text highlighting" width="760">
</p>

```python
>>> from collections import Counter
>>> from ruts import WordsExtractor
>>> from ruts.datasets import SovChLit
>>> from ruts.style_stats import is_stopword
>>> from ruts.visualizers import zipf

>>> sc = SovChLit()
>>> text = "\n".join(text for text in sc.get_texts(limit=100))
>>> we = WordsExtractor(use_lexemes=True, filter_nums=True)
>>> tokens_with_count = Counter(word for word in we.extract(text) if not is_stopword(word))
>>> ax = zipf(tokens_with_count, top_n=100, n_labels=10, log=False, show_theory=True, alpha=1.1)
```

<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/ruTS/master/docs/img/zipf.png" alt="Zipf's law" width="520">
</p>

</details>

## Contributing

Bug reports, ideas and pull requests are welcome - [issues](https://github.com/SergeyShk/ruTS/issues) are open. The development environment, the checks before a pull request and the layout of the repository are in [CONTRIBUTING.md](https://github.com/SergeyShk/ruTS/blob/master/CONTRIBUTING.md) (in Russian), the rules of conduct are in the [code of conduct](https://github.com/SergeyShk/ruTS/blob/master/CODE_OF_CONDUCT.md).

## Authors

*   Sergey Shkarin (kouki.sergey@gmail.com)

## License

[MIT](https://github.com/SergeyShk/ruTS/blob/master/LICENSE.txt)

## Citation

If you use **ruTS** in research or software, please cite the library. The Zenodo concept DOI [10.5281/zenodo.22837587](https://doi.org/10.5281/zenodo.22837587) resolves to all versions of the library, and the DOI of a specific version is on its release page; the metadata is in [CITATION.cff](https://github.com/SergeyShk/ruTS/blob/master/CITATION.cff), which GitHub shows under the "Cite this repository" button.

```bibtex
@software{ruTS,
  author = {Sergey Shkarin},
  title = {{ruTS, a library for statistics extraction from texts in Russian}},
  year = 2026,
  doi = {10.5281/zenodo.22837587},
  url = {https://github.com/SergeyShk/ruTS}
}
```
