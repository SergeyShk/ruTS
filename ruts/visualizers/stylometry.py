from anyts.visualizers.stylometry import (
    delta_histogram_plot as core_delta_histogram_plot,
    dendrogram_plot as core_dendrogram_plot,
    mds_plot as core_mds_plot,
    mendenhall_plot as core_mendenhall_plot,
    pca_plot as core_pca_plot,
    rolling_delta_plot as core_rolling_delta_plot,
    zeta_scatter_plot as core_zeta_scatter_plot,
)

from ..utils import with_core_messages
from ._labels import with_russian_labels

dendrogram_plot = with_russian_labels(with_core_messages(core_dendrogram_plot))
pca_plot = with_russian_labels(with_core_messages(core_pca_plot))
mds_plot = with_russian_labels(with_core_messages(core_mds_plot))
mendenhall_plot = with_russian_labels(with_core_messages(core_mendenhall_plot))
rolling_delta_plot = with_russian_labels(with_core_messages(core_rolling_delta_plot))
zeta_scatter_plot = with_russian_labels(with_core_messages(core_zeta_scatter_plot))
delta_histogram_plot = with_russian_labels(with_core_messages(core_delta_histogram_plot))
