"""An option can be added or moved without breaking a call"""

from anyts.testing import positional_options

import ruts

# Parameters with a default that are data, not options: they stay positional
DATA = {"ruts.visualizers.corpus.keyness_plot": {"negative"}}


def test_options_are_keyword_only():
    assert positional_options(ruts, data=DATA) == {}
