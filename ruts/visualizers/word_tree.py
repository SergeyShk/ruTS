import anyts.visualizers

from ..utils import with_core_messages, with_stripped_marks

wordtree = with_stripped_marks(with_core_messages(anyts.visualizers.wordtree), "texts", "keyword")
