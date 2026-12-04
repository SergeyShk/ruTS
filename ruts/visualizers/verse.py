from anyts.visualizers.verse import rhythm_plot as core_rhythm_plot

from ..utils import with_core_messages
from ._labels import with_russian_labels

rhythm_plot = with_russian_labels(with_core_messages(core_rhythm_plot))
