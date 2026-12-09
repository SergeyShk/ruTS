import anyts.visualizers

from ..utils import with_core_messages
from ._labels import with_russian_labels

heaps_plot = with_russian_labels(with_core_messages(anyts.visualizers.heaps_plot))
frequency_spectrum_plot = with_russian_labels(
    with_core_messages(anyts.visualizers.frequency_spectrum_plot)
)
