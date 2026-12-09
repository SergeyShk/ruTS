import anyts.visualizers

from ..utils import with_core_messages
from ._labels import with_russian_labels

dendrogram_plot = with_russian_labels(with_core_messages(anyts.visualizers.dendrogram_plot))
pca_plot = with_russian_labels(with_core_messages(anyts.visualizers.pca_plot))
mds_plot = with_russian_labels(with_core_messages(anyts.visualizers.mds_plot))
mendenhall_plot = with_russian_labels(with_core_messages(anyts.visualizers.mendenhall_plot))
rolling_delta_plot = with_russian_labels(with_core_messages(anyts.visualizers.rolling_delta_plot))
zeta_scatter_plot = with_russian_labels(with_core_messages(anyts.visualizers.zeta_scatter_plot))
delta_histogram_plot = with_russian_labels(
    with_core_messages(anyts.visualizers.delta_histogram_plot)
)
