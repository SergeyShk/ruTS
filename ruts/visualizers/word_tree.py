from anyts.visualizers.word_tree import wordtree as core_wordtree

from ..utils import with_core_messages, with_stripped_marks

wordtree = with_stripped_marks(with_core_messages(core_wordtree), "texts", "keyword")
