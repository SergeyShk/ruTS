import anyts.visualizers

from ..utils import with_core_messages
from ._labels import with_russian_labels

rhythm_plot = with_russian_labels(with_core_messages(anyts.visualizers.rhythm_plot))
