from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import TYPE_CHECKING, cast

import anyts.corpus.stylometry
from anyts.corpus.stylometry import ZetaScore as ZetaScore
from anyts.utils import check_words, has_words, is_document, is_punctuation

from ..constants import CORE_MESSAGES, FUNCTION_UD_POS
from ..exceptions import SourceError
from ..utils import _RUSSIAN, _parse_word, with_core_messages

if TYPE_CHECKING:
    from anyseg import Document

frequency_table = with_core_messages(anyts.corpus.stylometry.frequency_table)
z_scores = with_core_messages(anyts.corpus.stylometry.z_scores)
delta = with_core_messages(anyts.corpus.stylometry.delta)
delta_profiles = with_core_messages(anyts.corpus.stylometry.delta_profiles)
rolling_delta = with_core_messages(anyts.corpus.stylometry.rolling_delta)
zeta = with_core_messages(anyts.corpus.stylometry.zeta)
zeta_segments = with_core_messages(anyts.corpus.stylometry.zeta_segments)
kilgarriff_chi2 = with_core_messages(anyts.corpus.stylometry.kilgarriff_chi2)
mendenhall_curve = with_core_messages(anyts.corpus.stylometry.mendenhall_curve)
mendenhall_distance = with_core_messages(anyts.corpus.stylometry.mendenhall_distance)


def function_words_profile(source: Sequence[str] | Document) -> dict[str, float]:
    """
    Вычисление профиля служебных слов - долей служебных частей речи

    Описание:
        Доли предлогов, сочинительных и подчинительных союзов, частиц, местоимений,
        детерминативов и междометий (FUNCTION_UD_POS) среди слов текста без знаков
        препинания; части речи - из разметки Document, без нее - по разбору ruMorph
        в контексте предложений, у списка слов - по первому разбору

    Аргументы:
        source (list[str]|Document): Слова текста или Document

    Вывод:
        dict[str, float]: Доли по частям речи из FUNCTION_UD_POS

    Исключения:
        SourceTypeError: Если слова не список строк
        SourceError: Если слов нет
    """
    if is_document(source):
        document = _RUSSIAN.get_document(source, annotations=("upos",))
        tags = [word.upos for word in document.words if has_words(word.form)]
    else:
        words = cast("Sequence[str]", source)
        check_words(words, "source", message=CORE_MESSAGES["words_param"])
        tags = [_parse_word(word).pos for word in words if not is_punctuation(word)]
    if not tags:
        raise SourceError("В источнике данных отсутствуют слова")
    counts = Counter(tags)
    return {pos: counts[pos] / len(tags) for pos in FUNCTION_UD_POS}
