from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING

import anyts
import anyts.diversity_stats
from anyts.constants import (
    DIVERSITY_LOG_BASE,
    HDD_SAMPLE_SIZE,
    MATTR_WINDOW_LEN,
    MTLD_MIN_LEN,
    MTLD_TTR_THRESHOLD,
)
from anyts.diversity_stats import (
    HeapsFit as HeapsFit,
    WindowStats as WindowStats,
    ZipfMandelbrot as ZipfMandelbrot,
)
from anyts.utils import fold_form, is_document, source_type_error

from .constants import CORE_MESSAGES, DIVERSITY_STATS_DESC
from .exceptions import SourceTypeError
from .utils import core_messages, document_words, get_document, with_core_messages

if TYPE_CHECKING:
    from anyseg import Document

calc_alpha2 = with_core_messages(anyts.diversity_stats.calc_alpha2)
calc_baayen_p = with_core_messages(anyts.diversity_stats.calc_baayen_p)
calc_brunet_w = with_core_messages(anyts.diversity_stats.calc_brunet_w)
calc_burstiness = with_core_messages(anyts.diversity_stats.calc_burstiness)
calc_cttr = with_core_messages(anyts.diversity_stats.calc_cttr)
calc_dttr = with_core_messages(anyts.diversity_stats.calc_dttr)
calc_dugast_k = with_core_messages(anyts.diversity_stats.calc_dugast_k)
calc_entropy = with_core_messages(anyts.diversity_stats.calc_entropy)
calc_evenness = with_core_messages(anyts.diversity_stats.calc_evenness)
calc_frequency_spectrum = with_core_messages(anyts.diversity_stats.calc_frequency_spectrum)
calc_gini_simpson_index = with_core_messages(anyts.diversity_stats.calc_gini_simpson_index)
calc_hapax_index = with_core_messages(anyts.diversity_stats.calc_hapax_index)
calc_hapax_ratio = with_core_messages(anyts.diversity_stats.calc_hapax_ratio)
calc_hdd = with_core_messages(anyts.diversity_stats.calc_hdd)
calc_heaps_beta = with_core_messages(anyts.diversity_stats.calc_heaps_beta)
calc_herdan_vm = with_core_messages(anyts.diversity_stats.calc_herdan_vm)
calc_httr = with_core_messages(anyts.diversity_stats.calc_httr)
calc_inverse_simpson_index = with_core_messages(anyts.diversity_stats.calc_inverse_simpson_index)
calc_mamtld = with_core_messages(anyts.diversity_stats.calc_mamtld)
calc_mattr = with_core_messages(anyts.diversity_stats.calc_mattr)
calc_michea_m = with_core_messages(anyts.diversity_stats.calc_michea_m)
calc_msttr = with_core_messages(anyts.diversity_stats.calc_msttr)
calc_mtld = with_core_messages(anyts.diversity_stats.calc_mtld)
calc_mtldw = with_core_messages(anyts.diversity_stats.calc_mtldw)
calc_mttr = with_core_messages(anyts.diversity_stats.calc_mttr)
calc_orlov_z = with_core_messages(anyts.diversity_stats.calc_orlov_z)
calc_perplexity = with_core_messages(anyts.diversity_stats.calc_perplexity)
calc_rttr = with_core_messages(anyts.diversity_stats.calc_rttr)
calc_sichel_s = with_core_messages(anyts.diversity_stats.calc_sichel_s)
calc_simpson_index = with_core_messages(anyts.diversity_stats.calc_simpson_index)
calc_sttr = with_core_messages(anyts.diversity_stats.calc_sttr)
calc_ttr = with_core_messages(anyts.diversity_stats.calc_ttr)
calc_yule_i = with_core_messages(anyts.diversity_stats.calc_yule_i)
calc_yule_k = with_core_messages(anyts.diversity_stats.calc_yule_k)
calc_zipf_alpha = with_core_messages(anyts.diversity_stats.calc_zipf_alpha)
fit_heaps = with_core_messages(anyts.diversity_stats.fit_heaps)
fit_zipf_mandelbrot = with_core_messages(anyts.diversity_stats.fit_zipf_mandelbrot)
vocabulary_growth = with_core_messages(anyts.diversity_stats.vocabulary_growth)


