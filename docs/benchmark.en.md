# Comparison with textstat and textacy

The grade estimates of ruTS, [textstat](https://github.com/textstat/textstat) 0.7.13 (`set_lang("ru")`) and [textacy](https://textacy.readthedocs.io/) 0.13 (spaCy model `ru_core_news_sm` 3.8) on texts of a known grade: the Flesch-Kincaid test, the Flesch reading ease and the consensus grade - `consensus_grade` of ruTS, `text_standard` of textstat; textacy has none. All three compute the Flesch index with the coefficients of Oborneva, so its rows compare only the counts of sentences, words and syllables; textstat and textacy compute the other formulas with the English coefficients, ruTS with the preset `plainrussian`.

## Grade accuracy

Spearman's ρ is the agreement of the estimate with the grade in the order of the texts (negative for the Flesch index: the higher the grade, the lower the index), the error is the mean absolute difference between the estimate and the grade, the deviation is its signed median.

The textbooks of the corpus of [Ivanov (2022)](https://doi.org/10.3389/frai.2022.1008411): 915 windows of 500 words, up to 30 from each of 38 textbooks of grades 1-11 - the same as for the educational [stage norms](stats/readability_stats.md#level_norms).

| Estimate | Spearman's ρ | Error, grades | Deviation, grades |
| :------- | :----------- | :------------ | :---------------- |
| ruTS: consensus grade | 0.81 | 3.6 | +3.5 |
| ruTS: Flesch-Kincaid test | 0.77 | 4.0 | +3.8 |
| ruTS: Flesch index | -0.77 | - | - |
| textstat: consensus grade | 0.74 | 9.1 | +9.0 |
| textstat: Flesch-Kincaid test | 0.76 | 10.8 | +10.9 |
| textstat: Flesch index | -0.76 | - | - |
| textacy: Flesch-Kincaid test | 0.81 | 10.7 | +10.8 |
| textacy: Flesch index | -0.79 | - | - |

The school texts of [`TextsByGrade`](datasets/textsbygrade.md), 51 texts of grades 1-11; the coefficients of `plainrussian` were fitted on this dataset.

| Estimate | Spearman's ρ | Error, grades | Deviation, grades |
| :------- | :----------- | :------------ | :---------------- |
| ruTS: consensus grade | 0.56 | 2.7 | -0.5 |
| ruTS: Flesch-Kincaid test | 0.53 | 2.9 | -0.8 |
| ruTS: Flesch index | -0.53 | - | - |
| textstat: consensus grade | 0.61 | 7.2 | +7.0 |
| textstat: Flesch-Kincaid test | 0.53 | 8.4 | +8.9 |
| textstat: Flesch index | -0.54 | - | - |
| textacy: Flesch-Kincaid test | 0.51 | 8.1 | +8.6 |
| textacy: Flesch index | -0.50 | - | - |

The Flesch-Kincaid test and the Flesch index order the texts closely in all three libraries: the formulas rest on the sentence length and the syllables per word. The consensus grade of ruTS orders the textbooks better than that of textstat (0.81 against 0.74), on `TextsByGrade` textstat is a little higher (0.61 against 0.56). The main difference is the scale: with the English coefficients the grade of a Russian text comes out 7-11 grades above the real one. The error of ruTS on the textbooks is almost entirely a shift of 3.5 grades up (the formulas rate the educational texts above their grade); on `TextsByGrade` there is almost no shift.

## Speed

One pass over the 915 windows of the textbooks (3.4 million characters) on an Apple M3 Pro with Python 3.11; for textacy it includes the spaCy parse, without which its formulas are not computed. The table gives the median of three runs, which differ by up to 15 %.

| Library | Time, s | Thousand characters per second |
| :------ | :------ | :----------------------------- |
| ruTS | 1.5 | 2229 |
| textstat | 3.6 | 964 |
| textacy | 77.1 | 44 |

## Reproduction

The script [`scripts/benchmark.py`](https://github.com/SergeyShk/ruTS/blob/master/scripts/benchmark.py) runs in a clone of the repository and on the first run downloads the corpus of textbooks (19 MB) and the dataset `TextsByGrade` into the given folder:

``` bash
uv run --with textstat==0.7.13 --with textacy==0.13.0 \
    --with "ru_core_news_sm @ https://github.com/explosion/spacy-models/releases/download/ru_core_news_sm-3.8.0/ru_core_news_sm-3.8.0-py3-none-any.whl" \
    python scripts/benchmark.py benchmark_data
```
