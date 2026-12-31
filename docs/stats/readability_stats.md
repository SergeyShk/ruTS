# Метрики удобочитаемости

``` {.python .signature}
ReadabilityStats(source, *, sents_extractor=None, words_extractor=None, preset=None, filter_nums=None)
```

<!-- core: stats/readability_stats.md:ReadabilityStats cb513c1 -->
Метрики [удобочитаемости](https://ru.wikipedia.org/wiki/%D0%A3%D0%B4%D0%BE%D0%B1%D0%BE%D1%87%D0%B8%D1%82%D0%B0%D0%B5%D0%BC%D0%BE%D1%81%D1%82%D1%8C) текста по его базовым статистикам: средней длине предложения в словах, средней длине слова в слогах или буквах, доле сложных и длинных слов и вариативности длины слова. Источник данных - текст, `Document` библиотеки [anySeg](https://github.com/SergeyShk/anySeg) или готовые базовые статистики, которые берутся как есть; экстракторы передаются базовым статистикам остальных источников. Формулы считают только буквы учтенных слов, поэтому экстрактор слов, который отбрасывает слова, не удлиняет среднее слово.

Метрики - свойства, которые вычисляются при каждом обращении, поэтому изменение `coefficients` объекта действует сразу.

Исключения:

- `SourceTypeError` - источник, который не строка, не `Document` и не базовые статистики, базовые статистики не того класса, что у библиотеки, экстрактор другого типа, источник, кроме базовых статистик, для класса без `basic_stats_class`;
- `SourceError` - источник без слов или предложений;
- `ParameterError` - неизвестный пресет или пресет, который не строка.

Класс расширяет `ReadabilityStats` ядра [anyTS](https://sergeyshk.github.io/anyTS/stats/readability_stats/) для русского языка: [базовые статистики](basic_stats.md) ruTS, [пресеты](#presets) коэффициентов, русские формулы, шкалы и скорости чтения. Таблица `print_stats` и сообщения об ошибках - по-русски (`READABILITY_STATS_DESC` и `CORE_MESSAGES` из `ruts.constants`).

=== "Код"

    ``` python
    from ruts import ReadabilityStats

    text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
    rs = ReadabilityStats(text)
    rs.print_stats()
    ```

=== "Результат"

    ```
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
    ```

## Параметры

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `source` | `str` / `Document` / `BasicStats` | - | Источник данных (строка, объект Document или готовые базовые статистики) |
| `sents_extractor` | `SentsExtractor` | `None` | Инструмент для извлечения предложений, не используется для готового `BasicStats` |
| `words_extractor` | `WordsExtractor` | `None` | Инструмент для извлечения слов, не используется для готового `BasicStats` |
| `preset` | `str` | `None` | Пресет коэффициентов: `plainrussian`, `fiction` или `academic`; `None` - атрибут класса `default_preset`, в ruTS `plainrussian` |
| `filter_nums` | `bool` | `None` | Не считать числа словами; `None` - атрибут класса `filter_nums`, в ruTS `True`, для готового `BasicStats` - как в нем, другое значение дает `ParameterError` |

Объект хранит базовые статистики текста в `bs`, название пресета - в `preset` (только для чтения), коэффициенты пресета - в `coefficients`, копии, которую можно менять для отдельного объекта. Базовые статистики можно передать объекту другого пресета: `ReadabilityStats(rs.bs, preset="fiction")`. Готовый `BasicStats(text)` считает числа словами; оценки `ReadabilityStats(text)` дает `BasicStats(text, filter_nums=True)`.

## Пресеты коэффициентов { #presets }

Пресеты различаются коэффициентами теста Флеша-Кинкайда и индекса Флеша; коэффициенты индексов Колман-Лиау, SMOG и ARI во всех пресетах - из проекта plainrussian, остальные формулы от пресета не зависят.

| Пресет | Источник | Корпус | Тест Флеша-Кинкайда | Индекс Флеша |
| :----- | :------- | :----- | :------------------ | :----------- |
| `plainrussian` | [Plain Russian Language](https://github.com/infoculture/plainrussian) (Бегтин) | 55 текстов с метками класса | `0.318·ASL + 14.2·ASW − 30.5` | `206.835 − 1.3·ASL − 60.1·ASW` (Оборнева, вариант А) |
| `fiction` | Оборнева (2005/2006) | около 6 млн слов художественных текстов | `0.5·ASL + 8.4·ASW − 15.59` | `206.835 − 1.3·ASL − 60.1·ASW` (вариант А) |
| `academic` | Соловьёв, Иванов, Солнышкина (2018); Солнышкина и Кисельников (2015) | 14 учебников обществознания для 5-11 классов | `0.36·ASL + 5.76·ASW − 11.97` (FKG_SIS) | `206.836 − 1.52·ASL − 65.14·ASW` (Оборнева, вариант Б) |

Здесь ASL - среднее число слов в предложении, ASW - среднее число слогов в слове. Справочник всех коэффициентов - `ruts.constants.READABILITY_PRESETS`.

=== "Код"

    ``` python
    ReadabilityStats(text).flesch_kincaid_grade
    ReadabilityStats(text, preset="fiction").flesch_kincaid_grade
    ReadabilityStats(text, preset="academic").flesch_kincaid_grade
    ```

=== "Результат"

    ```
    -2.0633333333333326
    5.91
    3.0299999999999994
    ```

На наборе [`TextsByGrade`](../datasets/textsbygrade.md), на котором подбирались коэффициенты `plainrussian`, пресеты одинаково согласуются с меткой класса - корреляция Спирмена теста Флеша-Кинкайда у `plainrussian` 0.80, у `fiction` и `academic` 0.79, - но дают разную шкалу, медианы теста по группам меток:

| Метка | Текстов | `plainrussian` | `fiction` | `academic` |
| :---- | :------ | :------------- | :-------- | :--------- |
| 1 | 11 | 2.6 | 6.9 | 3.6 |
| 3-4 | 10 | 4.1 | 8.6 | 4.8 |
| 5-9 | 12 | 4.4 | 8.6 | 4.8 |
| 10-11 | 18 | 6.9 | 11.9 | 7.2 |
| 12-17 | 17 | 23.9 | 24.4 | 15.9 |
| 1 ([`SovChLit`](../datasets/sovchlit.md)) | 179 | 1.3 | 6.0 | 3.0 |

На школьных текстах (метки 1-11) тест с пресетом `fiction` выше метки примерно на четыре класса (медиана отклонения +3.7 против −0.8 у `plainrussian` и −0.1 у `academic`). Для класса читателя подходят `plainrussian` и `academic`, а `fiction` - для сравнения с работами на коэффициентах Оборневой. Сводный класс зависит от пресета меньше: его медиана на `TextsByGrade` 7.75 у `fiction` и 6.75 у `plainrussian`.

## Метрики

Формулу считает функция из ее карточки по количествам `bs`. Формулы ядра берут коэффициенты из `coefficients`, а формулы Соловьёва, Иванова, Солнышкиной, Мацковского и Дейла-Чейла - из своих функций, и `coefficients` на них не действует. Формула дает `nan`, если количество слов или предложений, на которое она делит, равно нулю, а количество, которое не целое число или отрицательно, дает `ParameterError`. Формулы других языков с исходными коэффициентами считает класс [`UnadaptedReadabilityStats`](unadapted_readability_stats.md).

| Метрика | Что измеряет | Диапазон | Чем больше, тем |
| :------ | :----------- | :------- | :-------------- |
| [`flesch_kincaid_grade`](#flesch_kincaid_grade) | Класс по длине предложения и слогам на слово | годы обучения, ниже 0 у простейших текстов | сложнее текст |
| [`flesch_reading_ease`](#flesch_reading_ease) | Легкость чтения по длине предложения и слогам на слово | номинально 0-100, выше 100 у простейших текстов и ниже 0 у сложнейших | легче текст |
| [`coleman_liau_index`](#coleman_liau_index) | Класс по буквам и предложениям на 100 слов | годы обучения, ниже 0 у простейших текстов | сложнее текст |
| [`smog_index`](#smog_index) | Класс по сложным словам на предложение | годы обучения | сложнее текст |
| [`automated_readability_index`](#automated_readability_index) | Класс по буквам на слово и длине предложения | годы обучения, ниже 0 у простейших текстов | сложнее текст |
| [`lix`](#lix) | Длина предложения и доля длинных слов | от 0 | сложнее текст |
| [`rix`](#rix) | Длинные слова на предложение | от 0 | сложнее текст |
| [`sis_grade`](#sis_grade) | Класс по длине предложения и буквам на слово | класс школы, ниже 0 у простейших текстов | сложнее текст |
| [`matskovsky_index`](#matskovsky_index) | Длина предложения и доля сложных слов | от 0 | сложнее текст |
| [`tuldava`](#tuldava) | Слоги на слово и логарифм длины предложения | от 0 | сложнее текст |
| [`dale_chall_index`](#dale_chall_index) | Класс по доле сложных слов и длине предложения | годы обучения | сложнее текст |
| [`gunning_fog_index`](#gunning_fog_index) | Класс по длине предложения и доле сложных слов | годы обучения | сложнее текст |
| [`consensus_grade`](#consensus_grade) | Медиана формул класса и индекса Флеша как класса | годы обучения, ниже 0 у простейших текстов | сложнее текст |
| [`reading_time`](#reading_time) | Время чтения при скорости `reading_speed` | минуты, больше 0 | длиннее текст |
| [`mu_index`](#mu_index) | Средняя длина слова в буквах против ее дисперсии; вне `get_stats` | больше 0, `nan` меньше чем с двумя словами или без вариативности | легче текст |

<div class="metric-card" markdown>

### Тест Флеша-Кинкайда { #flesch_kincaid_grade }

`flesch_kincaid_grade` · Kincaid et al., 1975
{ .metric-meta }

``` {.python .signature}
calc_flesch_kincaid_grade(n_syllables, n_words, n_sents, *, a=0.318, b=14.2, c=30.5)
```

<!-- core: stats/readability_stats.md:calc_flesch_kincaid_grade d833b41 -->
Число лет обучения, необходимых для чтения текста, по средней длине предложения в словах и средней длине слова в слогах.

$$
a \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + b \cdot \frac{\textrm{Количество слогов}}{\textrm{Количество слов}} - c
$$

Коэффициенты по умолчанию - из проекта [Plain Russian Language](https://github.com/infoculture/plainrussian), другие дают [пресеты](#presets).

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_syllables` | `int` | - | Количество слогов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `0.318` | Коэффициент a, при средней длине предложения |
| `b` | `float` | `14.2` | Коэффициент b, при средней длине слова |
| `c` | `float` | `30.5` | Коэффициент c, свободный член |

</div>

<div class="metric-card" markdown>

### Индекс удобочитаемости Флеша { #flesch_reading_ease }

`flesch_reading_ease` · Flesch, 1948
{ .metric-meta }

``` {.python .signature}
calc_flesch_reading_ease(n_syllables, n_words, n_sents, *, a=1.3, b=60.1, c=206.835)
```

<!-- core: stats/readability_stats.md:calc_flesch_reading_ease b94d937 -->
Легкость чтения текста по средней длине предложения в словах и средней длине слова в слогах.

$$
c - a \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} - b \cdot \frac{\textrm{Количество слогов}}{\textrm{Количество слов}}
$$

Коэффициенты по умолчанию - Оборневой (2005/2006, вариант А), вариант Б дает пресет `academic`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_syllables` | `int` | - | Количество слогов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `1.3` | Коэффициент a, при средней длине предложения |
| `b` | `float` | `60.1` | Коэффициент b, при средней длине слова |
| `c` | `float` | `206.835` | Коэффициент c, свободный член |

Полосы `describe` - шкала `ruts.constants.READING_EASE_LEVELS`:

| Значение | Прочтение |
| :------- | :-------- |
| `[90; ∞)` | 5-й класс |
| `[80; 90)` | 6-й класс |
| `[70; 80)` | 7-й класс |
| `[60; 70)` | 8-й и 9-й класс |
| `[50; 60)` | 10-й и 11-й класс |
| `[30; 50)` | университет |
| `(−∞; 30)` | выпускник университета |

</div>

<div class="metric-card" markdown>

### Индекс Колман-Лиау { #coleman_liau_index }

`coleman_liau_index` · Coleman and Liau, 1975
{ .metric-meta }

``` {.python .signature}
calc_coleman_liau_index(n_letters, n_words, n_sents, *, a=0.055, b=0.35, c=20.33)
```

<!-- core: stats/readability_stats.md:calc_coleman_liau_index beffaf8 -->
Число лет обучения, необходимых для чтения текста, по буквам и предложениям на 100 слов.

$$
a \cdot \frac{100 \cdot \textrm{Количество букв}}{\textrm{Количество слов}} - b \cdot \frac{100 \cdot \textrm{Количество предложений}}{\textrm{Количество слов}} - c
$$

Коэффициенты по умолчанию взяты из проекта [Plain Russian Language](https://github.com/infoculture/plainrussian).

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_letters` | `int` | - | Количество букв в словах |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `0.055` | Коэффициент a, при буквах на 100 слов |
| `b` | `float` | `0.35` | Коэффициент b, при предложениях на 100 слов |
| `c` | `float` | `20.33` | Коэффициент c, свободный член |

</div>

<div class="metric-card" markdown>

### Индекс SMOG { #smog_index }

`smog_index` · McLaughlin, 1969
{ .metric-meta }

``` {.python .signature}
calc_smog_index(n_complex, n_sents, *, a=1.1, b=64.6, c=0.05)
```

<!-- core: stats/readability_stats.md:calc_smog_index 7f5c58f -->
Число лет обучения, необходимых для чтения текста, по сложным словам на предложение. В исходной формуле сложные слова - от трех слогов, а `b` приводит их количество к выборке из 30 предложений.

$$
a \cdot \sqrt{b \cdot \frac{\textrm{Количество сложных слов}}{\textrm{Количество предложений}}} + c
$$

Коэффициенты по умолчанию проекта [Plain Russian Language](https://github.com/infoculture/plainrussian) получены для сложных слов от пяти слогов: `ReadabilityStats` передает в функцию количество таких слов (`ruts.constants.SMOG_COMPLEX_SYL_FACTOR`), а не `n_complex_words` базовых статистик.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_complex` | `int` | - | Количество сложных слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `1.1` | Коэффициент a, при квадратном корне |
| `b` | `float` | `64.6` | Коэффициент b, под квадратным корнем |
| `c` | `float` | `0.05` | Коэффициент c, свободный член |

</div>

<div class="metric-card" markdown>

### Автоматический индекс удобочитаемости (ARI) { #automated_readability_index }

`automated_readability_index` · Smith and Senter, 1967
{ .metric-meta }

``` {.python .signature}
calc_automated_readability_index(n_letters, n_words, n_sents, *, a=6.26, b=0.2805, c=31.04)
```

<!-- core: stats/readability_stats.md:calc_automated_readability_index 74262c1 -->
Число лет обучения, необходимых для чтения текста, по буквам на слово и словам на предложение.

$$
a \cdot \frac{\textrm{Количество букв}}{\textrm{Количество слов}} + b \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} - c
$$

Коэффициенты по умолчанию взяты из проекта [Plain Russian Language](https://github.com/infoculture/plainrussian).

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_letters` | `int` | - | Количество букв в словах |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `6.26` | Коэффициент a, при буквах на слово |
| `b` | `float` | `0.2805` | Коэффициент b, при средней длине предложения |
| `c` | `float` | `31.04` | Коэффициент c, свободный член |

</div>

<div class="metric-card" markdown>

### Индекс удобочитаемости LIX { #lix }

`lix` · Björnsson, 1968
{ .metric-meta }

<!-- core: stats/readability_stats.md:calc_lix e0f164c -->
``` {.python .signature}
calc_lix(n_long_words, n_words, n_sents, *, messages=None)
```

Средняя длина предложения плюс процент длинных слов - слов длиннее шести букв; подбираемых коэффициентов нет. Значения читаются как типы текстов:

| Значение | Текст |
| :------- | :---- |
| `0-30` | очень простые тексты, детские книги |
| `30-40` | простые тексты, художественная литература, газетные статьи |
| `40-50` | тексты средней сложности, журнальные статьи |
| `50-60` | сложные тексты, научно-популярная литература, официальные тексты |
| `60-100` | очень сложные тексты, законы и канцелярский язык |

$$
\frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + \frac{100 \cdot \textrm{Количество длинных слов}}{\textrm{Количество слов}}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_long_words` | `int` | - | Количество длинных слов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `messages` | `dict[str, str]` | `None` | Сообщения об ошибках по ключам вместо русских `CORE_MESSAGES` |

Эти полосы - шкала `describe` (`ruts.constants.LIX_LEVELS`), последняя открыта сверху. `ReadabilityStats` передает в функцию количество слов от 7 букв, а не `n_long_words` базовых статистик ruTS - слов от шести букв.

</div>

<div class="metric-card" markdown>

### Индекс удобочитаемости RIX { #rix }

`rix` · Anderson, 1983
{ .metric-meta }

<!-- core: stats/readability_stats.md:calc_rix b720c06 -->
``` {.python .signature}
calc_rix(n_long_words, n_sents, *, messages=None)
```

Количество длинных слов, длиннее шести букв, на предложение; подбираемых коэффициентов нет. Значения читаются как классы:

| Значение | Класс |
| :------- | :---- |
| `< 0.2` | 1 |
| `0.2-0.5` | 2 |
| `0.5-0.8` | 3 |
| `0.8-1.3` | 4 |
| `1.3-1.8` | 5 |
| `1.8-2.4` | 6 |
| `2.4-3.0` | 7 |
| `3.0-3.7` | 8 |
| `3.7-4.5` | 9 |
| `4.5-5.3` | 10 |
| `5.3-6.2` | 11 |
| `6.2-7.2` | 12 |
| `> 7.2` | университет |

$$
\frac{\textrm{Количество длинных слов}}{\textrm{Количество предложений}}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_long_words` | `int` | - | Количество длинных слов |
| `n_sents` | `int` | - | Количество предложений |
| `messages` | `dict[str, str]` | `None` | Сообщения об ошибках по ключам вместо русских `CORE_MESSAGES` |

Как и для LIX, `ReadabilityStats` передает в функцию количество слов от 7 букв. Полосы `describe` (`ruts.constants.RIX_LEVELS`) - классы Андерсона, полоса 12-го класса входит в 11-й:

| Значение | Прочтение |
| :------- | :-------- |
| `[0; 0.2)` | 1-й класс |
| `[0.2; 0.5)` | 2-й класс |
| `[0.5; 0.8)` | 3-й класс |
| `[0.8; 1.3)` | 4-й класс |
| `[1.3; 1.8)` | 5-й класс |
| `[1.8; 2.4)` | 6-й класс |
| `[2.4; 3.0)` | 7-й класс |
| `[3.0; 3.7)` | 8-й класс |
| `[3.7; 4.5)` | 9-й класс |
| `[4.5; 5.3)` | 10-й класс |
| `[5.3; 7.2)` | 11-й класс |
| `[7.2; ∞)` | университет и выше |

</div>

<div class="metric-card" markdown>

### Формула Соловьёва, Иванова, Солнышкиной { #sis_grade }

`sis_grade` · `sis_grade_by_stage(stage)` · [Соловьёв, Иванов, Солнышкина, 2023](http://ftp.pdmi.ras.ru/pub/publicat/znsl/v529/p140.pdf)
{ .metric-meta }

``` {.python .signature}
calc_sis_grade(n_letters, n_words, n_sents, *, a=-17.5, b=0.56, c=2.45)
```

Класс школы, необходимый для чтения русского академического текста, по средней длине предложения в словах и средней длине слова в буквах. Формула получена на корпусе Russian Academic Corpus из 154 учебников для 2-11 классов (5.7 млн токенов), средняя ошибка - около одного класса. Авторы считали длину предложения в токенах вместе с пунктуацией, поэтому расчет по словам ruTS дает класс чуть ниже.

$$
a + b \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + c \cdot \frac{\textrm{Количество букв}}{\textrm{Количество слов}}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_letters` | `int` | - | Количество букв в словах |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `-17.5` | Коэффициент a, свободный член |
| `b` | `float` | `0.56` | Коэффициент b, при средней длине предложения |
| `c` | `float` | `2.45` | Коэффициент c, при средней длине слова |

Коэффициенты по умолчанию - общей формулы, коэффициенты ступеней обучения - в `ruts.constants.SIS_GRADE_STAGES`, их берет метод [`sis_grade_by_stage`](#sis_grade_by_stage):

| Ступень | a | b | c |
| :------ | :- | :- | :- |
| 2-4 классы | `-2.59` | `0.17` | `0.61` |
| 5-7 классы | `-5.29` | `0.20` | `1.34` |
| 8-11 классы | `-3.26` | `0.21` | `1.35` |

</div>

<div class="metric-card" markdown>

### Формула Соловьёва, Иванова, Солнышкиной с частотностью { #calc_sis_grade_freq }

`sis_grade_by_freq(mean_ipm, *, stage=None)` · [Соловьёв, Иванов, Солнышкина, 2023](http://ftp.pdmi.ras.ru/pub/publicat/znsl/v529/p140.pdf)
{ .metric-meta }

``` {.python .signature}
calc_sis_grade_freq(n_letters, n_words, n_sents, mean_ipm, *, a=-14.46, b=0.58, c=2.15, d=-0.0026)
```

Вариант общей формулы с четвертым признаком FREQ2 - средней частотностью слов текста по словарю Ляшевской и Шарова (таблица 7 статьи): чем чаще слова, тем ниже класс. Значениям FREQ2 статьи (200-1000) соответствует частотность знаменательных слов (`LexicalStats.mean_ipm_content`). На наборе [`TextsByGrade`](../datasets/textsbygrade.md) формула с частотностью коррелирует с классом не лучше формулы без нее (ρ Спирмена 0.76 против 0.78).

$$
a + b \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + c \cdot \frac{\textrm{Количество букв}}{\textrm{Количество слов}} + d \cdot \textrm{FREQ2}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_letters` | `int` | - | Количество букв в словах |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `mean_ipm` | `float` | - | Средняя частотность знаменательных слов (ipm) |
| `a` | `float` | `-14.46` | Коэффициент a, свободный член |
| `b` | `float` | `0.58` | Коэффициент b, при средней длине предложения |
| `c` | `float` | `2.15` | Коэффициент c, при средней длине слова |
| `d` | `float` | `-0.0026` | Коэффициент d, при средней частотности |

Коэффициенты по умолчанию - общей формулы, коэффициенты ступеней - в `ruts.constants.SIS_GRADE_FREQ_STAGES`, их берет параметр `stage` метода [`sis_grade_by_freq`](#sis_grade_by_freq):

| Ступень | a | b | c | d |
| :------ | :- | :- | :- | :- |
| 2-4 классы | `-1.21` | `0.2` | `0.56` | `-0.0025` |
| 5-7 классы | `-5.18` | `0.17` | `1.35` | `-0.00043` |
| 8-11 классы | `1.3` | `0.23` | `0.88` | `-0.0035` |

=== "Код"

    ``` python
    from ruts import LexicalStats, ReadabilityStats
    from ruts.datasets import FreqDict

    FreqDict().download()
    text = "Кот сидел на окне и смотрел на птиц. Птицы улетели, и кот уснул."
    rs = ReadabilityStats(text)
    rs.sis_grade, rs.sis_grade_by_stage("2-4")
    rs.sis_grade_by_freq(LexicalStats(text).mean_ipm_content)
    ```

=== "Результат"

    ```
    (-4.625384615384615, 0.8142307692307695)
    -3.106298290598293
    ```

</div>

<div class="metric-card" markdown>

### Формула Мацковского { #matskovsky_index }

`matskovsky_index` · Мацковский, 1976
{ .metric-meta }

``` {.python .signature}
calc_matskovsky_index(n_complex, n_words, n_sents, *, a=0.62, b=0.123, c=0.051)
```

Первая формула удобочитаемости для русского языка - по средней длине предложения и проценту сложных слов; `ReadabilityStats` передает в функцию количество слов от 4 слогов.

$$
a \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + b \cdot \frac{100 \cdot \textrm{Количество сложных слов}}{\textrm{Количество слов}} + c
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_complex` | `int` | - | Количество сложных слов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `0.62` | Коэффициент a, при средней длине предложения |
| `b` | `float` | `0.123` | Коэффициент b, при доле сложных слов |
| `c` | `float` | `0.051` | Коэффициент c, свободный член |

</div>

<div class="metric-card" markdown>

### Формула Тулдавы { #tuldava }

`tuldava` · Тулдава, 1975
{ .metric-meta }

``` {.python .signature}
calc_tuldava(n_syllables, n_words, n_sents)
```

Формула трудности текста Тулдавы («Об измерении трудности текстов», Ученые записки Тартуского университета, вып. 345, 1975, с. 102-120) в изложении [Иванова, Солнышкиной и Соловьёва (2018)](https://dialogue-conf.org/media/4302/ivanovvv.pdf): среднее число слогов в слове, умноженное на десятичный логарифм средней длины предложения в словах; подбираемых коэффициентов нет. Шкалы у формулы нет: в сводный класс она не входит, а `describe` возвращает `None`.

$$
\frac{\textrm{Количество слогов}}{\textrm{Количество слов}} \cdot \lg \frac{\textrm{Количество слов}}{\textrm{Количество предложений}}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_syllables` | `int` | - | Количество слогов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |

=== "Код"

    ``` python
    from ruts import ReadabilityStats
    from ruts.readability_stats import calc_tuldava

    calc_tuldava(n_syllables=200, n_words=100, n_sents=10)
    rs = ReadabilityStats("Кот сидел на окне и смотрел на птиц. Птицы улетели, и кот уснул.")
    rs.tuldava, rs.describe("tuldava")
    ```

=== "Результат"

    ```
    2.0
    (1.3131677299615359, None)
    ```

</div>

<div class="metric-card" markdown>

### Индекс Дейла-Чейла { #dale_chall_index }

`dale_chall_index` · [Dale and Chall, 1948](https://en.wikipedia.org/wiki/Dale–Chall_readability_formula)
{ .metric-meta }

``` {.python .signature}
calc_dale_chall_index(n_complex, n_words, n_sents, *, a=0.552, b=0.273)
```

Число лет обучения, необходимых для понимания текста, по проценту сложных слов и средней длине предложения. Это адаптация проекта [Plain Russian Language](https://github.com/infoculture/plainrussian): доля незнакомых слов по списку из 3000 знакомых заменена долей слов от пяти слогов, и `ReadabilityStats` передает в функцию их количество (`ruts.constants.SMOG_COMPLEX_SYL_FACTOR`). Исходные коэффициенты формулы - `0.1579` и `0.0496`.

$$
a \cdot \frac{100 \cdot \textrm{Количество сложных слов}}{\textrm{Количество слов}} + b \cdot \frac{\textrm{Количество слов}}{\textrm{Количество предложений}}
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_complex` | `int` | - | Количество сложных слов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `0.552` | Коэффициент a, при доле сложных слов |
| `b` | `float` | `0.273` | Коэффициент b, при средней длине предложения |

</div>

<div class="metric-card" markdown>

### Индекс Ганнинга { #gunning_fog_index }

`gunning_fog_index` · Gunning, 1952
{ .metric-meta }

``` {.python .signature}
calc_gunning_fog_index(n_complex, n_words, n_sents, *, a=0.4, messages=None)
```

<!-- core: stats/readability_stats.md:calc_gunning_fog_index af8a243 -->
Число лет обучения, необходимых для чтения текста, по средней длине предложения и проценту сложных слов, в исходной формуле - слов от трех слогов.

$$
a \cdot \left(\frac{\textrm{Количество слов}}{\textrm{Количество предложений}} + \frac{100 \cdot \textrm{Количество сложных слов}}{\textrm{Количество слов}}\right)
$$

В адаптации проекта [Plain Russian Language](https://github.com/infoculture/plainrussian) сложное слово - от пяти слогов: `ReadabilityStats` передает в функцию количество таких слов (`ruts.constants.SMOG_COMPLEX_SYL_FACTOR`).

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_complex` | `int` | - | Количество сложных слов |
| `n_words` | `int` | - | Количество слов |
| `n_sents` | `int` | - | Количество предложений |
| `a` | `float` | `0.4` | Коэффициент a |
| `messages` | `dict[str, str]` | `None` | Сообщения об ошибках по ключам вместо русских `CORE_MESSAGES` |

</div>

<div class="metric-card" markdown>

### Сводный класс { #consensus_grade }

`consensus_grade`
{ .metric-meta }

<!-- core: stats/readability_stats.md:ReadabilityStats-consensus c4a6ea5 -->
Атрибут `consensus_grade` - медиана значений формул класса (`grade_stats`), округленных арифметически, вместе с индексом удобочитаемости Флеша, переведенным в число лет обучения (`reading_ease_to_grade`) без округления. Библиотека выравнивает границы `reading_ease_grades` и каждой шкалы `preset_reading_ease_grades` по своей шкале индекса Флеша, чтобы сводный класс и `describe` читали значение одинаково.

Формулы класса в ruTS (`ruts.constants.READABILITY_GRADE_STATS`) - тест Флеша-Кинкайда, индексы Колман-Лиау, SMOG, ARI, Дейла-Чейла и Ганнинга и формула Соловьёва, Иванова, Солнышкиной.

<!-- core: stats/readability_stats.md:calc_consensus_grade c10005c -->
``` {.python .signature}
calc_consensus_grade(grades, *, flesch_reading_ease=None, to_grade=flesch_reading_ease_to_grade, messages=None)
```

Медиана значений формул класса, округленных арифметически, вместе с индексом Флеша, переведенным в число лет обучения функцией `to_grade` без округления, - поэтому полоса с классом 8.5 голосует за 8.5.

$$
\textrm{median}\left(\lfloor g_1 + 0.5 \rfloor, \ldots, \lfloor g_k + 0.5 \rfloor, \textrm{to\_grade}(\textrm{индекс Флеша})\right)
$$

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `grades` | `list[float]` | - | Значения формул класса |
| `flesch_reading_ease` | `float` | `None` | Значение индекса удобочитаемости Флеша |
| `to_grade` | `Callable` | `flesch_reading_ease_to_grade` | Перевод индекса Флеша в число лет обучения |
| `messages` | `dict[str, str]` | `None` | Сообщения об ошибках по ключам вместо русских `CORE_MESSAGES` |

Отсутствие значений, класс или индекс Флеша, которые не конечное число, дают `ParameterError`; классы, которые не список, и `to_grade`, который нельзя вызвать, - `SourceTypeError`.

``` {.python .signature}
flesch_reading_ease_to_grade(flesch_reading_ease, *, grades=((90, 5), (80, 6), (70, 7), (60, 8.5), (50, 10.5), (30, 14), (0, 17)), below=17)
```

<!-- core: stats/readability_stats.md:flesch_reading_ease_to_grade f9bc88b -->
Перевод индекса удобочитаемости Флеша в число лет обучения для сводного класса: класс первого диапазона, нижней границы которого достигает значение, или `below` ниже последней границы; значения больше 100 относятся к первому диапазону. Индекс Флеша или `below`, которые не конечное число, дают `ParameterError`, как и `grades`, которые пусты или не состоят из пар конечных чисел с границами по убыванию.

Полосы ruTS по умолчанию (`ruts.constants.READING_EASE_GRADES`, атрибут `reading_ease_grades`) повторяют шкалу прочтения индекса; 14 и 17 - 1-3-й и 4-6-й курс вуза по [таблице ступеней](#grade_to_age):

| Индекс Флеша | Класс |
| :----------- | :---- |
| `[90; ∞)` | 5 |
| `[80; 90)` | 6 |
| `[70; 80)` | 7 |
| `[60; 70)` | 8.5 |
| `[50; 60)` | 10.5 |
| `[30; 50)` | 14 |
| `(−∞; 30)` | 17 |

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `flesch_reading_ease` | `float` | - | Значение индекса удобочитаемости Флеша |
| `grades` | `list[tuple[float, float]]` | `READING_EASE_GRADES` | Нижние границы и их классы по убыванию границ |
| `below` | `float` | `17` | Класс ниже последней границы |

</div>

<div class="metric-card" markdown>

### Время чтения { #reading_time }

`reading_time` · `reading_time_by_speed(wpm)` · `reading_time_by_norm(norm)` · Кузнецов и Хромов, 1991
{ .metric-meta }

``` {.python .signature}
calc_reading_time(n_words, *, wpm=180, messages=CORE_MESSAGES)
```

<!-- core: stats/readability_stats.md:calc_reading_time a9233be -->
Время чтения текста в минутах: количество слов, деленное на скорость чтения.

$$
\frac{\textrm{Количество слов}}{\textrm{wpm}}
$$

Количество слов, которое не целое неотрицательное число, и скорость, которая не положительное число, дают `ParameterError`.

Скорость по умолчанию - верхняя граница нормы чтения про себя для взрослого. Нормы - в `ruts.constants.READING_SPEED_NORMS`, для начальной школы - нормы чтения вслух по ФГОС:

| Норма | Слов в минуту |
| :---- | :------------ |
| `adult_silent` | 120-180 |
| `grade_1` | 25-40 |
| `grade_2` | 60-80 |
| `grade_3` | 80-100 |
| `grade_4` | 90-110 |

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `n_words` | `int` | - | Количество слов |
| `wpm` | `float` | `180` | Скорость чтения, слов в минуту (`READING_SPEED_WPM`) |
| `messages` | `dict[str, str]` | `CORE_MESSAGES` | Сообщения об ошибках по ключам, ключевой аргумент |

</div>

<div class="metric-card" markdown>

### Legibilidad µ { #mu_index }

`mu_index` · Muñoz Baquedano and Muñoz Urra, 2006
{ .metric-meta }

Средняя длина слова в буквах, деленная на ее выборочную дисперсию и умноженная на 100; подбираемых коэффициентов нет. Слова без букв (числа) не учитываются; меньше чем с двумя словами или без вариативности индекс не определен (`nan`).

$$
100 \cdot \frac{\bar{x}}{s^2}, \quad s^2 = \frac{\sum (x_i - \bar{x})^2}{n - 1}
$$

где $x_i$ - количество букв слова, $n$ - количество слов.

Индекс получен на испанских текстах и в `get_stats` ruTS не входит, но доступен как свойство `mu_index`; его функция - [`calc_mu_index`](https://sergeyshk.github.io/anyTS/stats/readability_stats/#mu_index) ядра anyTS.

</div>

## Методы

<!-- core: stats/readability_stats.md:ReadabilityStats-describe_grade a9e32a9 -->
`describe_grade(stat)` возвращает ступень обучения и возраст читателя для сводного класса или формулы класса `stat`, по умолчанию `consensus_grade`; имя, которое не статистика класса, дает `UnknownStatError`, другая метрика - `ParameterError`.

Сводный класс ниже класса читателя у художественных текстов старших классов и выше - у учебных: см. [нормы ступеней](#level_norms).

<!-- core: stats/readability_stats.md:ReadabilityStats-describe_level 58204fe -->
`describe_level(stat)` возвращает полосу шкалы интерпретации (`level_scale`) метрики `stat`, по умолчанию `flesch_reading_ease`; имя, которое не статистика класса, дает `UnknownStatError`, метрика без шкалы полос и неопределенное значение (nan) - `ParameterError`.

<!-- core: stats/readability_stats.md:ReadabilityStats-describe 3fed408 -->
`describe(stat)` возвращает прочтение любой метрики по ее шкале: для сводного класса и формулы класса - ступень обучения и возраст читателя (`describe_grade`), для метрики со шкалой полос (`level_scale`) - ее полосу, для другой метрики из `grade_scales` - ступень и возраст по числу лет обучения, которое дает ее шкала, и `None` для метрики без шкалы или с неопределенным значением (nan). Имя, которого нет ни в `stats_desc`, ни среди открытых свойств класса, дает `UnknownStatError`.

<!-- core: stats/readability_stats.md:ReadabilityStats-reading_time_by_speed 02714c8 -->
`reading_time_by_speed(wpm)` возвращает время чтения текста в минутах при скорости `wpm`, слов в минуту; скорость, которая не положительное число, дает `ParameterError`.

<!-- core: stats/readability_stats.md:ReadabilityStats-reading_time_by_norm 8a24e05 -->
`reading_time_by_norm(norm)` возвращает время чтения текста в минутах при скоростях нормы `norm` из `reading_speed_norms` в их порядке; неизвестная норма дает `ParameterError`.

В ruTS метод возвращает время чтения при верхней и нижней границе нормы из `ruts.constants.READING_SPEED_NORMS`.

`sis_grade_by_stage(stage)` возвращает значение [формулы Соловьёва, Иванова, Солнышкиной](#sis_grade) с коэффициентами ступени обучения `stage`: `2-4`, `5-7` или `8-11`; неизвестная ступень дает `ParameterError`.
{ #sis_grade_by_stage }

`sis_grade_by_freq(mean_ipm, *, stage=None)` возвращает значение [формулы с частотностью](#calc_sis_grade_freq) при средней частотности знаменательных слов `mean_ipm` - атрибуте [`mean_ipm_content`](lexical_stats.md#frequency) класса `LexicalStats` - с коэффициентами ступени `stage` или, без нее, общей формулы. Отрицательная, бесконечная или нечисловая частотность и неизвестная ступень дают `ParameterError`, а `nan` дает `nan`.
{ #sis_grade_by_freq }

<!-- core: stats/readability_stats.md:ReadabilityStats-get_stats 0cb58e2 -->
`get_stats()` возвращает справочник метрик удобочитаемости из `stats_desc`.

<!-- core: stats/readability_stats.md:ReadabilityStats-print_stats ac340b3 -->
`print_stats()` выводит таблицу метрик удобочитаемости с их описаниями из `stats_desc` под заголовками из `stats_headers`.

=== "Код"

    ``` python
    from ruts import ReadabilityStats

    text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
    rs = ReadabilityStats(text)
    rs.describe_grade(), rs.describe_grade("gunning_fog_index")
    rs.describe("flesch_reading_ease"), rs.describe_level("lix")
    rs.describe("rix"), rs.describe("matskovsky_index")
    rs.reading_time_by_speed(120), rs.reading_time_by_norm("grade_1")
    rs.get_stats()
    ```

=== "Результат"

    ```
    ('1-3-й класс (6-8 лет)', '4-6-й класс (9-11 лет)')
    ('6-й класс', 'очень простые тексты, детские книги')
    ('6-й класс', None)
    (0.125, (0.375, 0.6))
    {'flesch_kincaid_grade': -2.0633333333333326,
     'flesch_reading_ease': 87.16833333333334,
     'coleman_liau_index': 1.1700000000000053,
     'smog_index': 0.05,
     'automated_readability_index': 0.2941666666666656,
     'lix': 28.333333333333336,
     'rix': 2.0,
     'sis_grade': 1.5166666666666675,
     'matskovsky_index': 9.351,
     'tuldava': 1.9601520984261356,
     'dale_chall_index': 4.095000000000001,
     'gunning_fog_index': 6.0,
     'consensus_grade': 1.5,
     'reading_time': 0.08333333333333333}
    ```

Методы `to_dataframe` и [`by_parts`](basic_stats.md#by_parts) - из [интерфейса статистик](https://sergeyshk.github.io/anyTS/stats/stats/) ядра anyTS.

## Шкалы { #scales }

Шкалы полос индекса Флеша, LIX и RIX приведены в их карточках (`ruts.constants.READABILITY_LEVEL_SCALES`), а формулы класса и сводный класс `describe` читает по ступеням обучения [`grade_to_age`](#grade_to_age).

### Класс и возраст читателя { #grade_to_age }

``` {.python .signature}
grade_to_age(grade, *, levels=((1, 3, '1-3-й класс', '6-8 лет'), (4, 6, '4-6-й класс', '9-11 лет'), (7, 9, '7-9-й класс', '12-14 лет'), (10, 11, '10-11-й класс', '15-16 лет'), (12, 14, '1-3-й курс вуза', '17-19 лет'), (15, 17, '4-6-й курс вуза', '20-22 года')), above=('аспирантура', 'старше 22 лет'))
```

<!-- core: stats/readability_stats.md:grade_to_age 751554e -->
Ступень обучения и возраст читателя по значению формулы класса: значение округляется арифметически и попадает в первую ступень, последний год которой оно не превышает, значения меньше 1 - в первую ступень; после последней ступени лежит `above`. Класс, который не конечное число, ступени, которые не четверки из двух целых лет и двух строк по возрастанию лет, и `above`, который не пара строк, дают `ParameterError`.

Ступени ruTS по умолчанию взяты из таблицы `GRADE_TEXT` проекта [Plain Russian Language](https://github.com/infoculture/plainrussian) (`ruts.constants.GRADE_AGE_LEVELS` и `POSTGRADUATE_LEVEL`):

| Класс | Ступень | Возраст |
| :---- | :------ | :------ |
| 1-3 | 1-3-й класс | 6-8 лет |
| 4-6 | 4-6-й класс | 9-11 лет |
| 7-9 | 7-9-й класс | 12-14 лет |
| 10-11 | 10-11-й класс | 15-16 лет |
| 12-14 | 1-3-й курс вуза | 17-19 лет |
| 15-17 | 4-6-й курс вуза | 20-22 года |
| больше 17 | аспирантура | старше 22 лет |

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `grade` | `float` | - | Значение формулы класса |
| `levels` | `list[tuple[int, int, str, str]]` | `GRADE_AGE_LEVELS` | Ступени - первый и последний год, ступень и возраст - по возрастанию |
| `above` | `tuple[str, str]` | `POSTGRADUATE_LEVEL` | Ступень и возраст после последней ступени |

### Полоса шкалы { #scale_level }

<!-- core: stats/readability_stats.md:scale_level 17d8100 -->
``` {.python .signature}
scale_level(value, scale, *, messages=None)
```

Полоса шкалы для значения: шкала задается нижними границами полос по убыванию, значение попадает в первую полосу, границы которой достигает, а нижняя полоса открыта вниз.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `value` | `float` | - | Значение метрики |
| `scale` | `list[tuple[float, Any]]` | - | Нижние границы и их полосы по убыванию |
| `messages` | `dict[str, str]` | `None` | Сообщения об ошибках по ключам вместо русских `CORE_MESSAGES` |

Значение, которое не конечное число, и шкала, которая пуста, не является списком пар из конечной нижней границы и полосы или с границами не по убыванию, дают `ParameterError`.

=== "Код"

    ``` python
    from ruts.constants import READING_EASE_LEVELS
    from ruts.readability_stats import calc_flesch_reading_ease, scale_level

    flesch = calc_flesch_reading_ease(n_syllables=60, n_words=30, n_sents=2)
    flesch, scale_level(flesch, READING_EASE_LEVELS)
    ```

=== "Результат"

    ```
    (67.135, '8-й и 9-й класс')
    ```

## Нормы ступеней { #level_norms }

Справочник `ruts.constants.LEVEL_NORMS` хранит нормы признаков ступеней обучения - обычные диапазоны (квартили: половина обычных текстов ступени лежит вне полосы) длины предложения в словах, длины слова в буквах, доли слов от пяти слогов, лексического разнообразия MTLD и сводного класса у художественных (`fiction`) и учебных (`textbook`) текстов. Художественные нормы сняты с текстов от 100 слов с меткой ступени из наборов [`SovChLit`](../datasets/sovchlit.md) (кроме статей, научно-популярных очерков и воспоминаний) и [`TextsByGrade`](../datasets/textsbygrade.md); они есть у школьных ступеней, где таких текстов не меньше 10:

| Ступень | Текстов | Слов в предложении | Букв в слове | Доля слов от пяти слогов | MTLD | Сводный класс |
| :------ | :------ | :----------------- | :----------- | :----------------------- | :--- | :------------ |
| 1-3-й класс | 64 | 7.4-10.3 | 4.55-4.96 | 0.0-0.019 | 103-169 | 0.9-3.1 |
| 4-6-й класс | 12 | 10.1-14.6 | 5.15-5.33 | 0.039-0.052 | 219-369 | 4.8-6.4 |
| 10-11-й класс | 18 | 15.0-18.4 | 5.11-5.57 | 0.035-0.065 | 276-513 | 5.6-9.0 |

Учебные нормы (`genre="textbook"`) сняты с окон по 500 слов, до 30 окон с учебника, у 38 учебников окружающего мира, экологии, информатики и технологии начальной школы, обществознания 5-11-го класса и истории 10-11-го класса ([Иванов, 2022](https://doi.org/10.3389/frai.2022.1008411)):

| Ступень | Учебников | Слов в предложении | Букв в слове | Доля слов от пяти слогов | MTLD | Сводный класс |
| :------ | :-------- | :----------------- | :----------- | :----------------------- | :--- | :------------ |
| 1-3-й класс | 13 | 7.4-9.6 | 5.35-5.77 | 0.046-0.078 | 170-288 | 5.0-7.0 |
| 4-6-й класс | 7 | 8.5-11.3 | 5.52-6.08 | 0.064-0.108 | 195-342 | 6.5-9.0 |
| 7-9-й класс | 6 | 11.1-14.4 | 6.09-6.77 | 0.116-0.179 | 253-492 | 10.0-14.0 |
| 10-11-й класс | 12 | 13.5-16.0 | 6.44-6.92 | 0.144-0.193 | 294-538 | 12.5-15.5 |

Нормы 1-3-го класса художественных текстов сняты почти целиком с текстов 1-го класса (61 из 64), так что текст для 2-3-го класса может выйти выше нормы, особенно по длине предложения. Класс норм - класс читателя, а уровень текста для его ступени читают по признаку `consensus_grade` норм жанра. Художественные нормы 4-6 и 10-11-го класса сняты с отрывков прозы XX века, и классика школьной программы («Муму», «Ионыч», «Отцы и дети») по ним чаще выходит ниже нормы. Признаки текста короче 100 слов, особенно MTLD, с нормами сравнивать не стоит.

### Признаки текста { #level_features }

``` {.python .signature}
level_features(source)
```

Признаки текста, для которых есть нормы ступеней, - слов в предложении, букв в слове, доля слов от пяти слогов, MTLD и сводный класс - без чисел, как у формул удобочитаемости и норм. Признаки `Document` считаются по его тексту, а не по его предложениям. Источник, который не строка и не `Document`, дает `SourceTypeError`, источник без слов или предложений - `SourceError`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `source` | `str` / `Document` | - | Источник данных (строка или объект Document) |

### Нормы и прочтение признака { #describe_level_norm }

``` {.python .signature}
level_norms(grade, *, genre='fiction')
```

Нормы (квартили) признаков `level_features` жанра и ступени обучения, к которой относится класс (как в [`grade_to_age`](#grade_to_age)), или `None` для ступени без норм. Класс, который не конечное число, и неизвестный жанр дают `ParameterError`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `grade` | `float` | - | Класс читателя |
| `genre` | `str` | `'fiction'` | Жанр норм: `fiction` - художественные тексты, `textbook` - учебные |

``` {.python .signature}
describe_level_norm(stat, value, grade, *, genre='fiction')
```

Прочтение признака текста по нормам жанра и ступени, к которой относится класс: «ниже нормы ступени», «в норме ступени» (между квартилями, включая их) или «выше нормы ступени» (`ruts.constants.LEVEL_NORM_BANDS`). Ступень без норм и неопределенное значение (nan) дают `None`, неизвестный признак - `UnknownStatError`, значение, которое не число, класс, который не конечное число, и неизвестный жанр - `ParameterError`.

| Параметр | Тип | По умолчанию | Описание |
| :------- | :-- | :----------- | :------- |
| `stat` | `str` | - | Название признака из `ruts.constants.LEVEL_NORMS_DESC` |
| `value` | `float` | - | Значение признака |
| `grade` | `float` | - | Класс читателя |
| `genre` | `str` | `'fiction'` | Жанр норм: `fiction` - художественные тексты, `textbook` - учебные |

=== "Код"

    ``` python
    from ruts.datasets import SovChLit
    from ruts.readability_stats import describe_level_norm, level_features, level_norms

    level_norms(2)["words_per_sent"], level_norms(8)
    level_norms(8, genre="textbook")["words_per_sent"]
    sc = SovChLit()
    sc.download()
    text = next(sc.get_texts(author="В. Одоевский"))
    features = level_features(text)
    {stat: describe_level_norm(stat, value, 1) for stat, value in features.items()}
    ```

=== "Результат"

    ```
    ((7.4, 10.3), None)
    (11.1, 14.4)
    {'words_per_sent': 'выше нормы ступени',
     'letters_per_word': 'в норме ступени',
     'p_smog_complex_words': 'в норме ступени',
     'mtld': 'выше нормы ступени',
     'consensus_grade': 'выше нормы ступени'}
    ```