def check_params(
    *,
    mattr_window_len: int = MATTR_WINDOW_LEN,
    mtld_threshold: float = MTLD_TTR_THRESHOLD,
    mtld_min_len: int = MTLD_MIN_LEN,
    hdd_sample_size: int = HDD_SAMPLE_SIZE,
    log_base: float = DIVERSITY_LOG_BASE,
    messages: Mapping[str, str] = CORE_MESSAGES,
) -> None:
    """
    Проверка параметров метрик лексического разнообразия

    Аргументы:
        mattr_window_len (int): Размер окна для MATTR и сегмента для MSTTR
        mtld_threshold (float): Порог TTR для MTLD, MA-MTLD и MTLD-W
        mtld_min_len (int): Минимальная длина фактора для MTLD, MA-MTLD и MTLD-W
        hdd_sample_size (int): Размер выборки для HD-D
        log_base (float): Основание логарифма для метрик Саммера, Мааса и Дюгаста
        messages (dict[str, str]): Сообщения об ошибках по ключам (CORE_MESSAGES)

    Исключения:
        ParameterError: Если параметр не число своего типа или вне допустимых значений
    """
    anyts.diversity_stats.check_params(
        mattr_window_len=mattr_window_len,
        mtld_threshold=mtld_threshold,
        mtld_min_len=mtld_min_len,
        hdd_sample_size=hdd_sample_size,
        log_base=log_base,
        messages=core_messages(messages),
    )


def calc_windowed(
    text: Sequence[str],
    metric: Callable[[Sequence[str]], float],
    *,
    window_len: int = 100,
    step: int | None = None,
    confidence: float = 0.95,
    messages: Mapping[str, str] = CORE_MESSAGES,
) -> WindowStats:
    """
    Вычисление метрики в скользящем окне

    Описание:
        Метрика считается по последовательным окнам текста равной длины, по значениям
        окон - среднее, выборочное стандартное отклонение и доверительный интервал
        среднего по распределению Стьюдента; текст короче окна - одно окно

    Аргументы:
        text (list[str]): Список слов
        metric (callable): Функция, вычисляющая метрику по списку слов
        window_len (int): Размер окна
        step (int): Шаг окна, по умолчанию равен размеру окна
        confidence (float): Уровень доверия
        messages (dict[str, str]): Сообщения об ошибках по ключам (CORE_MESSAGES)

    Вывод:
        WindowStats: Среднее, стандартное отклонение, границы интервала и число окон

    Исключения:
        ParameterError: Если размер окна, шаг или уровень доверия заданы неверно
        SourceTypeError: Если слова не список строк или метрика не функция
    """
    return anyts.diversity_stats.calc_windowed(
        text,
        metric,
        window_len=window_len,
        step=step,
        confidence=confidence,
        messages=core_messages(messages),
    )


