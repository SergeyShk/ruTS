import os
from collections.abc import Mapping
from math import inf, nextafter
from pathlib import Path
from types import MappingProxyType
from typing import TypedDict

from anyts.constants import (
    CLI_TEXTS as CORE_CLI_TEXTS,
    MESSAGES,
    REPORT_TEXTS as CORE_REPORT_TEXTS,
)


class MorphologyStatDesc(TypedDict):
    name: str
    values: dict[str, str]


DEFAULT_DATA_DIR = (
    Path(os.environ["RUTS_DATA_DIR"]).expanduser().resolve()
    if os.environ.get("RUTS_DATA_DIR")
    else Path(__file__).parent.parent.resolve() / "ruts_data"
)
# Заголовок User-Agent загрузок наборов данных
USER_AGENT = "ruTS"
RESOURCES_DIR = Path(__file__).parent.resolve() / "resources"
RU_VOWELS = ["а", "е", "и", "у", "о", "я", "ё", "э", "ю", "ы"]
RU_VOWELS += list(map(str.upper, RU_VOWELS))
RU_CONSONANTS_LOW = ["к", "п", "с", "т", "ф", "х", "ц", "ч", "ш", "щ"]
RU_CONSONANTS_LOW += list(map(str.upper, RU_CONSONANTS_LOW))
RU_CONSONANTS_HIGH = ["б", "в", "г", "д", "ж", "з"]
RU_CONSONANTS_HIGH += list(map(str.upper, RU_CONSONANTS_HIGH))
RU_CONSONANTS_SONOR = ["л", "м", "н", "р"]
RU_CONSONANTS_SONOR += list(map(str.upper, RU_CONSONANTS_SONOR))
RU_CONSONANTS_YET = ["й", "Й"]
RU_CONSONANTS = RU_CONSONANTS_HIGH + RU_CONSONANTS_LOW + RU_CONSONANTS_SONOR + RU_CONSONANTS_YET
RU_MARKS = ["ь", "ъ", "Ь", "Ъ"]
RU_LETTERS = RU_CONSONANTS + RU_MARKS + RU_VOWELS
COMPLEX_SYL_FACTOR = 4
LONG_WORD_LETTER_FACTOR = 6
SMOG_COMPLEX_SYL_FACTOR = 5
BASIC_STATS_DESC = {
    "n_sents": "Предложения",
    "n_words": "Слова",
    "n_unique_words": "Уникальные слова",
    "n_long_words": "Длинные слова",
    "n_complex_words": "Сложные слова",
    "n_simple_words": "Простые слова",
    "n_monosyllable_words": "Односложные слова",
    "n_polysyllable_words": "Многосложные слова",
    "n_chars": "Символы",
    "n_letters": "Буквы",
    "n_spaces": "Пробелы",
    "n_syllables": "Слоги",
    "n_punctuations": "Знаки препинания",
    "letters_entropy": "Энтропия длин слов в буквах (бит)",
    "syllables_entropy": "Энтропия длин слов в слогах (бит)",
}
READABILITY_STATS_DESC = {
    "flesch_kincaid_grade": "Тест Флеша-Кинкайда",
    "flesch_reading_ease": "Индекс удобочитаемости Флеша",
    "coleman_liau_index": "Индекс Колман-Лиау",
    "smog_index": "Индекс SMOG",
    "automated_readability_index": "Автоматический индекс удобочитаемости",
    "lix": "Индекс удобочитаемости LIX",
    "rix": "Индекс удобочитаемости RIX",
    "sis_grade": "Формула Соловьёва, Иванова, Солнышкиной",
    "matskovsky_index": "Формула Мацковского",
    "tuldava": "Формула Тулдавы",
    "dale_chall_index": "Индекс Дейла-Чейла",
    "gunning_fog_index": "Индекс Ганнинга",
    "consensus_grade": "Сводный класс",
    "reading_time": "Время чтения (мин.)",
}
# Формулы других языков с исходными коэффициентами, без калибровки под русский
UNADAPTED_READABILITY_STATS_DESC = {
    "forcast": "Класс FORCAST",
    "linsear_write": "Класс Linsear Write",
    "powers_sumner_kearl": "Класс Пауэрса-Самнера-Керла",
    "eflaw": "Индекс EFLAW Макалпайна",
    "wiener_sachtextformel_1": "Венская формула 1 (Wiener Sachtextformel)",
    "wiener_sachtextformel_2": "Венская формула 2 (Wiener Sachtextformel)",
    "wiener_sachtextformel_3": "Венская формула 3 (Wiener Sachtextformel)",
    "wiener_sachtextformel_4": "Венская формула 4 (Wiener Sachtextformel)",
    "dickes_steiwer": "Индекс Дикеса-Штайвера",
    "gulpease": "Индекс Gulpease",
    "fucks": "Индекс Фукса",
    "strain_index": "Индекс Strain",
    "elf": "Формула легкости на слух (ELF)",
    "wheeler_smith": "Индекс Уилера-Смита",
}
READABILITY_GRADE_STATS = (
    "flesch_kincaid_grade",
    "coleman_liau_index",
    "smog_index",
    "automated_readability_index",
    "sis_grade",
    "dale_chall_index",
    "gunning_fog_index",
)
GRADE_AGE_LEVELS: tuple[tuple[int, int, str, str], ...] = (
    (1, 3, "1-3-й класс", "6-8 лет"),
    (4, 6, "4-6-й класс", "9-11 лет"),
    (7, 9, "7-9-й класс", "12-14 лет"),
    (10, 11, "10-11-й класс", "15-16 лет"),
    (12, 14, "1-3-й курс вуза", "17-19 лет"),
    (15, 17, "4-6-й курс вуза", "20-22 года"),
)
POSTGRADUATE_LEVEL = ("аспирантура", "старше 22 лет")
# Шкалы describe_level: нижние границы по убыванию, последняя полоса открыта вниз.
# Индекс Флеша - по таблице документации ruTS: полосы Флеша с классами российской школы
READING_EASE_LEVELS: tuple[tuple[float, str], ...] = (
    (90, "5-й класс"),
    (80, "6-й класс"),
    (70, "7-й класс"),
    (60, "8-й и 9-й класс"),
    (50, "10-й и 11-й класс"),
    (30, "университет"),
    (0, "выпускник университета"),
)
# LIX - по типам текстов Бьёрнссона (1968)
LIX_LEVELS: tuple[tuple[float, str], ...] = (
    (60, "очень сложные тексты, законы и канцелярский язык"),
    (50, "сложные тексты, научно-популярная литература, официальные тексты"),
    (40, "тексты средней сложности, журнальные статьи"),
    (30, "простые тексты, художественная литература, газетные статьи"),
    (0, "очень простые тексты, детские книги"),
)
# RIX - по классам Андерсона (1983); 12-го класса в российской школе нет, он входит в 11-й
RIX_LEVELS: tuple[tuple[float, str], ...] = (
    (7.2, "университет и выше"),
    (5.3, "11-й класс"),
    (4.5, "10-й класс"),
    (3.7, "9-й класс"),
    (3.0, "8-й класс"),
    (2.4, "7-й класс"),
    (1.8, "6-й класс"),
    (1.3, "5-й класс"),
    (0.8, "4-й класс"),
    (0.5, "3-й класс"),
    (0.2, "2-й класс"),
    (0, "1-й класс"),
)
READABILITY_LEVEL_SCALES: dict[str, tuple[tuple[float, str], ...]] = {
    "flesch_reading_ease": READING_EASE_LEVELS,
    "lix": LIX_LEVELS,
    "rix": RIX_LEVELS,
}
# Индекс Флеша в сводном классе - по полосам READING_EASE_LEVELS, чтобы прочтение совпадало с describe
READING_EASE_GRADES: tuple[tuple[float, float], ...] = (
    (90, 5),
    (80, 6),
    (70, 7),
    (60, 8.5),
    (50, 10.5),
    (30, 14),
    (0, 17),
)
# Нормы признаков (level_norms): жанр -> первый класс ступени GRADE_AGE_LEVELS -> признак -> квартили
# (q1, q3); fiction - художественные тексты от 100 слов с меткой ступени из SovChLit и TextsByGrade,
# textbook - окна по 500 слов, до 30 окон с учебника, 38 учебников корпуса Иванова (2022)
LEVEL_NORMS: dict[str, dict[int, dict[str, tuple[float, float]]]] = {
    "fiction": {
        1: {
            "words_per_sent": (7.4, 10.3),
            "letters_per_word": (4.55, 4.96),
            "p_smog_complex_words": (0.0, 0.019),
            "mtld": (103, 169),
            "consensus_grade": (0.9, 3.1),
        },
        4: {
            "words_per_sent": (10.1, 14.6),
            "letters_per_word": (5.15, 5.33),
            "p_smog_complex_words": (0.039, 0.052),
            "mtld": (219, 369),
            "consensus_grade": (4.8, 6.4),
        },
        10: {
            "words_per_sent": (15.0, 18.4),
            "letters_per_word": (5.11, 5.57),
            "p_smog_complex_words": (0.035, 0.065),
            "mtld": (276, 513),
            "consensus_grade": (5.6, 9.0),
        },
    },
    "textbook": {
        1: {
            "words_per_sent": (7.4, 9.6),
            "letters_per_word": (5.35, 5.77),
            "p_smog_complex_words": (0.046, 0.078),
            "mtld": (170, 288),
            "consensus_grade": (5.0, 7.0),
        },
        4: {
            "words_per_sent": (8.5, 11.3),
            "letters_per_word": (5.52, 6.08),
            "p_smog_complex_words": (0.064, 0.108),
            "mtld": (195, 342),
            "consensus_grade": (6.5, 9.0),
        },
        7: {
            "words_per_sent": (11.1, 14.4),
            "letters_per_word": (6.09, 6.77),
            "p_smog_complex_words": (0.116, 0.179),
            "mtld": (253, 492),
            "consensus_grade": (10.0, 14.0),
        },
        10: {
            "words_per_sent": (13.5, 16.0),
            "letters_per_word": (6.44, 6.92),
            "p_smog_complex_words": (0.144, 0.193),
            "mtld": (294, 538),
            "consensus_grade": (12.5, 15.5),
        },
    },
}
LEVEL_NORMS_DESC = {
    "words_per_sent": "Слов в предложении",
    "letters_per_word": "Букв в слове",
    "p_smog_complex_words": "Доля слов от пяти слогов",
    "mtld": "Лексическое разнообразие MTLD",
    "consensus_grade": "Сводный класс",
}
LEVEL_NORM_BANDS = ("ниже нормы ступени", "в норме ступени", "выше нормы ступени")
READING_SPEED_WPM = 180
READING_SPEED_NORMS: dict[str, tuple[int, int]] = {
    "adult_silent": (120, 180),
    "grade_1": (25, 40),
    "grade_2": (60, 80),
    "grade_3": (80, 100),
    "grade_4": (90, 110),
}
_PLAINRUSSIAN_ADAPTED_COEFFICIENTS = {
    "coleman_liau_index": (0.055, 0.35, 20.33),
    "smog_index": (1.1, 64.6, 0.05),
    "automated_readability_index": (6.26, 0.2805, 31.04),
}
READABILITY_PRESETS: dict[str, dict[str, tuple[float, float, float]]] = {
    "plainrussian": {
        "flesch_kincaid_grade": (0.318, 14.2, 30.5),
        "flesch_reading_ease": (1.3, 60.1, 206.835),
        **_PLAINRUSSIAN_ADAPTED_COEFFICIENTS,
    },
    "fiction": {
        "flesch_kincaid_grade": (0.5, 8.4, 15.59),
        "flesch_reading_ease": (1.3, 60.1, 206.835),
        **_PLAINRUSSIAN_ADAPTED_COEFFICIENTS,
    },
    "academic": {
        "flesch_kincaid_grade": (0.36, 5.76, 11.97),
        "flesch_reading_ease": (1.52, 65.14, 206.836),
        **_PLAINRUSSIAN_ADAPTED_COEFFICIENTS,
    },
}
SIS_GRADE_STAGES: dict[str, tuple[float, float, float]] = {
    "2-4": (-2.59, 0.17, 0.61),
    "5-7": (-5.29, 0.20, 1.34),
    "8-11": (-3.26, 0.21, 1.35),
}
SIS_GRADE_FREQ_STAGES: dict[str, tuple[float, float, float, float]] = {
    "2-4": (-1.21, 0.2, 0.56, -0.0025),
    "5-7": (-5.18, 0.17, 1.35, -0.00043),
    "8-11": (1.3, 0.23, 0.88, -0.0035),
}
MORPHOLOGY_STATS_DESC: dict[str, MorphologyStatDesc] = {
    "pos": {
        "name": "Часть речи",
        "values": {
            "NOUN": "Имя существительное",
            "PROPN": "Имя собственное",
            "ADJ": "Имя прилагательное",
            "ADV": "Наречие",
            "VERB": "Глагол",
            "AUX": "Вспомогательный глагол",
            "PRON": "Местоимение-существительное",
            "DET": "Местоимение-прилагательное",
            "NUM": "Числительное",
            "ADP": "Предлог",
            "CCONJ": "Сочинительный союз",
            "SCONJ": "Подчинительный союз",
            "PART": "Частица",
            "INTJ": "Междометие",
            "PUNCT": "Знак препинания",
            "SYM": "Символ",
            "X": "Прочее",
        },
    },
    "animacy": {
        "name": "Одушевленность",
        "values": {"Anim": "Одушевлённое", "Inan": "Неодушевлённое"},
    },
    "aspect": {
        "name": "Вид",
        "values": {"Perf": "Совершенный", "Imp": "Несовершенный"},
    },
    "case": {
        "name": "Падеж",
        "values": {
            "Nom": "Именительный",
            "Gen": "Родительный",
            "Dat": "Дательный",
            "Acc": "Винительный",
            "Ins": "Творительный",
            "Loc": "Предложный",
            "Voc": "Звательный",
            "Par": "Партитив (второй родительный)",
        },
    },
    "degree": {
        "name": "Степень сравнения",
        "values": {"Pos": "Положительная", "Cmp": "Сравнительная", "Sup": "Превосходная"},
    },
    "gender": {
        "name": "Род",
        "values": {
            "Masc": "Мужской",
            "Fem": "Женский",
            "Neut": "Средний",
            "Com": "Общий",
        },
    },
    "involvement": {
        "name": "Совместность",
        "values": {
            "In": "Говорящий включён в действие",
            "Ex": "Говорящий не включён в действие",
        },
    },
    "mood": {
        "name": "Наклонение",
        "values": {"Ind": "Изъявительное", "Imp": "Повелительное", "Cnd": "Сослагательное"},
    },
    "number": {
        "name": "Число",
        "values": {"Sing": "Единственное", "Plur": "Множественное"},
    },
    "person": {"name": "Лицо", "values": {"1": "1", "2": "2", "3": "3"}},
    "polarity": {"name": "Полярность", "values": {"Neg": "Отрицание"}},
    "style_variant": {"name": "Вариант формы", "values": {"Short": "Краткая форма"}},
    "tense": {
        "name": "Время",
        "values": {"Pres": "Настоящее", "Past": "Прошедшее", "Fut": "Будущее"},
    },
    "transitivity": {
        "name": "Переходность",
        "values": {"Tran": "Переходный", "Intr": "Непереходный"},
    },
    "verb_form": {
        "name": "Форма глагола",
        "values": {
            "Fin": "Личная форма",
            "Inf": "Инфинитив",
            "Part": "Причастие",
            "Conv": "Деепричастие",
        },
    },
    "voice": {
        "name": "Залог",
        "values": {
            "Act": "Действительный",
            "Pass": "Страдательный",
            "Mid": "Средний (возвратный)",
        },
    },
}
MORPHOLOGY_MARKERS_DESC = {
    "p_indicative": "Изъявительное наклонение среди личных форм",
    "p_imperative": "Повелительное наклонение среди личных форм",
    "p_conditional": "Сослагательное наклонение среди личных форм",
    "p_infinitive": "Инфинитив среди форм глагола",
    "p_participle": "Причастие среди форм глагола",
    "p_converb": "Деепричастие среди форм глагола",
    "p_perfective": "Совершенный вид среди форм глагола с видом",
    "p_passive_participles": "Страдательные причастия среди форм глагола",
    "p_reflexive": "Возвратные формы (-ся, -сь) среди форм глагола",
}
# База доли каждого маркера: личные формы, все формы глагола, формы глагола с видом
MORPHOLOGY_MARKERS_BASE = {
    "p_indicative": "finite_forms",
    "p_imperative": "finite_forms",
    "p_conditional": "finite_forms",
    "p_infinitive": "verb_forms",
    "p_participle": "verb_forms",
    "p_converb": "verb_forms",
    "p_perfective": "aspect_forms",
    "p_passive_participles": "verb_forms",
    "p_reflexive": "verb_forms",
}
# Частицы сослагательного наклонения: глагол при них размечается как изъявительный
CONDITIONAL_PARTICLES = frozenset({"бы", "б"})
MORPHOLOGY_FEATURES = {
    "animacy": "Animacy",
    "aspect": "Aspect",
    "case": "Case",
    "degree": "Degree",
    "gender": "Gender",
    "involvement": "Clusivity",
    "mood": "Mood",
    "number": "Number",
    "person": "Person",
    "polarity": "Polarity",
    "style_variant": "Variant",
    "tense": "Tense",
    "transitivity": "Subcat",
    "verb_form": "VerbForm",
    "voice": "Voice",
}
# Русские сообщения классов статистик ядра anyTS по ключам MESSAGES
_RU_CORE_MESSAGES: dict[str, str] = {
    "source_type": "Источник данных не может быть типа {type}",
    "no_words": "В источнике данных отсутствуют слова",
    "annotations": "Аннотации должны быть списком столбцов документа, а не {columns}",
    "no_sentences": "В источнике данных отсутствуют предложения",
    "sents_extractor_type": "Экстрактор предложений должен быть SentsExtractor",
    "words_extractor_type": "Экстрактор слов должен быть WordsExtractor",
    "complex_syl_factor": "Наименьшее число слогов сложного слова должно быть больше 0",
    "long_word_letter_factor": "Наименьшее число букв длинного слова должно быть больше 0",
    "preset_type": "Пресет должен быть строкой, а не {type}",
    "unknown_preset": "Неизвестный пресет коэффициентов: {preset}. Доступные пресеты: {presets}",
    "basic_stats_type": "Базовые статистики должны быть объектом {expected} ruTS, а не {type}",
    "basic_filter_nums": (
        "filter_nums={filter_nums} не совпадает с переданными базовыми статистиками, "
        "посчитанными с filter_nums={basic}: посчитайте их с filter_nums={filter_nums} "
        "или не передавайте параметр"
    ),
    "no_basic_stats_class": (
        "У {cls} нет basic_stats_class, источником данных должен быть объект BasicStats"
    ),
    "not_grade_formula": "Метрика {stat} не формула класса. Формулы класса: {grade_stats}",
    "no_scale": "У метрики {stat} нет шкалы полос",
    "scale_type": "Параметр {param} должен быть списком пар из нижней границы и полосы",
    "empty_scale": "Параметр {param} пуст",
    "scale_order": "Нижние границы параметра {param} должны убывать, а не {bounds}",
    "levels_type": (
        "Параметр {param} должен быть списком из первого и последнего года, ступени и возраста"
    ),
    "levels_strings": "Ступень и возраст параметра {param} должны быть строками",
    "levels_order": "Годы параметра {param} должны возрастать",
    "above_level": "Ступень выше последней должна быть парой строк",
    "no_grades": "Список формул класса пуст",
    "monosyllable_words": "Односложных слов не может быть больше, чем слов",
    "wiener_variant": "Вариант Венской формулы должен быть от 1 до 4, а не {variant}",
    "unknown_stat": "Неизвестная статистика: {stat}. Доступные статистики: {stats}",
    "unknown_norm": "Неизвестная норма скорости чтения: {norm}. Доступные нормы: {norms}",
    "reading_speed": "Скорость чтения должна быть больше 0",
    "window_len": "Размер окна должен быть больше 0",
    "window_step": "Шаг окна должен быть больше 0",
    "window_metric": "Метрика должна быть функцией, а не {type}",
    "confidence": "Уровень доверия должен лежать в интервале (0, 1)",
    "mtld_threshold": "Порог TTR для MTLD должен лежать в интервале (0, 1)",
    "mtld_min_len": "Минимальная длина фактора MTLD не может быть отрицательной",
    "hdd_sample_size": "Размер выборки HD-D должен быть больше 0",
    "log_base": "Основание логарифма должно быть больше 1",
    "burstiness_min_freq": "Наименьшее число вхождений должно быть не меньше 2, а не {value}",
    "layers_type": "Слои должны быть списком имен или строкой",
    "unknown_layer": "Неизвестный слой подсветки: {layer}. Доступные слои: {available}",
    "layer_unavailable": "Слой {layer} недоступен",
    "layer_annotations": "Слою {layer} нужен документ с аннотациями: {annotations}",
    "layer_columns": "Слою {layer} класса {cls} нужны столбцы, которых нет в документе: {columns}",
    "fragment_layer": "Для слоя {layer} найден фрагмент слоя {found}",
    "fragment_outside": "Фрагмент слоя {layer} пуст или лежит вне текста: {start}-{end}",
    "long_sent_word_factor": "Количество слов в длинном предложении должно быть больше 0",
    "alliteration_threshold": "Порог аллитерации должен лежать в интервале (0, 1]",
    "sent_len_bounds": "Границы длины предложения не могут быть отрицательными",
    "sent_len_order": "Наименьшая длина предложения больше наибольшей",
    "word_len_bounds": "Границы длины слова не могут быть отрицательными",
    "word_len_order": "Наименьшая длина слова больше наибольшей",
    "ngram_range": "Диапазон N-грамм должен быть парой целых чисел",
    "ngram_lower": "Нижняя граница N-грамм должна быть больше 0",
    "ngram_order": "Нижняя граница N-грамм больше верхней",
    "ngram_len": "Длина N-граммы должна быть больше 0",
    "top_words": "Количество слов должно быть больше 0",
    "top_ngrams": "Количество N-грамм должно быть больше 0",
    "text_type": "Ожидается строка текста, а не {type}",
    "bool_param": "Параметр {param} должен быть логическим значением, а не {type}",
    "integer_param": "Параметр {param} должен быть целым числом, а не {type}",
    "number_param": "Параметр {param} должен быть конечным числом, а не {type}",
    "words_param": "Параметр {param} должен быть списком строк, а не {type}",
    "list_param": "Параметр {param} должен быть списком, а не {type}",
    "item_list": "Элемент параметра {param} должен быть списком, а не {type}",
    "item_words": "Элемент параметра {param} должен быть списком строк, а не {type}",
    "hashable_items": "Элементы предложения должны быть хешируемыми, а не {type}",
    "mark_length": "Знак параметра {param} должен быть одним символом, а не {mark}",
    "flags_size": "Флагов должно быть по одному на слово: {count} на {size} слов",
    "flags_type": "Флаги должны быть списком логических значений, а не {type}",
    "empty_conjunction": "Союз не может быть пустым",
    "marks_type": "Знаки должны быть словарем, а не {type}",
    "dash_pattern_type": "Тире должны быть скомпилированным регулярным выражением, а не {type}",
    "punctuation_mark": "Знак препинания должен быть одним символом, а не {mark}",
    "punctuation_type": "Неизвестный тип знака {mark}: {kind}. Доступные типы: {types}",
    "negative_words": "Число слов не может быть отрицательным",
    "min_words": "Наименьшее число слов в окне должно быть больше 0",
    "min_words_window": "Наименьшее число слов в окне не может быть больше окна",
    "no_window": ("В источнике данных нет окна из {min_words} и более слов: уменьшите {param}"),
    "sentence_lengths": "Длины предложений должны быть целыми числами",
    "negative_lengths": "Длины предложений не могут быть отрицательными",
    "top_n": "Количество самых частых слов должно быть больше 0",
    "freq_dict_type": "Частотный словарь должен быть {expected}",
    "no_freq_dict_class": "У {cls} нет своего частотного словаря: передайте freq_dict",
    "min_ipm": "Наименьшая частота словаря должна быть положительной, а не {value}",
    "bands_type": "Границы полос должны быть списком, а не {type}",
    "band_bound": "Граница полосы должна быть целым числом от 1 до {size}, а не {band}",
    "phon_window_len": "Размер окна должен быть не меньше 2",
    "phon_classes": "Звуки классов {first} и {second} у {cls} пересекаются: {sounds}",
    "no_parse": (
        "В источнике данных отсутствует разбор зависимостей: передайте документ со столбцами "
        "head и deprel"
    ),
    "no_lemmas": "В источнике данных отсутствуют леммы: передайте документ со столбцом lemma",
    "no_pos": "В источнике данных отсутствуют части речи: передайте документ со столбцом upos",
    "temporal_features": (
        "Временные признаки {cls} должны быть одним или несколькими разными признаками "
        "из {features}, а не {value}"
    ),
    "tokenizer": "Токенизатор задан некорректно",
    "tokenizer_iterable": "Токенизатор должен возвращать итерируемый объект",
    "tokenizer_strings": "Токенизатор должен возвращать строки, а не {type}",
    "hook_document": "Крючок {hook} класса {cls} должен возвращать Document, а не {type}",
    "hook_words": "Крючок {hook} класса {cls} должен возвращать последовательность строк, а не {type}",
    "hook_flags": (
        "Крючок {hook} класса {cls} должен возвращать WordFlags из {size} булевых значений "
        "в каждой проверке, а не {value}"
    ),
    "hook_flags_check": (
        "Крючок {hook} класса {cls} должен возвращать WordFlags из {size} булевых значений "
        "в каждой проверке, а не {value} в проверке {check}"
    ),
    "hook_word_pairs": "Крючок {hook} класса {cls} должен возвращать пары объектов TreeWord, а не {type}",
    "hook_string": "Крючок {hook} класса {cls} должен возвращать строку, а не {type}",
    "hook_lexical_words": (
        "Крючок {hook} класса {cls} должен возвращать объекты LexicalWord, а не {type}"
    ),
    "hook_cohesion_words": (
        "Крючок {hook} класса {cls} должен возвращать предложения из объектов CohesionWord, "
        "а не {type}"
    ),
    "hook_sounds": "Крючок {hook} класса {cls} должен возвращать строку или строки, а не {type}",
    "hook_highlights": (
        "Крючок {hook} класса {cls} должен возвращать объекты Highlight, а не {type}"
    ),
    "hook_morph_words": (
        "Крючок {hook} класса {cls} должен возвращать объекты MorphWord, а не {type}"
    ),
    "hook_bounds": (
        "Крючок {hook} должен давать тройки из целых границ внутри текста и строки, "
        "для tokenize - возрастающих, а не {span}"
    ),
    "hook_spans": (
        "Крючок {hook} должен давать возрастающие тройки из целых границ внутри текста "
        "и строки, а не {span}"
    ),
    "document_tokens": "Из токенов источника данных нельзя собрать документ: {error}",
    "document_type": "Ожидается документ anySeg, а не {type}: получите его функцией get_document",
    "tree_document_type": (
        "Ожидается документ anySeg, а не {type}: получите его функцией parse_document"
    ),
    "tree_word_type": "Ожидается слово дерева TreeWord, а не {type}",
    "part_no_sentences": "Часть от {start} до {end} не задевает ни одного предложения",
    "connector_dict": "Коннекторы должны быть словарем: словосочетание - класс и тип",
    "connector_entry": "Коннектор должен быть словосочетанием с парой класс и тип: {connector}",
    "connector_class": "Неизвестный класс или тип коннектора: {cls}, {kind}",
    "connectors_line": (
        "Строка {line} файла {path} должна состоять из коннектора, его класса и типа через табуляцию"
    ),
    "connector_pos_type": "Часть речи должна быть строкой или None, а не {type}",
    "connector_pos": "Частей речи должно быть столько же, сколько слов",
    "connector_breaks": (
        "Позиция знака должна быть от 1 до {last} - позиции слов после первого, а не {position}"
    ),
    "connector_breaks_short": "У предложения короче двух слов нет позиций знаков: {position}",
    "connector_blocked": (
        "Позиция слова, с которого не начинается коннектор, должна быть от 0 до {last}, "
        "а не {position}"
    ),
    "connector_blocked_empty": "У предложения без слов нет позиций слов: {position}",
    "connector_type": "Ожидается Connector, а не {type}",
    "connector_words": "Слова должны быть списком строк, а не {type}",
    "connector_sent_index": "Номер предложения должен быть целым числом, а не {type}",
    "connector_pos_list": "Части речи должны быть списком, а не {type}",
    "connector_breaks_type": "Позиции знаков должны быть набором целых чисел, а не {type}",
    "connector_blocked_type": (
        "Позиции слов, с которых не начинается коннектор, должны быть набором целых чисел, "
        "а не {type}"
    ),
    "matcher_class": (
        "connector_matcher_class класса {cls} должен быть подклассом ConnectorMatcher, "
        "а не {value}"
    ),
    "morph_features": (
        "feature_names класса {cls} должен сопоставлять именам новых статистик - "
        "идентификаторам, кроме pos, tags, words и имен класса, - имена их признаков, "
        "а не {value}"
    ),
    "feature_values": "Признаки должны быть словарем чисел по имени, а не {value}",
    "morph_markers": "get_markers класса {cls} не дает значений маркеров {markers}",
    "morph_stats_desc": (
        "stats_desc класса {cls} должен называть pos и статистики feature_names, а не {stats}"
    ),
    "morph_values_desc": (
        "values_desc класса {cls} должен сопоставлять статистикам описания их значений, "
        "все строками, а не {value}"
    ),
    "texts_type": "Ожидается список текстов, а не {type}",
    "text_words": "Один из текстов {param} должен быть списком строк, а не {type}",
    "corpus_text": (
        "Элемент параметра {param} должен быть текстом, а не {type}: передайте тексты строками, "
        "а не списки слов"
    ),
    "corpus_error": "Корпус {name}: {error}",
    "words_texts": "Большинство слов параметра {param} содержат пробел: разбейте его тексты на слова",
    "callable_param": "Параметр {param} должен быть вызываемым, а не {type}",
    "negative_param": "Параметр {param} не может быть отрицательным",
    "positive_param": "Параметр {param} должен быть больше 0",
    "counts_type": "Ожидается словарь частот, а не {type}",
    "counts_words": "Слова должны быть строками, а не {type}",
    "frequency_type": "Частоты должны быть числами, а не {type}",
    "frequency_value": "Частоты должны быть конечными и неотрицательными, а не {value}",
    "keyword_type": "Ключевое слово должно быть строкой, а не {type}",
    "no_keyword": "Ключевое слово не задано",
    "concordances_type": "Ожидается итерируемый набор строк конкорданса, а не {type}",
    "association_measure": "Неизвестная мера связи: {measure}. Доступные меры: {available}",
    "node_type": "Параметр node должен быть строкой, а не {type}",
    "collocation_side": "Параметр side должен быть left или right, а не {side}",
    "side_node": "Параметру side нужен node",
    "word_type": "Слово должно быть строкой, а не {type}",
    "parts_number": "Частей должно быть не меньше двух и не больше, чем слов",
    "parts_type": "Число частей должно быть целым числом, а размеры частей - списком целых чисел",
    "parts_sizes": "Размеры частей должны быть положительными и в сумме давать число слов",
    "parts_kind": "Части должны быть одним из видов {kinds}, а не {parts}",
    "part_bounds": (
        "Часть должна лежать внутри текста из {size} символов и начинаться раньше, чем "
        "кончается, а не {start} и {end}"
    ),
    "no_part_kinds": "{cls} считает текст целиком, а не по частям",
    "stats_objects": "Ожидается список объектов статистик, а не {type}",
    "keyness_measure": "Неизвестная мера ключевости: {measure}. Доступные меры: {available}",
    "reference_ngrams": "FrequencyReference хранит слова: N-граммам нужны списки слов, а частоты N-грамм - только при n=1",
    "ngram_frequencies": "N-граммам нужны слова корпусов: частоты N-грамм - только при n=1, а не n={n}",
    "no_kept_words": "В источнике данных нет слов, которые учитывает эталон",
    "short_texts": "В источнике данных нет N-грамм: его тексты короче {n} слов",
    "reference_counts": "Частоты эталона должны быть словарем, а не {type}",
    "reference_keys": (
        "Ключи эталона должны быть строкой для каждого из {size} слов текста, а не {value}"
    ),
    "target_counts": "Частоты целевого корпуса должны быть целыми числами",
    "corpus_type": "Параметр {param} должен быть словарем названий текстов и их единиц, а не {type}",
    "corpus_texts": "В {param} нет текстов",
    "corpus_empty_text": "Один из текстов {param} без единиц",
    "corpus_short_text": "Один из текстов {param} короче окна",
    "culling_share": "Доля текстов для отсева должна лежать между 0 и 1",
    "culled_units": "После отсева не осталось ни одной единицы",
    "delta_variant": "Неизвестный вариант дельты: {variant}. Доступные варианты: {available}",
    "delta_texts": "Расстояниям нужно не меньше трех текстов",
    "scaling_texts": "Статистикам шкалирования нужно не меньше трех текстов",
    "scaling_windows": "Статистикам шкалирования нужно не меньше трех окон",
    "step_window": "Шаг не может быть больше окна",
    "rolling_texts": "Скользящей дельте нужно не меньше двух эталонных текстов",
    "short_text": "Текст короче окна",
    "corpora_type": "Корпуса должны быть словарем их названий и слов, а не {type}",
    "no_corpora": "Корпусов нет",
    "param_words": "Нет слов {param}",
    "corpus_words": "В корпусе {name} нет слов",
    "features_type": "Признаки должны быть DataFrame, а не {type}",
    "frequency_table_type": "Таблица частот должна быть DataFrame, а не {type}",
    "feature_names": "Названия признаков должны быть разными",
    "feature_numeric": "Признак {name} должен быть числовым",
    "corpus_labels": "Названия корпусов должны быть двумя строками, которые дают разные столбцы",
    "values_type": "Параметр {param} должен быть плоским списком чисел",
    "texts_values": "Тексты должны соответствовать значениям один к одному: текстов {texts}, значений {values}",
    "texts_labels": "Тексты должны быть метками одного типа",
    "p_values": "p-значения должны лежать в [0, 1]",
    "archive_extension": "У имени архива {name} нет расширения",
    "checksum": "Файл {path} не прошел проверку контрольной суммы и удален, повторите загрузку",
    "replace_directory": "Не удалось заменить каталог {path}: {error}",
    "filter_value": "Поле {field} должно быть строкой, а не {type}",
    "text_len_order": "Наименьшая длина текста больше наибольшей",
    "year_order": "Наименьший год больше наибольшего",
    "unknown_pos": "Неизвестная часть речи: {pos}. Доступные части речи: {available}",
    "unknown_genre": "Неизвестный жанр: {genre}. Доступные жанры: {available}",
    "path_type": "Путь должен быть строкой или Path, а не {type}",
    "no_dataset": "Набор данных {name} не обнаружен или неполон в {path}",
    "dataset_versions": "В каталоге есть {found}, но эта версия библиотеки читает {expected}",
    "dataset_download": (
        "Загрузите его в Python:\n"
        ">>> from {module} import {cls}\n"
        ">>> {cls}({arguments}).download()"
    ),
    "dataset_command": (
        "Загрузите его командой {command} или в Python:\n"
        ">>> from {module} import {cls}\n"
        ">>> {cls}().download()"
    ),
    "create_directory": "Не удалось создать каталог {path}: {error}",
    "no_file_name": "В адресе {url} нет имени файла: укажите его",
    "file_name": "Имя файла {name} должно быть именем без каталогов",
    "download_file": "Не удалось загрузить файл {url}: {error}",
    "download_length": "Не удалось загрузить файл {url}: получено {received} из {length} байт",
    "no_archive": "Архив {path} не найден",
    "not_archive": "Файл {path} не архив ZIP или TAR",
    "extract_archive": "Не удалось извлечь архив {path}: {error}",
    "empty_archive": "В архиве {path} нет файлов",
    "archive_paths": "В архиве {path} есть пути вне каталога или ссылки",
    "archive_directory": "Архив {path} поместил бы каталог на место {destination}",
    "archive_file": "Архив {path} поместил бы файл на место {destination}",
    "archive_itself": (
        "Файлы архива {path} заменили бы его самого: дайте архиву расширение "
        "или извлеките его в другой каталог"
    ),
    "report_stats_classes": (
        "Классы статистик должны быть словарем классов статистик по именам, а не {type}"
    ),
    "axes_type": "Оси должны быть объектом Axes matplotlib, а не {type}",
    "viz_package": "Для графиков нужен {package}: установите extra viz",
    "labels_type": "Подписи должны быть словарем, а не {type}",
    "unknown_labels": "Неизвестные подписи: {labels}. Доступные подписи: {available}",
    "labels_strings": "Подписи должны быть строками",
    "label_format": "Подпись {key} не строка формата: {error}",
    "label_fields": "У подписи {key} неизвестные поля {fields}; доступные поля: {available}",
    "label_values": "Подпись {key} не форматирует свои поля: {error}",
    "keywords_type": "Ожидается список ключевых слов, а не {type}",
    "legend_labels": "Подписи легенды должны быть парой строк",
    "keyword_field": "Неизвестное поле ключевого слова: {field}. Доступные поля: {available}",
    "undefined_measure": "Мера не определена",
    "collocations_type": "Ожидается список коллокаций, а не {type}",
    "no_collocations": "В источнике данных отсутствуют коллокации",
    "drawing_area": (
        "Половина ширины области визуализации должна быть больше {margin}, а половина "
        "высоты - больше 0"
    ),
    "unknown_cmap": "Неизвестная цветовая карта: {cmap}",
    "no_lines": "Ритму нужна хотя бы одна строка",
    "stressed_syllable": "Знак ударного слога должен быть одним символом, а не {stressed}",
    "context_size": "Размер контекста должен быть не меньше 2",
    "keyword_context": "Ключевое слово не найдено или рядом с ним нет слов",
    "heaps_words": "Росту словаря нужно не меньше двух слов",
    "linkage_method": (
        "Неизвестный метод объединения кластеров: {method}. Доступные методы: {available}"
    ),
    "distances_type": "Расстояния должны быть DataFrame, а не {type}",
    "distances_square": "Расстояниям нужна квадратная матрица хотя бы из двух текстов",
    "distances_names": "Расстояниям нужны одни и те же тексты в строках и столбцах",
    "distances_numbers": "Расстояния должны быть числами",
    "distances_finite": "Расстояния должны быть конечными",
    "distances_symmetric": "Расстояниям нужна симметричная матрица",
    "distances_diagonal": "Расстояниям нужны нули на диагонали",
    "pca_texts": "Главным компонентам нужно не меньше трех текстов",
    "max_bins": "Число интервалов должно быть не больше {limit}, а не {bins}",
    "authors_type": "Авторы должны быть словарем имен текстов и их авторов, а не {type}",
    "no_authors": "У текстов нет авторов: {texts}",
    "same_author": "Гистограмме расстояний нужны два текста одного автора",
    "different_authors": "Гистограмме расстояний нужны тексты разных авторов",
    "rolling_empty": "Скользящей дельте нужны окно и эталонный текст",
    "rolling_numbers": "Позиции окон и расстояния должны быть числами",
    "window_positions": "Позиции окон должны быть конечными",
    "segments_type": "Сегменты должны быть DataFrame zeta_segments, а не {type}",
    "segments_columns": "У сегментов нет столбцов {columns}",
    "segments_repeated": "У сегментов повторяются столбцы {columns}",
    "no_segments": "Графику нужен хотя бы один сегмент",
    "shares_type": "Доли маркеров должны быть числами",
    "shares_finite": "Все доли маркеров должны быть конечными",
    "counter_type": "Справочник частотности слов должен быть объектом Counter, а не {type}",
    "consonant_type": "Согласная должна быть строкой, а не {type}",
    "consonant_frequency": (
        "Частота согласной должна лежать в интервале [0, 1], а не {frequency}"
    ),
}
# Поверх MESSAGES: новый ключ патча ядра выйдет по-английски, а не сломает импорт
CORE_MESSAGES: Mapping[str, str] = MappingProxyType({**MESSAGES, **_RU_CORE_MESSAGES})
# Тексты команды ruts по ключам CLI_TEXTS ядра
_RU_CLI_TEXTS: dict[str, str] = {
    "description": "Статистики русских текстов",
    "usage": "использование: ",
    "commands": "команды",
    "positionals": "позиционные аргументы",
    "options": "параметры",
    "help_option": "показать эту справку и выйти",
    "version_option": "показать версии библиотеки, ядра и поставщиков и выйти",
    "stats_command": "Вывести статистики текстов",
    "files": "Файлы текстов; без них или для - стандартный ввод",
    "files_metavar": "файлы",
    "stats_option": (
        "Классы статистик через запятую: {names}; по умолчанию все, с --parts - те, "
        "что считают такие части"
    ),
    "stats_option_default": (
        "Классы статистик через запятую: {names}; по умолчанию {defaults}, с --parts - те "
        "из них, что считают такие части"
    ),
    "stats_metavar": "СТАТИСТИКИ",
    "parts_option": "Статистики каждого предложения, строки или абзаца; абзацы разделяет пустая строка",
    "format_option": "Вывод: таблица, JSON или CSV",
    "output_option": "Файл вывода; по умолчанию или для - стандартный вывод",
    "output_metavar": "ВЫВОД",
    "encoding_option": "Кодировка файлов; вывод - в UTF-8",
    "encoding_metavar": "КОДИРОВКА",
    "error": "{prog}: ошибка: {message}",
    "unknown_stats": "неизвестные статистики {name}; доступны: {names}",
    "unknown_encoding": "неизвестная кодировка {encoding}",
    "no_parts": "{name} не считает части {parts}",
    "parts_classes": "ни один класс не считает части {parts}",
    "file_error": "{source}: {error}",
    "decode_error": "{source}: {error}; укажите кодировку параметром -e",
    "no_file": "{source}: нет такого файла или каталога",
    "is_directory": "{source}: это каталог",
    "no_access": "{source}: нет доступа",
    "stats_error": "{source}, {name}: {error}",
    "output_input": (
        "вывод {output} - это и текст {source}, который таблица затерла бы до чтения: "
        "укажите другой вывод"
    ),
    "report_command": "Записать HTML-отчет о тексте",
    "file": "Файл текста; без него или для - стандартный ввод",
    "file_metavar": "файл",
    "title_option": "Заголовок отчета",
    "title_metavar": "ЗАГОЛОВОК",
    "report_encoding_option": "Кодировка файла; отчет - в UTF-8",
    "report_stats_option": "Классы статистик через запятую: {names}; по умолчанию все",
    "report_stats_option_default": "Классы статистик через запятую: {names}; по умолчанию {defaults}",
    "download_command": "Загрузить словари, которые нужны статистикам",
    "datasets_option": "Словари: {names}; по умолчанию все",
    "datasets_metavar": "словари",
    "force_option": "Загрузить словарь, даже если он уже загружен",
    "downloaded": "{name}: загружен",
    "unknown_dataset": "неизвестный словарь {name}; доступны: {names}",
}
# Поверх CLI_TEXTS ядра, как CORE_MESSAGES
CLI_TEXTS: Mapping[str, str] = MappingProxyType({**CORE_CLI_TEXTS, **_RU_CLI_TEXTS})
# Заголовки и подписи HTML-отчета по ключам REPORT_TEXTS ядра
_RU_REPORT_TEXTS: dict[str, str] = {
    "lang": "ru",
    "title": "Статистики текста",
    "statistics": "Статистики",
    "left_out": "Не посчитаны: {names}",
    "statistic": "Статистика",
    "value": "Значение",
    "reading": "Прочтение",
    "sentences": "Предложения",
    "sentence": "Предложение",
    "top_sentences": (
        "{shown} предложений из {total} с наибольшим значением «{stat}», в порядке текста"
    ),
    "highlight": "Подсветка текста",
    "plots": "Графики",
    "sentence_lengths": "Длины предложений в словах",
    "undefined": "-",
}
REPORT_TEXTS: Mapping[str, str] = MappingProxyType({**CORE_REPORT_TEXTS, **_RU_REPORT_TEXTS})
# Соседи ответного «нет» (Нет, не пойду): знаки и слова перед ним, слова после
ANSWER_PARTICLE_PREV_MARKS = frozenset('.!?…,:;—–-«„"(')
ANSWER_PARTICLE_PREV = frozenset({"или", "если", "а", "да", "ну", "ах", "ох", "ой", "эх", "о"})
ANSWER_PARTICLE_NEXT = frozenset({"уж", "же"})
DIVERSITY_STATS_DESC = {
    "ttr": "Type-Token Ratio (TTR)",
    "rttr": "Root Type-Token Ratio (RTTR)",
    "cttr": "Corrected Type-Token Ratio (CTTR)",
    "httr": "Herdan Type-Token Ratio (HTTR)",
    "sttr": "Summer Type-Token Ratio (STTR)",
    "mttr": "Maas Type-Token Ratio (MTTR)",
    "dttr": "Dugast Type-Token Ratio (DTTR)",
    "mattr": "Moving Average Type-Token Ratio (MATTR)",
    "msttr": "Mean Segmental Type-Token Ratio (MSTTR)",
    "mtld": "Measure of Textual Lexical Diversity (MTLD)",
    "mamtld": "Moving Average Measure of Textual Lexical Diversity (MA-MTLD)",
    "mtldw": "Moving Average Measure of Textual Lexical Diversity with Wrap (MTLD-W)",
    "hdd": "Hypergeometric Distribution D (HD-D)",
    "simpson_index": "Индекс Симпсона (D)",
    "inverse_simpson_index": "Обратный индекс Симпсона (1/D)",
    "gini_simpson_index": "Индекс Джини-Симпсона (1-D)",
    "hapax_index": "Гапакс-индекс (Honoré's R)",
    "yule_k": "Характеристика Юла (Yule's K)",
    "yule_i": "Обратная характеристика Юла (Yule's I)",
    "herdan_vm": "Мера Хердана (Herdan's Vm)",
    "sichel_s": "Мера Сишела (Sichel's S)",
    "michea_m": "Мера Мишеа (Michéa's M)",
    "brunet_w": "Мера Брюне (Brunet's W)",
    "dugast_k": "Мера Дюга (Dugast's k)",
    "baayen_p": "Мера Баайена (Baayen's P)",
    "orlov_z": "Мера Орлова (Orlov's Z, слов)",
    "hapax_ratio": "Доля гапаксов",
    "alpha2": "Показатель α₂",
    "entropy": "Энтропия Шеннона (бит)",
    "evenness": "Выравненность",
    "perplexity": "Перплексия",
    "zipf_alpha": "Наклон закона Ципфа (α)",
    "heaps_beta": "Показатель закона Хипса (β)",
    "burstiness": "Взрывность частых лексем",
}
STYLE_STATS_DESC = {
    "classic_nausea": "Классическая тошнота",
    "academic_nausea": "Академическая тошнота (%)",
    "water": "Водность (%)",
    "spam": "Заспамленность (%)",
    "zipf_naturalness": "Естественность по Ципфу (%)",
    "verbal_nouns": "Отглагольные существительные (% существительных)",
    "compound_prepositions": "Производные предлоги (на 100 слов)",
    "parentheticals": "Вводные слова (на 100 слов)",
    "cliches": "Штампы (на 100 слов)",
}
# Нормы SEO-сервисов для StyleStats.describe: нижние границы по убыванию, как шкалы
# удобочитаемости; полоса «больше X» начинается с nextafter(X, inf), scale_level включает границу
STYLE_NORMS: dict[str, tuple[tuple[float, str], ...]] = {
    "classic_nausea": (
        (nextafter(7, inf), "выше нормы Advego"),
        (nextafter(5, inf), "у верхней границы нормы Advego"),
        (0, "норма Advego"),
    ),
    "academic_nausea": (
        (nextafter(15, inf), "выше нормы Advego"),
        (5, "норма Advego"),
        (0, "ниже нормы Advego"),
    ),
    "water": (
        (nextafter(30, inf), "высокая водность по Text.ru"),
        (15, "избыточная водность по Text.ru"),
        (0, "естественная водность по Text.ru"),
    ),
}
VERBAL_NOUN_SUFFIXES = ("ние", "нье", "тие", "тье", "ствие", "ция")
VERBAL_NOUN_LEMMAS = frozenset(
    {
        "производство",
        "воспроизводство",
        "руководство",
        "строительство",
        "господство",
        "вмешательство",
        "доказательство",
        "посредничество",
        "сотрудничество",
        "соперничество",
        "обустройство",
        "устройство",
        "убийство",
        "бегство",
        "предательство",
        "разбирательство",
        "делопроизводство",
        "судопроизводство",
    }
)
# Слова на суффиксы VERBAL_NOUN_SUFFIXES не от глагола или не о действии и состоянии
NON_VERBAL_NOUN_LEMMAS = frozenset(
    {
        "авиация",
        "администрация",
        "ассигнация",
        "бессмертие",
        "варенье",
        "воззвание",
        "воскресенье",
        "декларация",
        "делегация",
        "десятилетие",
        "домашние",
        "достояние",
        "жалованье",
        "житие",
        "заведение",
        "завещание",
        "звание",
        "здание",
        "имение",
        "интеллигенция",
        "интонация",
        "каменье",
        "коалиция",
        "конституция",
        "конференция",
        "кушанье",
        "лекция",
        "мгновение",
        "название",
        "население",
        "нация",
        "несчастье",
        "оппозиция",
        "отверстие",
        "очертание",
        "печенье",
        "платье",
        "позиция",
        "поколение",
        "полиция",
        "поместье",
        "постановление",
        "привидение",
        "провидение",
        "провинция",
        "продовольствие",
        "продукция",
        "прокламация",
        "прошение",
        "расстояние",
        "растение",
        "резолюция",
        "репутация",
        "секция",
        "селение",
        "сладострастие",
        "спокойствие",
        "станция",
        "стихотворение",
        "столетие",
        "строение",
        "сумасшествие",
        "счастье",
        "тенденция",
        "традиция",
        "федерация",
        "фракция",
        "функция",
        "цивилизация",
        "экспедиция",
        "языкознание",
    }
)
COMPOUND_PREPOSITIONS = (
    "в целях",
    "в связи с",
    "в соответствии с",
    "в ходе",
    "в рамках",
    "в случае",
    "в отношении",
    "в силу",
    "в области",
    "в сфере",
    "в части",
    "в адрес",
    "в качестве",
    "в условиях",
    "в порядке",
    "в плане",
    "в деле",
    "в лице",
    "в интересах",
    "в результате",
    "в зависимости от",
    "в процессе",
    "во избежание",
    "во исполнение",
    "за счет",
    "по причине",
    "по линии",
    "по вопросу",
    "по части",
    "на основании",
    "на предмет",
    "на уровне",
    "со стороны",
    "при помощи",
    "с помощью",
    "с целью",
    "с учетом",
    "независимо от",
    "путем",
    "посредством",
    "вследствие",
    "ввиду",
    "согласно",
    "касательно",
    "относительно",
    "применительно к",
    "по отношению к",
    "исходя из",
)
# Вводные слова без пометы Prnt в словаре ruMorph: в ruTS вводные и без нее
PARENTHETICAL_WORDS = frozenset({"небось"})
PARENTHETICALS = (
    "таким образом",
    "как правило",
    "в частности",
    "кроме того",
    "тем не менее",
    "в свою очередь",
    "в первую очередь",
    "по сути",
    "по сути дела",
    "на самом деле",
    "иными словами",
    "другими словами",
    "в целом",
    "в общем",
    "в принципе",
    "в конечном счете",
    "в конечном итоге",
    "по крайней мере",
    "по меньшей мере",
    "с одной стороны",
    "с другой стороны",
    "к сожалению",
    "к счастью",
    "может быть",
    "по всей видимости",
    "как известно",
    "как говорится",
    "по большому счету",
    "прежде всего",
    "стало быть",
    "надо сказать",
    "честно говоря",
    "собственно говоря",
    "между прочим",
    "к примеру",
    "в итоге",
)
OFFICIALESE_CLICHES = (
    "на сегодняшний день",
    "в настоящее время",
    "в настоящий момент",
    "в данный момент",
    "в данное время",
    "на данный момент",
    "на данном этапе",
    "в текущий момент",
    "иметь место",
    "иметь место быть",
    "в кратчайшие сроки",
    "в установленные сроки",
    "в указанный срок",
    "по состоянию на",
    "должным образом",
    "надлежащим образом",
    "в установленном порядке",
    "в полном объеме",
    "в обязательном порядке",
    "в срочном порядке",
    "в рабочем порядке",
    "в индивидуальном порядке",
    "в приоритетном порядке",
    "на постоянной основе",
    "на регулярной основе",
    "на безвозмездной основе",
    "на договорной основе",
    "на конкурсной основе",
    "не представляется возможным",
    "в связи с вышеизложенным",
    "в связи с изложенным",
    "на основании вышеизложенного",
    "с учетом вышеизложенного",
    "в целом ряде",
    "целый ряд",
    "в ряде случаев",
    "в большинстве случаев",
    "как таковой",
    "по факту",
    "по итогам",
    "на местах",
    "по вопросам",
    "в части касающейся",
    "в соответствии с действующим законодательством",
    "довести до сведения",
    "доводить до сведения",
    "доводиться до сведения",
    "довести до вашего сведения",
    "доводить до вашего сведения",
    "поставить вас в известность",
    "ставить вас в известность",
    "принять к сведению",
    "принимать к сведению",
    "приниматься к сведению",
    "принять во внимание",
    "принимать во внимание",
    "приниматься во внимание",
    "взять на контроль",
    "брать на контроль",
    "браться на контроль",
    "поставить на контроль",
    "ставить на контроль",
    "ставиться на контроль",
    "в зоне ответственности",
    "в поле зрения",
    "на повестке дня",
    "в свете",
    "в контексте",
    "в русле",
    "на фоне",
    "в формате",
    "в режиме",
    "в динамике",
    "в перспективе",
    "с точки зрения",
    "в той или иной степени",
    "в той или иной мере",
    "в значительной степени",
    "в значительной мере",
    "в полной мере",
    "в должной мере",
    "оставлять желать лучшего",
    "не остаться в стороне",
    "нельзя не отметить",
    "необходимо отметить",
    "следует отметить",
    "хотелось бы отметить",
    "стоит отметить",
    "нельзя не сказать",
)
# Штампы только в своем контексте (ruts.style_stats.is_cliche_in_context)
CLICHES_BEFORE_GENITIVE = frozenset({"в свете"})
CLICHES_NOT_AFTER_POSITION_VERB = frozenset({"на местах"})
# Источники света и время суток: «в свете фонаря» - не штамп
LIGHT_NOUNS = frozenset(
    {
        "день", "заря", "звезда", "костер", "лампа", "луна", "месяц", "молния", "небо",
        "огонь", "прожектор", "реклама", "свеча", "солнце", "уголь", "уголья", "утро", "фара", "факел",
        "фонарь", "электричество",
    }
)  # fmt: skip
# Глаголы положения: «стояли на местах» - не штамп
POSITION_VERBS = frozenset(
    {
        "быть", "вставать", "встать", "застыть", "замереть", "лежать", "находиться", "оставаться",
        "оставить", "остаться", "останавливаться", "остановиться", "сидеть", "стоять",
    }
)  # fmt: skip
# Знаки, через которые слово - не сосед штампа; кавычки соседей не разделяют
CONTEXT_BREAKS = frozenset(",;:()—–-.!?…")
LIGHT_VERBS = frozenset(
    {
        "осуществлять",
        "осуществить",
        "производить",
        "произвести",
        "проводить",
        "провести",
        "обеспечивать",
        "обеспечить",
        "оказывать",
        "оказать",
        "выполнять",
        "выполнить",
        "совершать",
        "совершить",
        "принимать",
        "принять",
        "давать",
        "дать",
        "делать",
        "сделать",
        "иметь",
        "вести",
        "заниматься",
        "заняться",
        "уделять",
        "уделить",
        "носить",
        "подвергать",
        "подвергнуть",
        "подвергаться",
        "подвергнуться",
        "получать",
        "получить",
        "предпринимать",
        "предпринять",
        "реализовывать",
        "реализовать",
        "осуществляться",
        "производиться",
        "проводиться",
        "обеспечиваться",
        "оказываться",
        "выполняться",
        "совершаться",
        "приниматься",
        "даваться",
        "делаться",
        "вестись",
        "уделяться",
        "предприниматься",
        "реализовываться",
    }
)
# Существительные расщепленных сказуемых вне is_verbal_noun - с глаголами своего оборота
_DO = ("делать", "сделать")
_COMMIT = ("совершать", "совершить")
_CONDUCT = ("проводить", "провести")
_PERFORM = ("производить", "произвести")
_EXECUTE = ("осуществлять", "осуществить")
_FULFIL = ("выполнять", "выполнить")
_SUBJECT = ("подвергать", "подвергнуть")
SPLIT_PREDICATE_NOUNS: dict[str, frozenset[str]] = {
    noun: frozenset(verbs)
    for noun, verbs in {
        "роль": ("выполнять", "выполнить"),
        "работа": (*_CONDUCT, *_EXECUTE, *_PERFORM, *_FULFIL, "вести"),
        "борьба": ("вести",),
        "оценка": (*_CONDUCT, *_EXECUTE, *_PERFORM, *_SUBJECT, "давать", "дать"),
        "характер": ("носить", "иметь", "принимать", "принять"),
        "место": ("иметь",),
        "мера": ("принимать", "принять", "предпринимать", "предпринять"),
        "помощь": ("оказывать", "оказать"),
        "поддержка": ("оказывать", "оказать"),
        "контроль": (*_EXECUTE, *_CONDUCT, *_SUBJECT, "вести"),
        "анализ": (*_CONDUCT, *_PERFORM, *_EXECUTE, *_DO, *_FULFIL, *_SUBJECT, "давать", "дать"),
        "учет": (*_EXECUTE, *_PERFORM, "вести"),
        "ремонт": (*_PERFORM, *_CONDUCT, *_EXECUTE, *_DO, *_FULFIL, "вести"),
        "расчет": (*_PERFORM, *_CONDUCT, *_DO, *_FULFIL),
        "выбор": (*_DO, *_EXECUTE, *_PERFORM),
        "отбор": (*_CONDUCT, *_PERFORM, *_EXECUTE, *_SUBJECT, "вести"),
        "осмотр": (*_CONDUCT, *_PERFORM, *_EXECUTE, *_SUBJECT),
        "поиск": (*_CONDUCT, *_PERFORM, *_EXECUTE, *_FULFIL, "вести"),
        "проверка": (*_CONDUCT, *_PERFORM, *_EXECUTE, *_FULFIL, *_SUBJECT, "вести"),
        "деятельность": (*_EXECUTE, "вести"),
        "возможность": ("давать", "дать", "получать", "получить", "иметь"),
        "шаг": ("предпринимать", "предпринять"),
        "усилие": (*_DO, "предпринимать", "предпринять"),
        "вклад": _DO,
        "попытка": (*_DO, *_COMMIT, "предпринимать", "предпринять"),
        "визит": (*_DO, *_COMMIT),
        "звонок": (*_DO, *_COMMIT),
        "удар": (*_DO, *_COMMIT, *_EXECUTE),
        "прыжок": (*_DO, *_COMMIT),
        "вывод": _DO,
        "заявка": _DO,
        "ошибка": (*_DO, *_COMMIT),
        "функция": (*_EXECUTE, *_FULFIL),
        "название": ("давать", "дать", "носить", "получать", "получить"),
        "резолюция": ("принимать", "принять"),
        "постановление": ("принимать", "принять"),
    }.items()
}
PHON_STATS_DESC = {
    "p_vowels": "Доля гласных",
    "p_sonorants": "Доля сонорных согласных",
    "p_voiced": "Доля звонких шумных согласных",
    "p_voiceless": "Доля глухих шумных согласных",
    "consonant_vowel_ratio": "Отношение согласных к гласным",
    "p_heavy_clusters": "Доля кластеров из 3 и более согласных",
    "hiatuses_per_word": "Зияний гласных на слово",
    "p_junction_hiatus": "Доля стыков слов с зиянием",
    "p_junction_clusters": "Доля стыков слов с 4 и более согласными",
    "cv_entropy": "Энтропия CV-шаблонов слов (бит)",
    "hardness": "Жёсткость",
    "alliteration": "Индекс аллитерации",
    "assonance": "Индекс ассонанса",
    "p_open_syllables": "Доля открытых слогов",
    "mean_syllable_len": "Средняя длина слога (звуков)",
}
PHON_WINDOW_LEN = 3
VERSE_STATS_DESC = {
    "n_lines": "Количество строк",
    "n_stanzas": "Количество строф",
    "meter": "Метр",
    "n_feet": "Число стоп",
    "p_deviations": "Доля отклонений от метра",
    "p_pyrrhics": "Доля пропущенных ударений на иктах",
    "p_rhymed": "Доля рифмованных строк",
    "p_masculine": "Доля мужских окончаний",
    "p_feminine": "Доля женских окончаний",
    "p_dactylic": "Доля дактилических окончаний",
}
# Метры: длина стопы и позиция икта в стопе
VERSE_METERS = {
    "ямб": (2, 1),
    "хорей": (2, 0),
    "дактиль": (3, 0),
    "амфибрахий": (3, 1),
    "анапест": (3, 2),
}
VERSE_CLAUSULAS = ("мужская", "женская", "дактилическая", "гипердактилическая")
VERSE_MAX_DEVIATIONS = 0.1
# Наибольшая доля словарных ударений многосложных слов, перенесенных на икт при
# подгонке под метр, и число переносов, с которого доля учитывается: на RIFMA
# переносов больше 15% лишь у 1% строф, а у силлабики, акцентного стиха и песен -
# у трети текстов и больше; в четверостишии три подвижные формы - норма
VERSE_MAX_MOVED = 0.15
VERSE_MIN_MOVED = 4
# Наименьшее число словарных ударений многосложных слов, при котором подбирается метр:
# короче шести ударений (одна-две строки, фраза прозы) в какой-нибудь метр укладывается
# почти любой текст - 43% фраз прозы в 30-90 символов получали метр, с порогом 14%,
# а на RIFMA без метра остаются 3% строф - в основном двустишия, остальные трёх-
# и четверостишия с короткими строками; на PoetryCorpus - 11 стихотворений из 16 405
VERSE_MIN_STRESSES = 6
RHYME_WINDOW = 4
# Односложные предлоги, союзы и частицы - в стихе безударны
VERSE_PROCLITICS = frozenset(
    (
        "а", "б", "без", "бы", "в", "во", "для", "до", "ж", "же", "за", "и", "из", "из-за", "из-под", "к",
        "ко", "ли", "ль", "на", "над", "не", "ни", "но", "о", "об", "от", "по", "под", "пред", "при",
        "про", "с", "со", "у", "чрез",
    )
)  # fmt: skip
# Многосложные служебные слова - ударны только на икте
VERSE_WEAK_WORDS = frozenset(
    (
        "будто", "вдоль", "вместо", "возле", "вокруг", "дабы", "ежели", "если", "зато", "ибо", "изо",
        "или", "коли", "кроме", "либо", "между", "мимо", "надо", "обо", "около", "передо", "перед",
        "подо", "после", "предо", "притом", "причем", "против", "ради", "словно", "среди",
        "также", "тоже", "хотя", "чтобы", "через",
    )
)  # fmt: skip
# Исправления ошибочных и подвижных ударений словаря all_accents: номер ударного слога
STRESS_CORRECTIONS = {
    "авто": 1, "аминь": 1, "баян": 1, "берег": 0, "больно": 0, "бою": 1, "боях": 1, "ведомо": 0,
    "ведро": 1, "веках": 1, "весны": 1, "вина": 1, "войны": 1, "ворон": 0, "ворона": 1,
    "вперед": 1, "высоты": 2, "глубины": 2, "глядя": 0, "головы": 2, "голоден": 0, "горечь": 0,
    "горячей": 1, "дана": 1, "дано": 1, "дарует": 1, "двери": 0, "дворяне": 1, "дитя": 1,
    "днепром": 1, "добро": 1, "должна": 1, "должно": 1, "должны": 1, "домино": 2, "дому": 0,
    "дорог": 1, "дорога": 1, "дороги": 1, "дорогою": 1, "дошла": 1, "дошло": 1, "другом": 0,
    "дружит": 0, "душу": 0, "ежа": 1, "елей": 1, "еще": 1, "зазря": 1, "запах": 0, "зарево": 0,
    "зато": 1, "земли": 1, "зимы": 1, "злато": 0, "золота": 0, "золото": 0, "иван": 1, "именно": 0,
    "испито": 1, "капель": 1, "кино": 1, "когти": 0, "красоты": 2, "кругом": 1, "крыла": 1,
    "крыло": 1, "лауры": 1, "легонько": 1, "лесам": 1, "лесами": 1, "лесах": 1, "литой": 1,
    "луны": 1, "любим": 1, "мало": 0, "манит": 0, "метро": 1, "мещане": 1, "минутой": 1, "моем": 1,
    "молча": 0, "молю": 1, "мою": 1, "моя": 1, "наготы": 2, "насквозь": 1, "начала": 1,
    "начало": 1, "нашей": 0, "невы": 1, "него": 1, "нежно": 0, "немоты": 2, "нигде": 1, "ночи": 0,
    "обводит": 1, "общей": 0, "окрест": 1, "олег": 1, "оно": 1, "орденов": 2, "орут": 1,
    "осветит": 1, "осыпает": 2, "отчего": 2, "пары": 0, "пахнет": 0, "перед": 0, "передо": 0,
    "пища": 0, "погреб": 0, "подарит": 1, "подводит": 1, "подобьем": 1, "пока": 1, "полей": 1,
    "полет": 1, "полке": 0, "полноты": 2, "полон": 0, "получит": 1, "полынью": 1, "помочь": 1,
    "поры": 1, "после": 0, "постели": 1, "потом": 1, "правильно": 0, "предо": 0, "презренный": 1,
    "приводит": 1, "пригоршни": 0, "пример": 1, "приносишь": 1, "причем": 1, "пришла": 1,
    "пришло": 1, "пробудит": 1, "произносит": 2, "проснись": 1, "проснусь": 1, "проснутся": 1,
    "простоты": 2, "прошла": 1, "прошло": 1, "пустоты": 2, "разводит": 1, "рассыпает": 2,
    "родины": 0, "рождества": 2, "россией": 1, "россия": 1, "руси": 1, "сатана": 2, "сатаны": 2,
    "себе": 1, "сестры": 0, "сила": 0, "силе": 0, "силу": 0, "синим": 0, "склонится": 1,
    "славяне": 1, "слепоты": 2, "создал": 1, "соловей": 2, "сорок": 0, "спеша": 1, "спешат": 1,
    "спешит": 1, "спешу": 1, "стороны": 2, "строчки": 0, "струи": 1, "судьбы": 1, "суровей": 1,
    "такова": 2, "таковых": 2, "темноты": 2, "теплом": 1, "теплоты": 2, "тесноты": 2,
    "тихонько": 1, "тишины": 2, "тканей": 0, "того": 1, "толпы": 1, "торопит": 1, "уводит": 1,
    "уже": 1, "украина": 2, "уносит": 1, "уносишь": 1, "ура": 1, "хоре": 0, "хорошенько": 2,
    "христиан": 2, "христиане": 2, "христос": 1, "цвету": 1, "чела": 1, "чистоты": 2, "широты": 2,
}  # fmt: skip
# Модальные и фазовые глаголы и модальные слова одной предикации с инфинитивом: сочетаются
# с безличным инфинитивом (может пойти дождь, начало темнеть, нужно уйти); «нужно», «необходимо»,
# «возможно», «невозможно» - краткие прилагательные с леммами «нужный», «необходимый», «возможный»,
# «невозможный» или наречия
INFINITIVE_PERIPHRASES = frozenset(
    {
        "мочь",
        "смочь",
        "должен",
        "начать",
        "начинать",
        "стать",
        "продолжать",
        "продолжить",
        "перестать",
        "переставать",
        "кончить",
        "кончать",
        "закончить",
        "заканчивать",
        "прекратить",
        "прекращать",
        "бросить",
        "бросать",
        "приняться",
        "приниматься",
        "пуститься",
        "пускаться",
        "броситься",
        "бросаться",
        "взяться",
        "браться",
        "кинуться",
        "кидаться",
        "прийтись",
        "приходиться",
        "стоить",
        "надо",
        "нужный",
        "можно",
        "нельзя",
        "необходимый",
        "возможный",
        "возможно",
        "невозможный",
        "невозможно",
        "следовать",
        "пора",
    }
)
# Подчинительные союзы, с которыми клауза conj или parataxis - придаточная: парсер вешает
# придаточное на главное как однородное (ушел, ибо устал); «то», «как», «будто», «словно» - нет:
# соотносительное слово (если..., то), сравнение и вводные, частица при однородном сказуемом
SUBORDINATING_MARKS = frozenset(
    {
        "ибо",
        "потому что",
        "потому как",
        "оттого что",
        "так как",
        "поскольку",
        "если",
        "ежели",
        "коли",
        "кабы",
        "раз",
        "когда",
        "пока",
        "едва",
        "лишь",
        "как только",
        "лишь только",
        "хотя",
        "хоть",
        "чтобы",
        "чтоб",
        "дабы",
        "что",
        "так что",
        "чем",
        "нежели",
        "тогда как",
        "в случае если",
    }
)
# «Как» после этих слов - часть составного союза: после того как, перед тем как, с тех пор как,
# в то время как
COMPOUND_AS_PREV_WORDS = frozenset({"того", "тем", "пор", "время"})
# Соотносительное слово главной клаузы: союз и «то» у одного сказуемого (когда пришел, то...) -
# парсер потерял придаточное, и сказуемое - главная клауза
CORRELATIVE_WORDS = frozenset({"то"})
# После этих слов союз - часть частицы или сравнения: не то что, не то чтоб, всё равно что
NON_SUBORDINATING_PREV_PHRASES = frozenset({"не то", "всё равно", "все равно"})
# Союзы, которые бывают и местоимениями или частицами: что ж, что ль, что за, что называется,
# а в начале реплики с вопросом или восклицанием - «А что вы сделаете?»
PRONOUN_MARKS = frozenset({"что", "чем"})
PRONOUN_MARK_NEXT_WORDS = frozenset({"ж", "же", "ль", "ли", "за", "называется"})
REPLICA_OPENING_WORDS = frozenset({"а", "и", "но", "да", "ну"})
# Знаки, после которых в предложении начинается реплика или вопрос: тире, двоеточие
REPLICA_BOUNDARIES = frozenset({"—", "–", "-", ":"})
# Модальные краткие прилагательные, с которыми инфинитив - составное глагольное сказуемое
# (Русская грамматика 1980): готов уйти, рад помочь; полная форма - нет (оказался способным понять).
# Леммы форм рода и числа как прилагательного и как глагола: намерена - намерен или намерить
MODAL_SHORT_ADJECTIVES = frozenset(
    {
        "готовый",
        "рад",
        "намеренный",
        "намерен",
        "намерить",
        "обязанный",
        "обязать",
        "способный",
        "склонный",
        "вынужденный",
        "вынудить",
    }
)
# Побудительные формы, с которыми инфинитив - одна предикация (давайте играть)
HORTATIVE_WORDS = frozenset({"давай", "давайте"})
SYNTAX_STATS_DESC = {
    "mean_dependency_distance": "Средняя длина зависимости",
    "std_dependency_distance": "Стандартное отклонение длины зависимости",
    "max_dependency_distance": "Средний максимум длины зависимости в предложении",
    "p_adjacent_dependencies": "Доля смежных связей",
    "tree_depth": "Средняя глубина дерева зависимостей предложения",
    "leaves_per_sent": "Листьев на предложение",
    "subtrees_per_sent": "Поддеревьев на предложение",
    "nodes_per_leaf": "Среднее число узлов на лист в предложении",
    "words_before_root": "Среднее число слов до вершины предложения",
    "verb_valency": "Валентность финитных глаголов",
    "coordination_chains_per_sent": "Сочинительных цепочек на предложение",
    "mean_coordination_chain_len": "Средняя длина сочинительной цепочки",
    "clauses_per_sent": "Клауз на предложение",
    "mean_clause_len": "Средняя длина клаузы (слов)",
    "subordinate_clauses_per_sent": "Придаточных клауз на предложение",
    "p_complex_sents": "Доля предложений с придаточными",
    "infinitive_clauses_per_sent": "Инфинитивных клауз на предложение",
    "t_units_per_sent": "T-единиц на предложение",
    "mean_t_unit_len": "Средняя длина T-единицы (слов)",
    "clauses_per_t_unit": "Клауз на T-единицу",
    "p_complex_t_units": "Доля T-единиц с придаточными",
    "verb_phrases_per_t_unit": "Глагольных групп на T-единицу",
    "coordinate_phrases_per_clause": "Сочинённых групп на клаузу",
    "complex_nominals_per_clause": "Сложных именных групп на клаузу",
    "modifiers_per_noun": "Модификаторов на именную группу",
    "prep_chains_per_sent": "Предложных цепочек на предложение",
    "max_prep_chain_len": "Максимальная длина предложной цепочки",
    "genitive_chains_per_sent": "Цепочек родительных падежей на предложение",
    "max_genitive_chain_len": "Максимальная длина цепочки родительных падежей",
    "nominal_chains_per_sent": "Именных цепочек на предложение",
    "max_nominal_chain_len": "Максимальная длина именной цепочки",
    "participle_clauses_per_sent": "Причастных оборотов на предложение",
    "mean_participle_clause_len": "Средняя длина причастного оборота (слов)",
    "converb_clauses_per_sent": "Деепричастных оборотов на предложение",
    "mean_converb_clause_len": "Средняя длина деепричастного оборота (слов)",
    "p_passive": "Доля пассивных форм среди глаголов",
    "p_agentless_passive": "Доля безагентного пассива",
    "infinitives_per_sent": "Инфинитивов на предложение",
    "negations_per_sent": "Отрицаний на предложение",
    "split_predicates_per_sent": "Расщеплённых сказуемых на предложение",
    "p_preverbal_subjects": "Доля именных подлежащих перед вершиной",
    "p_preverbal_objects": "Доля именных дополнений перед вершиной",
    "pos_edit_distance": "Редакционное расстояние частей речи соседних предложений",
    "syntax_similarity": "Синтаксическая схожесть соседних предложений",
    "noun_verb_ratio": "Отношение существительных к глаголам",
}
NEGATION_PARTICLES = frozenset({"не", "ни"})
LEXICAL_STATS_DESC = {
    "coverage": "Доля слов, найденных в частотном словаре",
    "mean_ipm": "Средняя частотность (ipm)",
    "mean_ipm_content": "Средняя частотность знаменательных слов (ipm)",
    "mean_log_ipm": "Средняя логарифмическая частотность (lg ipm)",
    "mean_log_ipm_content": "Средняя логарифмическая частотность знаменательных слов",
    "mean_range": "Средний диапазон (R)",
    "mean_dispersion": "Средняя дисперсия (D)",
    "surprisal": "Средний сюрпризал (бит)",
    "perplexity": "Униграммная перплексия",
    "p_top1000": "Доля слов из топ-1000",
    "p_top2000": "Доля слов из топ-2000",
    "p_top5000": "Доля слов из топ-5000",
    "p_top10000": "Доля слов из топ-10000",
    "p_beyond_top10000": "Доля слов вне топ-10000",
    "lexical_density": "Лексическая плотность",
    "p_proper_nouns": "Доля имен собственных",
    "p_abbreviations": "Доля сокращений",
}
COHESION_STATS_DESC = {
    "noun_overlap_adjacent": "Повтор существительных в соседних предложениях",
    "noun_overlap_all": "Повтор существительных во всех парах предложений",
    "argument_overlap_adjacent": "Повтор аргументов в соседних предложениях",
    "argument_overlap_all": "Повтор аргументов во всех парах предложений",
    "content_overlap_adjacent": "Повтор знаменательных слов в соседних предложениях",
    "content_overlap_all": "Повтор знаменательных слов во всех парах предложений",
    "content_overlap_prop_adjacent": "Доля общих знаменательных слов в соседних предложениях",
    "content_overlap_prop_all": "Доля общих знаменательных слов во всех парах предложений",
    "noun_overlap_2_sent": "Повтор существительных в двух следующих предложениях",
    "argument_overlap_2_sent": "Повтор аргументов в двух следующих предложениях",
    "content_overlap_2_sent": "Повтор знаменательных слов в двух следующих предложениях",
    "noun_overlap_para": "Повтор существительных в соседних абзацах",
    "argument_overlap_para": "Повтор аргументов в соседних абзацах",
    "content_overlap_para": "Повтор знаменательных слов в соседних абзацах",
    "p_pronouns": "Доля местоимений",
    "pronoun_noun_ratio": "Отношение местоимений к существительным",
    "p_demonstratives": "Доля указательных местоимений",
    "p_given": "Доля знаменательных слов, встречавшихся ранее",
    "tense_repetition": "Повтор времени в соседних предложениях",
    "aspect_repetition": "Повтор вида в соседних предложениях",
    "temporal_cohesion": "Темпоральная связность",
    "connectors": "Коннекторов на 1000 слов",
    "connectors_inter": "Межпредложенческих коннекторов на 1000 слов",
    "connectors_intra": "Внутрипредложенческих коннекторов на 1000 слов",
    "connectors_causal": "Причинных коннекторов на 1000 слов",
    "connectors_adversative": "Противительных коннекторов на 1000 слов",
    "connectors_concessive": "Уступительных коннекторов на 1000 слов",
    "connectors_temporal": "Временных коннекторов на 1000 слов",
    "connectors_additive": "Аддитивных коннекторов на 1000 слов",
    "connectors_conditional": "Условных коннекторов на 1000 слов",
    "connectors_reformulative": "Переформулирующих коннекторов на 1000 слов",
    "connectors_primary": "Первичных коннекторов на 1000 слов",
    "connectors_secondary": "Вторичных коннекторов на 1000 слов",
}
CONNECTOR_CLASSES = {
    "causal": "причинные",
    "adversative": "противительные",
    "concessive": "уступительные",
    "temporal": "временные",
    "additive": "аддитивные",
    "conditional": "условные",
    "reformulative": "переформулирующие",
}
CONNECTOR_KINDS = {"primary": "первичные", "secondary": "вторичные"}
CONNECTOR_POS_EXTRA = {
    **dict.fromkeys(
        ("допустим", "положим", "предположим", "подытоживая", "резюмируя", "обобщая"),
        frozenset({"VERB"}),
    ),
    **dict.fromkeys(("словом", "главное"), frozenset({"NOUN"})),
}
# Контекстные правила RussianConnectorMatcher: слова - в форме normalize_yo (е вместо ё)
# Слова после коннектора, с которыми он не коннектор (пока что, хоть бы, не правда ли)
CONNECTOR_BLOCKED_AFTER = {
    # Определители и наречия - словами: «того», «его», «только» разборы размечают по-разному
    **dict.fromkeys(
        ("накануне", "после"),
        frozenset(
            {
                "его",
                "ее",
                "их",
                "моего",
                "моей",
                "моих",
                "твоего",
                "твоей",
                "своего",
                "своей",
                "своих",
                "нашего",
                "нашей",
                "наших",
                "вашего",
                "вашей",
                "ваших",
                "этой",
                "этих",
                "той",
                "тех",
                "сего",
                "сих",
                "такого",
                "такой",
                "таких",
                "каких",
                "некоторого",
                "некоторой",
                "некоторых",
                "каждого",
                "каждой",
                "всякого",
                "другого",
                "другой",
                "многих",
                "самого",
                "самых",
                "всей",
                "всех",
                "данного",
                "него",
                "нее",
                "них",
                "себя",
                "меня",
                "тебя",
                "нас",
                "вас",
            }
        ),
    ),
    "едва": frozenset(
        {
            "ли",
            "ль",
            "не",
            "было",
            "может",
            "можно",
            "внятно",
            "заметно",
            "приметно",
            "слышно",
            "видно",
            "достаточно",
            "несколько",
        }
    ),
    "значит": frozenset({"ли"}),
    # Пространственное «из-за» (встал из-за стола, вышла из-за облаков)
    "из-за": frozenset(
        {
            "стола",
            "угла",
            "двери",
            "дверей",
            "облаков",
            "облака",
            "тучи",
            "горы",
            "кустов",
            "спины",
            "плеча",
            "пазухи",
            "границы",
            "перегородки",
            "ширмы",
        }
    ),
    "иначе": frozenset({"как", "чем"}),
    "отчего": frozenset({"же"}),
    "пока": frozenset({"что"}),
    "правда": frozenset({"ли"}),
    "ради": frozenset({"бога", "господа", "христа", "создателя"}),
    "раз": frozenset(
        {"в", "за", "и", "навсегда", "раз", "вечером", "утром", "ночью", "днем", "другой", "лет"}
    ),
    "скорее": frozenset({"бы"}),
    "словом": frozenset({"и"}),
    "хоть": frozenset({"б", "бы"}),
}
# Слова перед коннектором, с которыми он не коннектор (ещё раз, это значит, и так далее)
CONNECTOR_BLOCKED_BEFORE = {
    "всё равно": frozenset(
        {"мне", "тебе", "ему", "ей", "нам", "вам", "им", "не", "было", "будет", "стало", "станет"}
    ),
    "главное": frozenset({"это", "что"}),
    "далее": frozenset({"так"}),
    "значит": frozenset({"что", "это", "не", "ничего", "многое", "много"}),
    "коли": frozenset({"не"}),
    "отчего": frozenset({"знал", "знаю", "понять", "спросил", "спросила"}),
    "правда": frozenset(
        {
            "не",
            "это",
            "моя",
            "твоя",
            "своя",
            "вся",
            "одна",
            "такая",
            "сущая",
            "совершенная",
            "была",
        }
    ),
    "раз": frozenset(
        {
            "еще",
            "как",
            "как-то",
            "не",
            "ни",
            "это",
            "в",
            "на",
            "раз",
            "хоть",
            "только",
            "который",
            "нескольку",
            "один",
            "два",
            "три",
            "четыре",
            "пять",
            "шесть",
            "семь",
            "восемь",
            "девять",
            "десять",
            "двадцать",
            "сто",
            "десятки",
            "сотни",
            "сотню",
            "тысячу",
            "тысячи",
            "миллион",
            "первый",
            "второй",
            "третий",
            "четвертый",
            "пятый",
            "шестой",
            "седьмой",
            "восьмой",
            "девятый",
            "десятый",
            "сотый",
            "последний",
            "следующий",
            "прошлый",
            "очередной",
            "лишний",
            "каждый",
            "всякий",
            "иной",
            "другой",
            "этот",
            "тот",
            "сей",
            "несколько",
            "много",
            "сколько",
            "столько",
        }
    ),
    "скорее": frozenset({"можно", "чем"}),
    "словом": frozenset({"под", "с", "со", "этим", "тем", "сим", "таким", "каждым", "ни"}),
}
# Коннекторы, которые внутри предложения засчитываются только после этих слов (и отсюда)
CONNECTOR_ONLY_AFTER = {
    "иначе": frozenset({"а", "и", "но", "или"}),
    "короче": frozenset({"и", "а", "но", "да", "ну"}),
    "отсюда": frozenset({"и", "а", "но", "да"}),
    "скорее": frozenset({"или", "а", "но", "и"}),
}
# Подчинительные союзы и предлоги сверх однословных с SCONJ и ADP: открывая предложение,
# начинают его придаточное или предложную группу; «ежели», «коли», «кабы», «пока», «раз», «хоть»,
# «едва» разметка может отнести не к SCONJ; «потому что», «так что», «тогда как»
# в начале предложения - парцелляция, связь с предыдущим
CONNECTOR_SUBORDINATORS = frozenset(
    {
        "ежели",
        "коли",
        "кабы",
        "пока",
        "раз",
        "хоть",
        "едва",
        "несмотря на",
        "невзирая на",
        "в отличие от",
        "в целях",
        "с целью",
        "по причине",
        "в случае",
        "при условии",
        "оттого что",
        "так как",
        "в силу того что",
        "в связи с тем что",
        "по причине того что",
        "по той причине что",
        "благодаря тому что",
        "из-за того что",
        "вследствие того что",
        "ввиду того что",
        "для того чтобы",
        "с тем чтобы",
        "ради того чтобы",
        "между тем как",
        "несмотря на то что",
        "невзирая на то что",
        "вопреки тому что",
        "независимо от того что",
        "независимо от того",
        "даже если",
        "даже когда",
        "хотя и",
        "пусть и",
        "пусть даже",
        "пускай и",
        "пускай даже",
        "как бы ни",
        "как и",
        "что бы ни",
        "сколько ни",
        "пока не",
        "как только",
        "лишь только",
        "прежде чем",
        "перед тем как",
        "после того как",
        "с тех пор как",
        "до тех пор пока",
        "по мере того как",
        "в то время как",
        "до того как",
        "в тот момент когда",
        "в момент когда",
        "если бы",
        "если не",
        "лишь если",
        "только если",
        "если только",
        "если же",
        "в случае если",
        "при условии что",
        "при том условии что",
    }
)
# Вопросительное «отчего» в начале предложения
CONNECTOR_NOT_AT_START = frozenset({"отчего"})
# Подчинительные союзы, которые в начале предложения присоединяют его к предыдущему (парцелляция)
CONNECTOR_PARCELLATION = frozenset({"ибо"})
# Коннекторы, правила которых читают слова через знак препинания: «отчего» после глагола
# всегда отделено запятой (не знал, отчего)
CONNECTOR_READ_THROUGH_MARKS = frozenset({"отчего"})
# Коннекторы, которые знак препинания между их словами разделяет: «так, как» - сравнение,
# «так, что» - степень, а не причина и следствие
CONNECTOR_SPLIT_BY_MARKS = frozenset({"так как", "так что"})
# Части речи слова после коннектора, с которыми он предлог или член предложения
# (после обеда, едва заметный, значит бояться, раз пять)
CONNECTOR_BLOCKED_AFTER_POS = {
    **dict.fromkeys(("после", "накануне"), frozenset({"NOUN", "PROPN", "ADJ", "NUM"})),
    "едва": frozenset({"VERB", "AUX", "ADJ"}),
    "значит": frozenset({"VERB"}),
    "раз": frozenset({"NUM", "ADJ", "DET"}),
}
DEMONSTRATIVE_LEMMAS = frozenset(
    {"этот", "это", "тот", "то", "такой", "таковой", "столько", "сей", "оный"}
)
# Указательные только как местоимения (PRON, DET): у союза и частицы та же лемма (то..., то)
DEMONSTRATIVE_PRONOUN_LEMMAS = frozenset({"то"})
# Притяжательные личных местоимений - аргументы связности с леммой личного местоимения
POSSESSIVE_REFERENTS = {"его": "он", "её": "она", "ее": "она", "их": "они"}
STOPWORD_POS = frozenset({"ADP", "CCONJ", "SCONJ", "PART", "PRON", "DET", "INTJ"})
# Местоименные наречия стоп-слов: указательные, вопросительные и относительные (там, где, почему)
PRONOMINAL_TYPES = frozenset({"Dem", "Int", "Rel"})
# «Вода» Text.ru: без предлогов и местоименных прилагательных, которые есть в STOPWORD_POS
WATER_POS = frozenset({"CCONJ", "SCONJ", "PART", "PRON", "INTJ"})
# Подписи графиков: ключи VISUALIZER_LABELS ядра anyTS
VISUALIZER_LABELS = {
    "zipf": {
        "title": "Закон Ципфа",
        "xlabel": "Ранк слова",
        "ylabel": "Частота слова",
        "experimental": "Экспериментальный закон",
        "theoretical": "Теоретический закон",
        "fit": "Ципф-Мандельброт: q={q:.2f}, s={s:.2f}",
    },
    "zipf_theory": {"theoretical": "Теоретический закон"},
    "rhythm_plot": {
        "title": "Ритм строк",
        "xlabel": "Слог",
        "ylabel": "Строка",
        "stressed": "Ударный слог",
        "unstressed": "Безударный слог",
    },
    "heaps_plot": {
        "title": "Закон Хипса",
        "xlabel": "Длина текста, слов",
        "ylabel": "Размер словаря",
        "growth": "Рост словаря",
        "fit": "K·N^β: K={k:.2f}, β={beta:.2f}",
    },
    "frequency_spectrum_plot": {
        "title": "Спектр частот",
        "xlabel": "Частота лексемы m",
        "ylabel": "Число лексем V(m)",
    },
    "sentence_lengths_plot": {
        "title": "Длины предложений",
        "xlabel": "Номер предложения",
        "ylabel": "Слов в предложении",
        "length": "Длина предложения",
        "average": "Скользящее среднее ({window})",
        "distribution": "Распределение",
    },
    "fingerprinting": {"title": "Литературная дактилоскопия"},
    "dispersion_plot": {
        "title": "Лексическая дисперсия",
        "xlabel": "Позиция слова в тексте",
    },
    "keyness_plot": {
        "title": "Ключевые слова",
        "xlabel": "|{field}|",
        "xlabel_log": "|log2({field})|",
        "target": "целевой корпус",
        "reference": "эталонный корпус",
    },
    "dendrogram_plot": {"title": "Кластеризация текстов", "xlabel": "Расстояние"},
    "pca_plot": {
        "title": "Главные компоненты",
        "xlabel": "Компонента 1 ({share:.1%})",
        "ylabel": "Компонента 2 ({share:.1%})",
    },
    "mds_plot": {
        "title": "Многомерное шкалирование",
        "xlabel": "Измерение 1",
        "ylabel": "Измерение 2",
    },
    "delta_histogram_plot": {
        "title": "Расстояния внутри и между авторами",
        "xlabel": "Расстояние",
        "ylabel": "Плотность",
        "within": "Один автор",
        "between": "Разные авторы",
    },
    "rolling_delta_plot": {
        "title": "Скользящая дельта",
        "xlabel": "Середина окна",
        "ylabel": "Расстояние",
    },
    "zeta_scatter_plot": {
        "title": "Маркеры Zeta в сегментах",
        "xlabel": "Доля избегаемых слов",
        "ylabel": "Доля предпочитаемых слов",
    },
    "mendenhall_plot": {
        "title": "Кривые Менденхолла",
        "xlabel": "Длина слова, символов",
        "ylabel": "Доля слов",
    },
}
HIGHLIGHT_LAYERS_DESC = {
    "long_sents": "Длинные предложения",
    "complex_words": "Сложные слова",
    "rare_words": "Редкие слова",
    "passive": "Пассив",
    "participle_clauses": "Причастные обороты",
    "converb_clauses": "Деепричастные обороты",
    "genitive_chains": "Цепочки родительных",
    "split_predicates": "Расщеплённые сказуемые",
    "verbal_nouns": "Отглагольные существительные",
    "compound_prepositions": "Производные предлоги",
    "cliches": "Штампы",
    "stopwords": "Стоп-слова",
    "parentheticals": "Вводные слова",
    "connectors": "Коннекторы",
    "alliteration": "Аллитерация",
}
HIGHLIGHT_LAYER_GROUPS = {
    "Читаемость": ("long_sents", "complex_words", "rare_words"),
    "Синтаксис": (
        "passive",
        "participle_clauses",
        "converb_clauses",
        "genitive_chains",
        "split_predicates",
    ),
    "Канцелярит": ("verbal_nouns", "compound_prepositions", "cliches"),
    "Стиль": ("stopwords", "parentheticals", "connectors"),
    "Фоника": ("alliteration",),
}
HIGHLIGHT_DEFAULT_LAYERS = (
    "long_sents",
    "complex_words",
    "passive",
    "genitive_chains",
    "split_predicates",
    "cliches",
)
# Разметка документа, которая нужна слою
HIGHLIGHT_LAYER_ANNOTATIONS = {
    "passive": ("deprel",),
    "participle_clauses": ("deprel",),
    "converb_clauses": ("deprel",),
    "genitive_chains": ("deprel",),
    "split_predicates": ("deprel",),
}
# Названия столбцов документа в сообщении о недоступном слое
HIGHLIGHT_ANNOTATION_NAMES = {
    "head": "разбор зависимостей",
    "deprel": "разбор зависимостей",
    "lemma": "леммы",
    "upos": "части речи",
    "xpos": "теги",
    "feats": "морфологические признаки",
}
# Стили CSS слоев; где фоны слоев пересекаются, побеждает более поздний
HIGHLIGHT_LAYER_STYLES = {
    "long_sents": "background: #fef9c3;",
    "stopwords": "background: #bae6fd;",
    "complex_words": "background: #fed7aa;",
    "rare_words": "background: #e5e7eb;",
    "passive": "background: #fecaca;",
    "verbal_nouns": "background: #e9d5ff;",
    "compound_prepositions": "background: #a7f3d0;",
    "cliches": "background: #fbcfe8;",
    "parentheticals": "background: #d9f99d;",
    "participle_clauses": "border-bottom: 2px solid #7c3aed;",
    "converb_clauses": "border-bottom: 2px solid #0d9488;",
    "genitive_chains": "border-bottom: 2px solid #b45309;",
    "split_predicates": "border-bottom: 2px solid #dc2626;",
    "connectors": "border-bottom: 2px dashed #2563eb;",
    "alliteration": (
        "text-decoration-line: underline; text-decoration-style: dotted; "
        "text-decoration-color: #db2777; text-decoration-thickness: 2px; "
        "text-underline-offset: 3px;"
    ),
}
LONG_SENT_WORD_FACTOR = 20
ALLITERATION_IGNORED_LETTERS = frozenset("й")
RU_LETTER_FREQUENCIES = {
    "о": 0.1097, "е": 0.0845, "а": 0.0801, "и": 0.0735, "н": 0.0670, "т": 0.0626,
    "с": 0.0547, "р": 0.0473, "в": 0.0454, "л": 0.0440, "к": 0.0349, "м": 0.0321,
    "д": 0.0298, "п": 0.0281, "у": 0.0262, "я": 0.0201, "ы": 0.0190, "ь": 0.0174,
    "г": 0.0170, "з": 0.0165, "б": 0.0159, "ч": 0.0144, "й": 0.0121, "х": 0.0097,
    "ж": 0.0094, "ш": 0.0073, "ю": 0.0064, "ц": 0.0048, "щ": 0.0036, "э": 0.0032,
    "ф": 0.0026, "ъ": 0.0004, "ё": 0.0004,
}  # fmt: skip

# Знаки при первом слове окна split_windows, те из них, что закрывают слово, если приклеены
# к нему, и знаки, после которых такой знак закрывает окно
OPENING_MARKS = frozenset('«"„“‘([{—–―-')
SYMMETRIC_MARKS = frozenset('"“‘—–―-')
CLOSING_MARKS = frozenset(".!?…,;)]»")
FUNCTION_UD_POS = ("ADP", "CCONJ", "SCONJ", "PART", "PRON", "DET", "INTJ")
