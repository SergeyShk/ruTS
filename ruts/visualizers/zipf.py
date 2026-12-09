import anyts.visualizers

from ..utils import with_core_messages
from ._labels import with_russian_labels

zipf = with_russian_labels(with_core_messages(anyts.visualizers.zipf))
zipf_theory = with_russian_labels(with_core_messages(anyts.visualizers.zipf_theory))
