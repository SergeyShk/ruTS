# SEO style metrics

``` {.python .signature}
StyleStats(source, *, words_extractor=None, stopwords=None, top_n=10, cliches=None, nausea_stopwords=None)
```

--8<-- "stats/style_stats.md:StyleStats"

The class extends the `StyleStats` of the [anyTS](https://sergeyshk.github.io/anyTS/stats/style_stats/) core with the hooks of Russian of the metric cards. The class finds the stop words, the water and the parenthetical words by the [ruMorph](https://github.com/SergeyShk/ruMorph) analysis in the context of the sentence. The functions of the module, the nouns, and the nausea and the water on the words of an extractor take the first analysis of a word. The words of the document are not lemmatized, so the forms of one word count as different words, as in Advego; to compute by lemmas, pass the Russian [`WordsExtractor`](../extractors/words.md) with `use_lexemes=True` and `lowercase=True`. The words are compared with the stop words, the phrases and the keywords ignoring case and the letter ё (`normalize_yo`). The words of the document lose their stress marks and the period of an abbreviation (`ruts.utils.document_words`). The `print_stats` table and the error messages are in Russian (`STYLE_STATS_DESC` and `CORE_MESSAGES` of `ruts.constants`).

=== "Code"

    ``` python
    from ruts import StyleStats

    text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
    StyleStats(text).print_stats()
    ```

=== "Result"

    ```
                         Метрика                     | Значение
    ------------------------------------------------------------
    Классическая тошнота                             |   1.73
    Академическая тошнота (%)                        |  53.33
    Водность (%)                                     |  33.33
    Заспамленность (%)                               |  26.67
    Естественность по Ципфу (%)                      |  33.33
    Отглагольные существительные (% существительных) |   0.00
    Производные предлоги (на 100 слов)               |   0.00
    Вводные слова (на 100 слов)                      |   0.00
    Штампы (на 100 слов)                             |   0.00
    ```

## Parameters

--8<-- "stats/style_stats.md:StyleStats-parameters"

`NAUSEA_TOP_N` is a constant of `anyts.constants`.

## Attributes

--8<-- "stats/style_stats.md:StyleStats-attributes"

## Metrics

--8<-- "stats/style_stats.md:StyleStats-metrics"

The bands of the cards are the norms of [Advego](https://advego.com/text/seo/) and [Text.ru](https://text.ru/seo), in Russian (`STYLE_NORMS`), which [`describe`](#methods) reads. They are guidelines of the services for website texts of several hundred words: on short texts nausea and spam are uninformative, and the norms do not apply to fiction. The spam score, the naturalness by Zipf's law and the markers of the officialese have no norms, and `describe` gives `None` for them.

<div class="metric-card" markdown>

### Classic nausea { #classic_nausea }

`classic_nausea` · [Advego](https://advego.com/text/seo/)
{ .metric-meta }

--8<-- "stats/style_stats.md:calc_classic_nausea"

| Value | Reading |
| :---- | :------ |
| `[0, 5]` | the Advego norm |
| `(5, 7]` | at the upper bound of the Advego norm |
| `(7, ∞)` | above the Advego norm |

</div>

<div class="metric-card" markdown>

### Academic nausea { #academic_nausea }

`academic_nausea` · `nausea_words()` · [Advego](https://advego.com/text/seo/)
{ .metric-meta }

``` {.python .signature}
calc_academic_nausea(text, *, top_n=10, stopwords=None)
```

The share of the occurrences of the `top_n` most frequent significant words among all the words, in percent.

$$
100 \cdot \frac{\sum_{w \in \textrm{top}_n} f_w}{\textrm{Number of words}}
$$

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `top_n` | `int` | `10` | Number of the most frequent words |
| `stopwords` | `list[str]` | `None` | Stop words; without them `is_stopword` decides |

| Value | Reading |
| :---- | :------ |
| `[0, 5)` | below the Advego norm |
| `[5, 15]` | the Advego norm |
| `(15, 100]` | above the Advego norm |

``` {.python .signature}
find_nausea_words(text, *, top_n=10, stopwords=None)
```

The `top_n` most frequent words without the stop words, those the academic nausea counts, with their occurrences: the most frequent first, words of equal frequency in the order of the text.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `top_n` | `int` | `10` | Number of the most frequent words |
| `stopwords` | `list[str]` | `None` | Stop words; without them `is_stopword` decides |

``` {.python .signature}
is_stopword(word)
```

Whether a word is insignificant for the academic nausea: conjunctions, particles, prepositions, pronouns, determiners and interjections (`STOPWORD_POS`: `CCONJ`, `SCONJ`, `PART`, `ADP`, `PRON`, `DET`, `INTJ`), predicatives (надо, можно, нет) and бы, demonstrative, interrogative and relative adverbs (там, тогда, где, почему) and the parenthetical words of `is_parenthetical`.

=== "Code"

    ``` python
    from ruts.style_stats import find_nausea_words

    find_nausea_words(["кот", "и", "кот", "и", "пес"], top_n=1)
    ```

=== "Result"

    ```
    {'кот': 2}
    ```

</div>

<div class="metric-card" markdown>

### Water content { #water }

`water` · [Text.ru](https://text.ru/seo)
{ .metric-meta }

``` {.python .signature}
calc_water(text, *, stopwords=None)
```

The share of the words without content, in percent: the words of `stopwords` or, without the list, the words of `is_water_word`. Advego's "water" is a different indicator; it is not implemented here.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `stopwords` | `list[str]` | `None` | Water words |

| Value | Reading |
| :---- | :------ |
| `[0, 15)` | natural water content by Text.ru |
| `[15, 30]` | excessive water content by Text.ru |
| `(30, 100]` | high water content by Text.ru |

``` {.python .signature}
is_water_word(word)
```

Whether a word is "water": conjunctions, particles (and бы), pronominal nouns and interjections (`WATER_POS`: `CCONJ`, `SCONJ`, `PART`, `PRON`, `INTJ`), его, её, их and the parenthetical words of `is_parenthetical`. Prepositions, determiners and predicatives, unlike in `is_stopword`, are not water.

</div>

<div class="metric-card" markdown>

### Spam score { #spam }

`spam`
{ .metric-meta }

--8<-- "stats/style_stats.md:calc_spam"

</div>

<div class="metric-card" markdown>

### Naturalness by Zipf's law { #zipf_naturalness }

`zipf_naturalness`
{ .metric-meta }

``` {.python .signature}
calc_zipf_naturalness(text, *, top_n=10)
```

The agreement of the frequencies of the most frequent words with the ideal distribution of [Zipf's law](https://en.wikipedia.org/wiki/Zipf's_law), $f_r = f_1 / r$, where $f_1$ is the frequency of the most frequent word and $r$ the rank. The ranks run from 2 to $R = \min(\textrm{top}_n, V, f_1)$, where $V$ is the number of lexemes. Negative values are cut to 0. Without ranks to compare - all the words hapaxes, one lexeme or `top_n` below 2 - the value is `nan`.

$$
100 \cdot \left(1 - \frac{1}{R - 1} \sum_{r=2}^{R} \frac{|r \cdot f_r - f_1|}{f_1}\right)
$$

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `top_n` | `int` | `10` | Number of the most frequent words |

</div>

<div class="metric-card" markdown>

### Verbal nouns { #verbal_nouns }

`verbal_nouns`
{ .metric-meta }

``` {.python .signature}
calc_verbal_nouns(nouns)
```

The share of the verbal nouns among the lemmas of the nouns, in percent; `nan` without nouns. A noun is verbal when its lemma ends with a suffix of `VERBAL_NOUN_SUFFIXES` (-ние, -нье, -тие, -тье, -ствие, -ция) or belongs to `VERBAL_NOUN_LEMMAS` (производство, руководство). Frequent words with the same suffixes that do not denote an action (здание, станция), listed in `NON_VERBAL_NOUN_LEMMAS`, are not counted. The function takes the lemmas of the words tagged `NOUN`, not the words: a noun and a verb form may be spelt alike («стали»). `find_verbal_nouns(text)` returns the bounds of the verbal nouns of a list of words, by their first ruMorph analysis, as slices of the list.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `nouns` | `list[str]` | - | Lemmas of the nouns |

Raises:

- `SourceTypeError` - nouns that are not a list of strings.

``` {.python .signature}
noun_lemmas(doc)
```

The lemmas of the words of a `Document` tagged `NOUN`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `doc` | `Document` | - | Document |

Raises:

- `SourceTypeError` - a source that is not a `Document`;
- `SourceError` - a source without the parts of speech or the lemmas.

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.style_stats import calc_verbal_nouns, noun_lemmas

    lemmas = noun_lemmas(parse_document("Решение вопроса затянулось."))
    lemmas, calc_verbal_nouns(lemmas)
    ```

=== "Result"

    ```
    (['решение', 'вопрос'], 50.0)
    ```

</div>

<div class="metric-card" markdown>

### Compound prepositions and cliches { #phrase_density }

`compound_prepositions` · `cliches`
{ .metric-meta }

``` {.python .signature}
calc_phrase_density(text, phrases)
```

The occurrences of the phrases of a list per 100 words. A phrase starting with an infinitive (after «не» too) is found in any form of its verb, participles and gerunds included («имело место», «доведено до сведения»); `expand_phrases(text, phrases)` gives these variants from the text with their phrases. `StyleStats` counts this way the compound prepositions of `COMPOUND_PREPOSITIONS` (в целях, в связи с) and the cliches `cliches`, by default of `OFFICIALESE_CLICHES` (на сегодняшний день, иметь место). `is_cliche_in_context(text, phrase, start, end)` checks an occurrence of a cliche in its context: «в свете» counts only before a word in the genitive other than a source of light or a time of day (в свете решений, but not жить в свете or в свете фонаря), «на местах» except after a verb of position, before a genitive and before «где» (организуются на местах, but not стояли на местах or на местах боев).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `phrases` | `list[str]` | - | Phrases with words separated by spaces |

</div>

<div class="metric-card" markdown>

### Parenthetical words { #parentheticals }

`parentheticals`
{ .metric-meta }

``` {.python .signature}
calc_parentheticals(text)
```

The number of parenthetical words per 100 words: the phrases of `PARENTHETICALS` (таким образом, как правило) and, outside them, the single parenthetical words of `is_parenthetical(word)` - with the label `Prnt` (конечно, кстати) or with a lemma of `PARENTHETICAL_WORDS` (небось). `StyleStats` counts a phrase only when it starts the sentence or a punctuation mark sets it off from a neighbouring word of the same sentence («может быть, он прав», but neither «не может быть сомнения» nor «этого не может быть»). `find_parentheticals(text)` returns the bounds of the words and phrases found as slices of the list.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |

</div>

<div class="metric-card" markdown>

### Keyword density { #keyword_density }

`keyword_density(*keywords)` · [Text.ru](https://text.ru/seo)
{ .metric-meta }

``` {.python .signature}
calc_keyword_density(text, keywords)
```

The occurrences of every keyword per 100 words. A keyword of several words separated by spaces is a sequence of words whose occurrences may overlap; the keywords of a set come in sorted order.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `list[str]` | - | List of words |
| `keywords` | `list[str]` | - | Keywords or phrases |

</div>

The functions check their arguments: words, stop words, keywords and phrases that are not a list of strings raise `SourceTypeError`, and a `top_n` that is not an integer of at least one `ParameterError`.

## Methods { #methods }

--8<-- "stats/style_stats.md:StyleStats-keyword_density"

--8<-- "stats/style_stats.md:StyleStats-markers"

=== "Code"

    ``` python
    from ruts import StyleStats

    text = "В целях повышения качества в кратчайшие сроки, как правило, проводится проверка"
    StyleStats(text).markers()
    StyleStats(text, top_n=2).nausea_words()
    ```

=== "Result"

    ```
    {'verbal_nouns': ('повышения',),
     'compound_prepositions': ('в целях',),
     'parentheticals': ('как правило',),
     'cliches': ('в кратчайшие сроки',)}
    {'целях': 1, 'повышения': 1}
    ```

The other methods - `get_stats`, `to_dataframe`, [`by_parts`](basic_stats.md#by_parts), `print_stats` and `describe` - are those of the [statistics interface](https://sergeyshk.github.io/anyTS/stats/stats/) of the anyTS core.

=== "Code"

    ``` python
    from ruts import StyleStats

    text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
    ss = StyleStats(text)
    ss.keyword_density("когда", "нет а")
    ss.describe("water"), ss.describe("cliches")
    ss.get_stats()
    ```

=== "Result"

    ```
    {'когда': 20.0, 'нет а': 13.333333333333334}
    ('высокая водность по Text.ru', None)
    {'classic_nausea': 1.7320508075688772,
     'academic_nausea': 53.333333333333336,
     'water': 33.333333333333336,
     'spam': 26.666666666666668,
     'zipf_naturalness': 33.333333333333336,
     'verbal_nouns': 0.0,
     'compound_prepositions': 0.0,
     'parentheticals': 0.0,
     'cliches': 0.0}
    ```
