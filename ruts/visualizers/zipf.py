from anyts.visualizers.zipf import zipf as core_zipf, zipf_theory as core_zipf_theory

from ..utils import with_core_messages
from ._labels import with_russian_labels

zipf = with_russian_labels(with_core_messages(core_zipf))
zipf_theory = with_russian_labels(with_core_messages(core_zipf_theory))
