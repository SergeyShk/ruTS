# Syntactic statistics

``` {.python .signature}
SyntaxStats(source)
```

--8<-- "stats/syntax_stats.md:SyntaxStats"

The class extends the `SyntaxStats` of the [anyTS](https://sergeyshk.github.io/anyTS/stats/syntax_stats/) core with the Russian layer. A string and a `Document` without a dependency parse are parsed by [`parse_document`](#parse_document): the parts of speech, features and lemmas come from the [ruMorph](https://github.com/SergeyShk/ruMorph) morphological analyzer in the context of the sentence, the [Universal Dependencies](https://universaldependencies.org/u/dep/) relations from the [ruSyntax](https://github.com/SergeyShk/ruSyntax) syntactic parser. The quality of the statistics is bounded by the quality of the parse: on the gold trees of SynTagRus test (UD 2.19) with the gold tokens the statistics over the corpus are off by no more than ±5 %, except the passive (−14 %: ruMorph tags the reflexive passive of scientific and news texts as the middle voice), the share of objects before the verb (−11 %), the prepositional chains per sentence (+9 %), the longest prepositional chain and the length of a participial clause (+6 %). The clauses, participial clauses, negations and split predicates follow the rules of Russian given in the cards of the metrics. The syntactic markers of officialese are the passive, participial clauses, genitive chains, split predicates and the ratio of nouns to verbs. The `print_stats` table and the error messages are in Russian (`SYNTAX_STATS_DESC` and `CORE_MESSAGES` of `ruts.constants`).

The cards of the metrics name the original features of the paper of Ivanov, Solnyshkina and Solovyev and their correlation with the grade of a school textbook. The functions of the tree and of the Russian constructions take the words of the tree of a document (`TreeWord`), such as `get_tree(parse_document(text)).words`, with `get_tree` and `parse_document` of `ruts.utils`. A value that is no `TreeWord` raises `SourceTypeError`.

=== "Code"

    ``` python
    from ruts import SyntaxStats

    text = "Дом, построенный рабочими в прошлом году, был продан. Хлопнув дверью, он ушел и сказал, что не придет."
    ss = SyntaxStats(text)
    ss.print_stats()
    ```

=== "Result"

    ```
                           Статистика                        | Значение
    --------------------------------------------------------------------
    Средняя длина зависимости                                |   2.07
    Стандартное отклонение длины зависимости                 |   1.61
    Средний максимум длины зависимости в предложении         |   5.00
    Доля смежных связей                                      |   0.53
    Средняя глубина дерева зависимостей предложения          |   3.50
    Листьев на предложение                                   |   4.50
    Поддеревьев на предложение                               |   4.00
    Среднее число узлов на лист в предложении                |   1.90
    Среднее число слов до вершины предложения                |   5.00
    Валентность финитных глаголов                            |   1.67
    Сочинительных цепочек на предложение                     |   0.50
    Средняя длина сочинительной цепочки                      |   2.00
    Клауз на предложение                                     |   2.00
    Средняя длина клаузы (слов)                              |   4.25
    Придаточных клауз на предложение                         |   0.50
    Доля предложений с придаточными                          |   0.50
    Инфинитивных клауз на предложение                        |   0.00
    T-единиц на предложение                                  |   1.00
    Средняя длина T-единицы (слов)                           |   8.50
    Клауз на T-единицу                                       |   1.50
    Доля T-единиц с придаточными                             |   0.50
    Глагольных групп на T-единицу                            |   2.50
    Сочинённых групп на клаузу                               |   0.33
    Сложных именных групп на клаузу                          |   1.00
    Модификаторов на именную группу                          |   0.50
    Предложных цепочек на предложение                        |   0.00
    Максимальная длина предложной цепочки                    |    0
    Цепочек родительных падежей на предложение               |   0.00
    Максимальная длина цепочки родительных падежей           |    0
    Именных цепочек на предложение                           |   0.00
    Максимальная длина именной цепочки                       |    0
    Причастных оборотов на предложение                       |   0.50
    Средняя длина причастного оборота (слов)                 |   5.00
    Деепричастных оборотов на предложение                    |   0.50
    Средняя длина деепричастного оборота (слов)              |   2.00
    Доля пассивных форм среди глаголов                       |   0.33
    Доля безагентного пассива                                |   0.50
    Инфинитивов на предложение                               |   0.00
    Отрицаний на предложение                                 |   0.50
    Расщеплённых сказуемых на предложение                    |   0.00
    Доля именных подлежащих перед вершиной                   |   1.00
    Доля именных дополнений перед вершиной                   |   nan
    Редакционное расстояние частей речи соседних предложений |   0.78
    Синтаксическая схожесть соседних предложений             |   0.06
    Отношение существительных к глаголам                     |   0.67
    ```

## Parameters

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `source` | `str` / `Document` | - | Data source: a text or a `Document` |

## Attributes

--8<-- "stats/syntax_stats.md:SyntaxStats-attributes"

The attributes of the constructions of ruTS are `n_genitive_chains`, `n_nominal_chains` and `n_converb_clauses` (`int`): the numbers of genitive chains, of nominal chains and of adverbial participle clauses.

=== "Code"

    ``` python
    ss.n_clauses, ss.n_nouns, ss.n_verbs
    ss.c_children
    ss.c_deps
    [word.form for word in ss.sents[0]]
    ```

=== "Result"

    ```
    (4, 4, 6)
    {0: 9, 1: 2, 2: 5, 3: 1}
    {'acl': 1,
     'advcl': 1,
     'advmod': 1,
     'amod': 1,
     'aux:pass': 1,
     'case': 1,
     'cc': 1,
     'ccomp': 1,
     'conj': 1,
     'iobj': 1,
     'mark': 1,
     'nsubj': 1,
     'nsubj:pass': 1,
     'obl:agent': 1,
     'obl:tmod': 1,
     'root': 2}
    ['Дом', 'построенный', 'рабочими', 'в', 'прошлом', 'году', 'был', 'продан']
    ```

## Metrics

--8<-- "stats/syntax_stats.md:SyntaxStats-metrics"

The metrics of the constructions of ruTS:

| Metric | Measures | Range | Higher means |
| :----- | :------- | :---- | :----------- |
| [`genitive_chains_per_sent`](#genitive_chains) | Genitive chains per sentence | 0 and above | More chains |
| [`max_genitive_chain_len`](#genitive_chains) | Longest genitive chain of the text | 0 without chains, otherwise 2 and above | A longer chain |
| [`nominal_chains_per_sent`](#nominal_chains) | Nominal chains (genitive and prepositional links) per sentence | 0 and above | More chains |
| [`max_nominal_chain_len`](#nominal_chains) | Longest nominal chain of the text | 0 without chains, otherwise 2 and above | A longer chain |
| [`converb_clauses_per_sent`](#converb_clauses) | Adverbial participle clauses per sentence | 0 and above | More adverbial participle clauses |
| [`mean_converb_clause_len`](#converb_clauses) | Mean length of an adverbial participle clause in words | 2 and above, `nan` without adverbial participle clauses | Longer adverbial participle clauses |

<div class="metric-card" markdown>

### Dependency distance { #dependency_distances }

`mean_dependency_distance` · `std_dependency_distance` · `max_dependency_distance` · `p_adjacent_dependencies`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:calc_dependency_distances"

The mean dependency distance grows with sentence length, and the longest one is the best of the tree features at the level of a single sentence.

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.syntax_stats import calc_dependency_distances
    from ruts.utils import get_tree

    document = parse_document(
        "Повышение эффективности использования ресурсов предприятия обсуждалось на совещании."
    )
    calc_dependency_distances(get_tree(document).words)
    ```

=== "Result"

    ```
    [5, 1, 1, 1, 1, 1, 2]
    ```

</div>

<div class="metric-card" markdown>

### Tree depth { #tree_depth }

`tree_depth`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:calc_tree_depth"

The depth is `LONGEST_PATH` of the paper of Ivanov et al. (r = 0.84).

</div>

<div class="metric-card" markdown>

### Leaves and subtrees { #leaves }

`leaves_per_sent` · `subtrees_per_sent` · `nodes_per_leaf`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-leaves"

The features of the paper: `LEAVES_NUMBER` (r = 0.84), `PATH_NUMBER` (r = 0.87) and `AVERAGE_PATH` (r = 0.84).

</div>

<div class="metric-card" markdown>

### Words before the root { #words_before_root }

`words_before_root` · [Coh-Metrix](https://doi.org/10.1017/CBO9780511894664)
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-words_before_root"

</div>

<div class="metric-card" markdown>

### Valency of the finite verbs { #valency }

`verb_valency`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:calc_valency"

A finite verb is one of [`is_finite_verb`](#is_finite_verb); the valency is `VERBS_DEP` of the paper (r = 0.43).

</div>

<div class="metric-card" markdown>

### Coordination chains { #coordination_chains }

`coordination_chains_per_sent` · `mean_coordination_chain_len`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:calc_coordination_chains"

The features of the paper: `SOCHIN_NUMBER` (r = 0.93), the number of chains per sentence, and `AVERAGE_SOCHIN_LENGTH` (r = 0.87), their mean length.

</div>

<div class="metric-card" markdown>

### Clauses { #clauses }

`clauses_per_sent` · `mean_clause_len`
{ .metric-meta }

``` {.python .signature}
is_clause_head(word)
```

Checks whether a word heads a clause: the head of the sentence or a word with `ccomp`, `advcl`, `acl`, `csubj`, `parataxis` and their subtypes (`anyts.constants.CLAUSE_DEPS`), except full participles and adverbial participles, whose clauses are counted apart, infinitives under a noun without a relative word («желание уйти»), a detached attribute and a comparison without a subject or a copula of their own («событий, достойных революции», «рассыпались, как горох»). Under `xcomp` a finite form heads a clause, a periphrasis aside (`is_infinitive_periphrasis`: «давай пойдём», «пойду посмотрю»), and so does an infinitive of `is_infinitive_clause`. An infinitive subject (`csubj`) of a modal word («нужно уйти») heads no clause of its own. A parenthetical construction (`parataxis`) and a coordinated predicate (a `conj` relation from the clause head) form their own clause only if they can be a predicate ([`is_predicate`](#is_predicate)): «Он сказал: „Уходи“» is a clause, while parenthetical words («например», «кажется»; [`is_parenthetical_parataxis`](#is_parenthetical_parataxis)), which the parser also attaches as `parataxis`, are not.

``` {.python .signature}
is_infinitive_clause(word)
```

Checks whether an infinitive under `xcomp` heads a clause of its own («хочет уйти»): it does not when it makes one predicate with its head (`is_infinitive_periphrasis`) or stands in a participial or adverbial participle clause («решивший уйти», «желая уйти»).

``` {.python .signature}
is_infinitive_periphrasis(word)
```

Checks whether an infinitive or a finite form under `xcomp` makes one predicate with its head. A finite form without a subject of its own always does («пойду посмотрю», «сидит завтракает»), the others with a modal or phasal verb or a modal word of `INFINITIVE_PERIPHRASES` («может уйти», «начал читать», «нужно уйти»), the short form of a modal adjective of `MODAL_SHORT_ADJECTIVES` («готов уйти») or the hortative «давай», «давайте» of `HORTATIVE_WORDS` without a negation («давайте играть», «давай пойдём», but not «не давайте детям играть»).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

</div>

<div class="metric-card" markdown>

### Subordinate clauses { #subordinate_clauses }

`subordinate_clauses_per_sent` · `p_complex_sents`
{ .metric-meta }

``` {.python .signature}
is_subordinate_clause_head(word)
```

Checks whether a word heads a subordinate clause: a clause head (`is_clause_head`) whose predicate is no infinitive under `ccomp`, `advcl`, `acl`, `csubj` and their subtypes, a coordinated predicate of a subordinate clause, or a clause under `conj` or `parataxis` with a subordinating conjunction (`is_subordinating_mark`: «ушел, ибо устал») with its conjoined predicates that have a subject of their own, but not those sharing its subject.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

``` {.python .signature}
is_subordinating_mark(word)
```

Checks whether a conjunction (relation `mark`) of a conjunct or a parataxis is a subordinating one: a conjunction of `SUBORDINATING_MARKS` with the words of a compound conjunction («потому что») or «как» in «после того как», «с тех пор как». Not subordinating are a conjunction after «не то» and «всё равно» («не то что»), a conjunction of a predicate with a correlative «то» after it that is not of a nested «если..., то» («когда пришел, то...»), and «что», «чем» used as a pronoun or a particle: «что ж», «что за» and at the start of a replica that ends with a question or an exclamation («А что вы сделаете?»).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

The features of the paper: `PODCHIN_RATE` (r = 0.64), the subordinate clauses per sentence, and `PODCHIN_NUMBER` (r = 0.62), the share of the sentences with at least one subordinate clause.

</div>

<div class="metric-card" markdown>

### Infinitive clauses { #infinitive_clauses }

`infinitive_clauses_per_sent`
{ .metric-meta }

``` {.python .signature}
is_infinitive_clause_head(word)
```

Checks whether a word heads an infinitive clause: an infinitive under `xcomp` that heads a clause of its own (`is_infinitive_clause`: «хочет уйти»), an infinitive clause head under `ccomp`, `advcl`, `acl` or `csubj` («пришел, чтобы помочь»), or an infinitive coordinated with it.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.syntax_stats import is_clause_head, is_infinitive_clause_head, is_subordinate_clause_head
    from ruts.utils import get_tree

    words = get_tree(parse_document("Он хочет уйти, но может остаться, если его попросят.")).words
    [word.form for word in words if is_clause_head(word)]
    [word.form for word in words if is_subordinate_clause_head(word)]
    [word.form for word in words if is_infinitive_clause_head(word)]
    ```

=== "Result"

    ```
    ['хочет', 'уйти', 'может', 'попросят']
    ['попросят']
    ['уйти']
    ```

</div>

<div class="metric-card" markdown>

### Production units of L2SCA { #l2sca }

`t_units_per_sent` · `mean_t_unit_len` · `clauses_per_t_unit` · `p_complex_t_units` · `verb_phrases_per_t_unit` · `coordinate_phrases_per_clause` · `complex_nominals_per_clause` · [Lu 2010](https://doi.org/10.1075/ijcl.15.4.02lu)
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-l2sca"

</div>

<div class="metric-card" markdown>

### Modifiers of a noun { #noun_modifiers }

`modifiers_per_noun`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:count_noun_modifiers"

The number of modifiers is `NOUNS_DEP` of the paper (r = 0.88).

</div>

<div class="metric-card" markdown>

### Prepositional chains { #prep_chains }

`prep_chains_per_sent` · `max_prep_chain_len` · [Profiling-UD](https://aclanthology.org/2020.lrec-1.883/)
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-prep_chains"

ruTS counts the prepositionless genitive chains apart ([`genitive_chains_per_sent`](#genitive_chains)).

</div>

<div class="metric-card" markdown>

### Genitive chains { #genitive_chains }

`genitive_chains_per_sent` · `max_genitive_chain_len`
{ .metric-meta }

``` {.python .signature}
calc_genitive_chains(words)
```

The lengths of the genitive chains in the order of the words: the chains of [`calc_modifier_chains`](#calc_modifier_chains) whose modifiers are prepositionless genitive modifiers; «повышение эффективности использования ресурсов» is a chain of length 3.

``` {.python .signature}
is_genitive_modifier(word)
```

Checks whether a word is a prepositionless genitive modifier: a word with the `nmod` relation in the genitive case without a dependent preposition (`case`), «дом отца», but not «дом у дороги».

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `words` | `list[TreeWord]` | - | Words of the tree (`calc_genitive_chains`) |
| `word` | `TreeWord` | - | Word of the tree (`is_genitive_modifier`) |

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.syntax_stats import calc_genitive_chains
    from ruts.utils import get_tree

    document = parse_document(
        "Повышение эффективности использования ресурсов предприятия обсуждалось на совещании."
    )
    calc_genitive_chains(get_tree(document).words)
    ```

=== "Result"

    ```
    [4]
    ```

</div>

<div class="metric-card" markdown>

### Nominal chains { #nominal_chains }

`nominal_chains_per_sent` · `max_nominal_chain_len`
{ .metric-meta }

``` {.python .signature}
calc_nominal_chains(words)
```

The lengths of the nominal chains in the order of the words: the chains of [`calc_modifier_chains`](#calc_modifier_chains) whose links are genitive modifiers and complements with a preposition in any order; «запрет на ввоз товаров» is a chain of length 2. A prepositional phrase is a link itself, so with a verb the same phrase gives a longer chain than as a subject: «сидел во втором ряду кресел» has length 2, «второй ряд кресел пустовал» no chain. Genitive chains and prepositional chains are special cases of a nominal one; on TextsByGrade the nominal chains go with the grade of a text more closely (ρ = 0.74 against 0.65 and 0.62).

``` {.python .signature}
is_nominal_chain_link(word)
```

Checks whether a word is a link of a nominal chain: a prepositionless genitive modifier ([`is_genitive_modifier`](#genitive_chains)) or a complement with a preposition (`is_prep_complement`).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `words` | `list[TreeWord]` | - | Words of the tree (`calc_nominal_chains`) |
| `word` | `TreeWord` | - | Word of the tree (`is_nominal_chain_link`) |

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.syntax_stats import calc_nominal_chains
    from ruts.utils import get_tree

    document = parse_document(
        "Запрет на ввоз товаров отменили, и о повышении эффективности работы отдела больше не говорили."
    )
    calc_nominal_chains(get_tree(document).words)
    ```

=== "Result"

    ```
    [2, 4]
    ```

</div>

<div class="metric-card" markdown>

### Participial clauses { #participle_clauses }

`participle_clauses_per_sent` · `mean_participle_clause_len`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-participle_clauses"

``` {.python .signature}
is_participle_clause(word)
```

Checks whether a word heads a participial clause: a full participle ([`is_participle`](#is_finite_verb)) that is not the head of the sentence and has no copula, with at least one dependent word, the coordination and parenthetical relations left out, as are the preposition and the determiner of a participle used as a noun («между отмирающим»). The features of the paper are `PRICH_RATE` (r = 0.91) and `PRICH_V`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

</div>

<div class="metric-card" markdown>

### Adverbial participle clauses { #converb_clauses }

`converb_clauses_per_sent` · `mean_converb_clause_len`
{ .metric-meta }

``` {.python .signature}
is_converb_clause(word)
```

Checks whether a word heads an adverbial participle clause: an adverbial participle ([`is_converb`](#is_finite_verb)) with at least one dependent word, the coordination and parenthetical relations left out. The length of a clause is the number of the words of the phrase of the adverbial participle (`phrase_len`). The features of the paper are `DEEPRICH_RATE` (r = 0.44) and `DEEPRICH_V`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

</div>

<div class="metric-card" markdown>

### Passive { #passive }

`p_passive` · `p_agentless_passive`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:is_passive"

--8<-- "stats/syntax_stats.md:has_agent"

--8<-- "stats/syntax_stats.md:is_agentless"

In Russian the passive is a passive participle or the reflexive passive («проводится»), and an agentless form is «дом построен», but not «дом построен рабочими».

</div>

<div class="metric-card" markdown>

### Infinitives, negations and split predicates { #constructions }

`infinitives_per_sent` · `negations_per_sent` · `split_predicates_per_sent`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-constructions"

``` {.python .signature}
is_negation(word)
```

Checks whether a word is a negative particle: a particle (`PART`) with the feature `Polarity=Neg` or the particle «не», «ни» (`NEGATION_PARTICLES`); the conjunction «ни» of «ни… ни» is no negation. The negations are `NEG` of the paper (r = 0.70).

``` {.python .signature}
find_split_predicates(words)
```

``` {.python .signature}
is_light_verb(word)
```

``` {.python .signature}
is_reflexive(word)
```

``` {.python .signature}
is_split_predicate_noun(word, *, verb=None)
```

The split predicates are pairs of a verb and a noun in the order of the words: a light verb (`is_light_verb`) with a lemma of `LIGHT_VERBS` (осуществлять, проводить, оказывать and reflexive passives such as проводиться) with a nominal part (`is_split_predicate_noun`), a noun with a verbal lemma (`ruts.utils.is_verbal_noun`) or a lemma of `SPLIT_PREDICATE_NOUNS` (роль, работа, помощь) with a verb `verb` of its own phrase (оказать помощь, but not получить работу). At most one nominal part is taken per verb in the order of preference `obj`, `nsubj:pass`, `nsubj` (only for a reflexive or passive verb, `is_reflexive`), `iobj`, `nmod`, `obl`; prepositional adjuncts and the passive agent (`obl:agent`, instrumental `obl`) are not counted.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |
| `words` | `list[TreeWord]` | - | Words of the tree (`find_split_predicates`) |
| `verb` | `TreeWord` | `None` | Light verb (`is_split_predicate_noun`); without it the phrase is not checked |

=== "Code"

    ``` python
    from ruts import parse_document
    from ruts.syntax_stats import find_split_predicates, is_negation
    from ruts.utils import get_tree

    words = get_tree(parse_document("Проверка проводится ежегодно, но решение не было принято.")).words
    [(verb.form, noun.form) for verb, noun in find_split_predicates(words)]
    [word.form for word in words if is_negation(word)]
    ```

=== "Result"

    ```
    [('проводится', 'Проверка'), ('принято', 'решение')]
    ['не']
    ```

</div>

<div class="metric-card" markdown>

### Order of the subjects and the objects { #word_order }

`p_preverbal_subjects` · `p_preverbal_objects` · [Profiling-UD](https://aclanthology.org/2020.lrec-1.883/)
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-word_order"

</div>

<div class="metric-card" markdown>

### Similarity of adjacent sentences { #similarity }

`pos_edit_distance` · `syntax_similarity` · [Coh-Metrix](https://doi.org/10.1017/CBO9780511894664)
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-similarity"

</div>

<div class="metric-card" markdown>

### Ratio of the nouns to the verbs { #noun_verb_ratio }

`noun_verb_ratio`
{ .metric-meta }

--8<-- "stats/syntax_stats.md:SyntaxStats-noun_verb_ratio"

</div>

## Methods

The methods `get_stats`, `to_dataframe`, [`by_parts`](basic_stats.md#by_parts), `print_stats` and `describe` are those of the [statistics interface](https://sergeyshk.github.io/anyTS/stats/stats/) of the anyTS core; `describe` gives `None` for the statistics of `get_stats`: the syntactic statistics have no scales.

=== "Code"

    ``` python
    ss.get_stats()
    ```

=== "Result"

    ```
    {'mean_dependency_distance': 2.066666666666667,
     'std_dependency_distance': 1.6110727964792764,
     'max_dependency_distance': 5.0,
     'p_adjacent_dependencies': 0.5333333333333333,
     'tree_depth': 3.5,
     'leaves_per_sent': 4.5,
     'subtrees_per_sent': 4.0,
     'nodes_per_leaf': 1.9,
     'words_before_root': 5.0,
     'verb_valency': 1.6666666666666667,
     'coordination_chains_per_sent': 0.5,
     'mean_coordination_chain_len': 2.0,
     'clauses_per_sent': 2.0,
     'mean_clause_len': 4.25,
     'subordinate_clauses_per_sent': 0.5,
     'p_complex_sents': 0.5,
     'infinitive_clauses_per_sent': 0.0,
     't_units_per_sent': 1.0,
     'mean_t_unit_len': 8.5,
     'clauses_per_t_unit': 1.5,
     'p_complex_t_units': 0.5,
     'verb_phrases_per_t_unit': 2.5,
     'coordinate_phrases_per_clause': 0.3333333333333333,
     'complex_nominals_per_clause': 1.0,
     'modifiers_per_noun': 0.5,
     'prep_chains_per_sent': 0.0,
     'max_prep_chain_len': 0,
     'genitive_chains_per_sent': 0.0,
     'max_genitive_chain_len': 0,
     'nominal_chains_per_sent': 0.0,
     'max_nominal_chain_len': 0,
     'participle_clauses_per_sent': 0.5,
     'mean_participle_clause_len': 5.0,
     'converb_clauses_per_sent': 0.5,
     'mean_converb_clause_len': 2.0,
     'p_passive': 0.3333333333333333,
     'p_agentless_passive': 0.5,
     'infinitives_per_sent': 0.0,
     'negations_per_sent': 0.5,
     'split_predicates_per_sent': 0.0,
     'p_preverbal_subjects': 1.0,
     'p_preverbal_objects': nan,
     'pos_edit_distance': 0.7777777777777778,
     'syntax_similarity': 0.0625,
     'noun_verb_ratio': 0.6666666666666666}
    ```

## Parsing a document { #parse_document }

``` {.python .signature}
parse_document(source)
```

The parse that `SyntaxStats` and the syntactic layers of the [highlighting](../visualizers/highlight.md) count: the anySeg document with the parts of speech, features, lemmas and dependency tree. A `Document` with a dependency parse is returned as it is, a `Document` without one is parsed as a copy with the same tokens and sentences; a parse of one's own is an anySeg document from CoNLL-U (`anyseg.read_conllu`) annotated by Universal Dependencies. A source that is neither a string nor a `Document` raises `SourceTypeError`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `source` | `str`, `Document` | - | Data source |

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

## Words of a sequence { #get_words }

--8<-- "stats/syntax_stats.md:get_words"

## Head of a sentence { #is_root }

--8<-- "stats/syntax_stats.md:is_root"

## Base relation { #base_dep }

--8<-- "stats/syntax_stats.md:base_dep"

## Dependent words { #get_children }

--8<-- "stats/syntax_stats.md:get_children"

--8<-- "stats/syntax_stats.md:count_children"

--8<-- "stats/syntax_stats.md:subtree_len"

--8<-- "stats/syntax_stats.md:phrase_len"

--8<-- "stats/syntax_stats.md:get_phrase"

## Verb forms { #is_finite_verb }

--8<-- "utils/tree.md:is_finite_verb"

--8<-- "utils/tree.md:is_infinitive"

``` {.python .signature}
is_participle(word)
```

``` {.python .signature}
is_converb(word)
```

`is_participle` checks whether a word of the tree is a full participle (`VerbForm=Part` without `Variant=Short`), `is_converb` whether it is an adverbial participle (`VerbForm=Conv`); the argument is the same word of the tree.

## Predicate of a clause { #is_predicate }

``` {.python .signature}
is_predicate(word)
```

Checks whether a word can be the predicate of its clause: a verb (`VERB`, an `AUX` with a verb form, so the particle «бы» is no predicate), a short form («организован», «упитаны»; [`verb_form`](#verb_form)), a word with a subject of its own (`nsubj`, `csubj` and their subtypes) or with a copula (`cop`), so a nominal predicate («он высок») passes and a parenthetical adverb («конечно») does not.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

## Verb form { #verb_form }

``` {.python .signature}
verb_form(word)
```

The verb form of a word by which the anyTS core judges predicates, clauses and participial clauses: the feature `VerbForm`, and `Fin` for a short form of a participle or an adjective (`Variant=Short`), since a short form is the predicate of its clause; under `xcomp` it is a part of the predicate of its head («оказался прав») and has no verb form. An empty string means the word has no verb form. It is the hook `verb_form` of the class `SyntaxStats`.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |

## Parenthetical parataxis { #is_parenthetical_parataxis }

--8<-- "stats/syntax_stats.md:is_parenthetical_parataxis"

## Chains of modifiers { #calc_modifier_chains }

--8<-- "stats/syntax_stats.md:calc_modifier_chains"

## Complements with a preposition { #is_prep_complement }

--8<-- "stats/syntax_stats.md:is_prep_complement"

## Dependency triples { #dependency_triples }

--8<-- "stats/syntax_stats.md:dependency_triples"

## Edit distance and multiset similarity { #calc_edit_distance }

--8<-- "stats/syntax_stats.md:calc_edit_distance"

--8<-- "stats/syntax_stats.md:calc_multiset_similarity"

## Helper functions { #helpers }

--8<-- "utils/tree.md:has_feature"

``` {.python .signature}
get_lemma(word)
```

The lemma of a word of the tree in lower case by the ruMorph analysis with the part of speech of the word, not the lemma of the annotation (`lemma`).

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `word` | `TreeWord` | - | Word of the tree |
