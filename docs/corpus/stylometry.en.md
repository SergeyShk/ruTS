# Stylometry

--8<-- "corpus/stylometry.md:stylometry"

The functions are those of the [anyTS](https://sergeyshk.github.io/anyTS/corpus/stylometry/) core, with the [profile of the function words](#function_words_profile) of Russian added as a feature of an author. The units of a text come from [`WordsExtractor`](../extractors/words.md) - word forms and lemmas - and [`CharNgramsExtractor`](../extractors/char_ngrams.md).

## Burrows's Delta { #delta }

--8<-- "corpus/stylometry.md:frequency_table"

--8<-- "corpus/stylometry.md:z_scores"

--8<-- "corpus/stylometry.md:delta"

--8<-- "corpus/stylometry.md:delta_profiles"

=== "Code"

    ``` python
    from ruts import WordsExtractor
    from ruts.corpus import delta, delta_profiles, frequency_table

    texts = {
        "А": "Кот сидел на окне и смотрел на птиц. Птицы улетели, и кот уснул на окне.",
        "Б": "Собака лежала на полу и дремала. Потом собака ела и снова дремала на полу.",
        "В": "Завтра кот снова будет сидеть на окне и смотреть на птиц, а собака будет дремать.",
    }
    we = WordsExtractor(lowercase=True)
    corpus = {name: we.extract(text) for name, text in texts.items()}

    frequency_table(corpus, n_mfw=5).round(3)
    delta(corpus, n_mfw=5).round(3)
    delta(corpus, n_mfw=5, variant="cosine").round(3)

    sample = {"?": we.extract("Кот проснулся на окне и снова смотрел на птиц.")}
    delta_profiles(corpus, sample, n_mfw=5).round(3)
    ```

=== "Result"

    ```
          на      и  собака    кот   окне
    А  0.200  0.133   0.000  0.133  0.133
    Б  0.143  0.143   0.143  0.000  0.000
    В  0.133  0.067   0.067  0.067  0.067

           А      Б      В
    А  0.000  1.563  1.277
    Б  1.563  0.000  1.033
    В  1.277  1.033  0.000

           А      Б      В
    А  0.000  1.782  1.452
    Б  1.782  0.000  1.202
    В  1.452  1.202  0.000

           А     Б     В
    ?  0.364  1.66  1.16
    ```

## Rolling Delta { #rolling_delta }

--8<-- "corpus/stylometry.md:rolling_delta"

=== "Code"

    ``` python
    from ruts.corpus import rolling_delta

    rolling_delta(corpus, corpus["А"] + corpus["Б"], window=6, step=3, n_mfw=10).round(3)
    ```

=== "Result"

    ```
            А      Б      В
    3   0.197  1.132  0.801
    6   0.296  1.132  0.702
    9   0.292  1.138  0.801
    12  0.197  1.132  0.801
    15  0.988  1.230  1.048
    18  0.804  0.330  1.015
    21  1.298  0.165  1.509
    24  1.298  0.165  1.509
    ```

## Zeta { #zeta }

--8<-- "corpus/stylometry.md:zeta"

=== "Code"

    ``` python
    from ruts.corpus import zeta

    zeta(corpus["А"], corpus["Б"], segment_size=5, top_n=2)
    zeta(corpus["А"], corpus["Б"], segment_size=5)[-1]
    ```

=== "Result"

    ```
    [ZetaScore(word='кот', share_target=0.6666666666666666, share_comparison=0.0, zeta=0.6666666666666666, log_zeta=2.0), ZetaScore(word='окне', share_target=0.6666666666666666, share_comparison=0.0, zeta=0.6666666666666666, log_zeta=2.0)]
    ZetaScore(word='собака', share_target=0.0, share_comparison=0.6666666666666666, zeta=-0.6666666666666666, log_zeta=-2.0)
    ```

--8<-- "corpus/stylometry.md:zeta_segments"

=== "Code"

    ``` python
    from ruts.corpus import zeta_segments

    scores = zeta(corpus["А"], corpus["Б"], segment_size=5)
    preferred = [score.word for score in scores if score.zeta > 0]
    avoided = [score.word for score in scores if score.zeta < 0]
    zeta_segments(corpus, preferred, avoided, segment_size=5).round(3)
    ```

=== "Result"

    ```
      corpus  preferred  avoided
    0      А      0.444    0.000
    1      А      0.556    0.000
    2      А      0.444    0.000
    3      Б      0.111    0.429
    4      Б      0.000    0.571
    5      Б      0.111    0.429
    6      В      0.111    0.143
    7      В      0.222    0.000
    8      В      0.111    0.143
    ```

## Kilgarriff's chi-square { #kilgarriff_chi2 }

--8<-- "corpus/stylometry.md:kilgarriff_chi2"

=== "Code"

    ``` python
    from ruts.corpus import kilgarriff_chi2

    round(kilgarriff_chi2(corpus["А"], corpus["Б"], n_mfw=5), 3)
    ```

=== "Result"

    ```
    6.018
    ```

## Mendenhall curve { #mendenhall }

--8<-- "corpus/stylometry.md:mendenhall_curve"

--8<-- "corpus/stylometry.md:mendenhall_distance"

=== "Code"

    ``` python
    from ruts.corpus import mendenhall_curve, mendenhall_distance

    {length: round(share, 3) for length, share in mendenhall_curve(corpus["А"]).items()}
    round(mendenhall_distance(corpus["А"], corpus["Б"]), 3)
    ```

=== "Result"

    ```
    {1: 0.133, 2: 0.2, 3: 0.133, 4: 0.2, 5: 0.2, 7: 0.133}
    0.353
    ```

## Function word profile { #function_words_profile }

``` {.python .signature}
function_words_profile(source)
```

The shares of adpositions, coordinating and subordinating conjunctions, particles, pronouns, determiners and interjections (`ruts.constants.FUNCTION_UD_POS`: `ADP`, `CCONJ`, `SCONJ`, `PART`, `PRON`, `DET`, `INTJ`) among the words of the text - by the first ruMorph analysis for a list of words and by the annotation for a `Document`, or, without the parts of speech in it, by the analysis in the context of the sentences; punctuation is not counted. Function words do not depend on the topic, so their profile is a classic authorship feature (the Marusenko school).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `source` | `list[str]` / `Document` | - | Words of the text or a `Document` |

Raises:

- `SourceTypeError` - a source that is neither a list of strings nor a `Document`;
- `SourceError` - a source without words.

=== "Code"

    ``` python
    from ruts.corpus import function_words_profile

    {pos: round(share, 3) for pos, share in function_words_profile(corpus["А"]).items()}
    ```

=== "Result"

    ```
    {'ADP': 0.2, 'CCONJ': 0.133, 'SCONJ': 0.0, 'PART': 0.0, 'PRON': 0.0, 'DET': 0.0, 'INTJ': 0.0}
    ```