class DiversityStats(anyts.DiversityStats):
    """
    Класс для вычисления основных метрик лексического разнообразия текста

    Описание:
        Лексическое разнообразие - богатство словаря текста заданной длины. Фактор MTLD
        закрывается, когда TTR не больше порога

    Ссылки:
        https://ru.wikipedia.org/wiki/Коэффициент_лексического_разнообразия
        https://en.wikipedia.org/wiki/Lexical_diversity
        https://ru.wikipedia.org/wiki/Мера_разнообразия
        https://en.wikipedia.org/wiki/Diversity_index
        https://core.ac.uk/download/pdf/82620241.pdf

    Пример использования:
        >>> from ruts import DiversityStats
        >>> text = "Ног нет, а хожу, рта нет, а скажу: когда спать, когда вставать, когда работу начинать"
        >>> ds = DiversityStats(text)
        >>> ds.ttr
        0.7333333333333333
        >>> ds.yule_k
        444.44444444444446
        >>> ds.windowed("ttr", window_len=5)  # doctest: +NUMBER
        WindowStats(mean=0.9333, std=0.1155, lower=0.6465, upper=1.2202, n_windows=3)

    Аргументы:
        source (str|Document): Источник данных (строка или Document)
        words_extractor (WordsExtractor): Инструмент для извлечения слов; для Document
            применяется к его тексту, без него слова - токены документа
            с буквой или цифрой
        mattr_window_len (int): Размер окна для MATTR и сегмента для MSTTR, по умолчанию 50 слов
        mtld_threshold (float): Порог TTR для MTLD, MA-MTLD и MTLD-W, по умолчанию 0.72
        mtld_min_len (int): Минимальная длина фактора для MTLD, MA-MTLD и MTLD-W,
            по умолчанию 10 слов
        hdd_sample_size (int): Размер выборки для HD-D, по умолчанию 42 слова
        log_base (float): Основание логарифма для метрик Summer, Maas и Dugast,
            по умолчанию 10

    Атрибуты:
        words (tuple[str]): Кортеж извлеченных слов, приведенных fold_form
        frequency_spectrum (dict[int, int]): Спектр частот - количество лексем с заданной частотой
        ttr (float): Метрика Type-Token Ratio (TTR)
        rttr (float): Метрика Root Type-Token Ratio (RTTR)
        cttr (float): Метрика Corrected Type-Token Ratio (CTTR)
        httr (float): Метрика Herdan Type-Token Ratio (HTTR)
        sttr (float): Метрика Summer Type-Token Ratio (STTR)
        mttr (float): Метрика Maas Type-Token Ratio (MTTR)
        dttr (float): Метрика Dugast Type-Token Ratio (DTTR)
        mattr (float): Метрика Moving Average Type-Token Ratio (MATTR)
        msttr (float): Метрика Mean Segmental Type-Token Ratio (MSTTR)
        mtld (float): Метрика Measure of Textual Lexical Diversity (MTLD)
        mamtld (float): Метрика Moving Average Measure of Textual Lexical Diversity (MA-MTLD)
        mtldw (float): Метрика MTLD со скользящим окном и заворотом текста (MTLD-W)
        hdd (float): Метрика Hypergeometric Distribution D (HD-D)
        simpson_index (float): Индекс Симпсона (D)
        inverse_simpson_index (float): Обратный индекс Симпсона (1/D)
        gini_simpson_index (float): Индекс Джини-Симпсона (1-D)
        hapax_index (float): Гапакс-индекс, он же Honoré's R
        yule_k (float): Характеристика Юла (Yule's K)
        yule_i (float): Обратная характеристика Юла (Yule's I)
        herdan_vm (float): Мера Хердана (Herdan's Vm)
        sichel_s (float): Мера Сишела (Sichel's S)
        michea_m (float): Мера Мишеа (Michéa's M)
        brunet_w (float): Мера Брюне (Brunet's W)
        dugast_k (float): Мера Дюга (Dugast's k)
        baayen_p (float): Мера Баайена (Baayen's P)
        orlov_z (float): Мера Орлова (Orlov's Z) - длина текста в словах
        hapax_ratio (float): Доля гапаксов среди лексем
        alpha2 (float): Показатель α₂
        entropy (float): Энтропия Шеннона в битах
        evenness (float): Выравненность - отношение энтропии к максимальной
        perplexity (float): Перплексия
        zipf_alpha (float): Наклон закона Ципфа
        heaps_beta (float): Показатель закона Хипса
        burstiness (float): Средняя взрывность лексем с частотой не меньше BURSTINESS_MIN_FREQ

    Методы:
        windowed: Оконный расчет метрики со средним и доверительным интервалом
        get_stats: Получение вычисленных метрик лексического разнообразия текста
        to_dataframe: Получение статистик таблицей из одной строки
        describe: Прочтение статистики по шкале; шкал нет - None
        print_stats: Отображение вычисленных метрик с описанием на экран

    Исключения:
        SourceTypeError: Если источник данных не строка и не Document
            или экстрактор не WordsExtractor
        SourceError: Если в источнике данных отсутствуют слова
        ParameterError: Если параметры метрик заданы некорректно
    """

    stats_desc = DIVERSITY_STATS_DESC
    stats_headers = ("Метрика", "Значение")
    messages = CORE_MESSAGES

    def __init__(
        self,
        source: str | Document,
        *,
        words_extractor: anyts.WordsExtractor | None = None,
        mattr_window_len: int = MATTR_WINDOW_LEN,
        mtld_threshold: float = MTLD_TTR_THRESHOLD,
        mtld_min_len: int = MTLD_MIN_LEN,
        hdd_sample_size: int = HDD_SAMPLE_SIZE,
        log_base: float = DIVERSITY_LOG_BASE,
    ):
        if words_extractor is not None and not isinstance(words_extractor, anyts.WordsExtractor):
            raise SourceTypeError(self.messages["words_extractor_type"])
        check_params(
            mattr_window_len=mattr_window_len,
            mtld_threshold=mtld_threshold,
            mtld_min_len=mtld_min_len,
            hdd_sample_size=hdd_sample_size,
            log_base=log_base,
            messages=self.messages,
        )
        if not (isinstance(source, str) or is_document(source)):
            raise source_type_error(source, messages=self.messages)
        words: Sequence[str] = (
            document_words(get_document(source))
            if words_extractor is None
            else words_extractor.extract(source if isinstance(source, str) else source.text)
        )
        super().__init__(
            [fold_form(word) for word in words],
            mattr_window_len=mattr_window_len,
            mtld_threshold=mtld_threshold,
            mtld_min_len=mtld_min_len,
            hdd_sample_size=hdd_sample_size,
            log_base=log_base,
        )
