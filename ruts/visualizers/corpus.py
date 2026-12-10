import anyts.visualizers

from ..utils import with_core_messages, with_stripped_marks
from ._labels import with_russian_labels

dispersion_plot = with_russian_labels(
    with_stripped_marks(with_core_messages(anyts.visualizers.dispersion_plot), "words", "targets")
)
keyness_plot = with_russian_labels(with_core_messages(anyts.visualizers.keyness_plot))
collocation_network = with_core_messages(anyts.visualizers.collocation_network)
