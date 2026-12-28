import re

import pytest

from ruts import CharNgramsExtractor, SentsExtractor, WordsExtractor
from ruts.exceptions import ParameterError, SourceTypeError

wordpunct_tokenize = re.compile(r"\w+|[^\w\s]+").findall


def split_sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


@pytest.fixture(scope="module")
def text():
    return "Тезаурусы - особый класс лексикографических ресурсов, для которых характерны следующие черты: полнота\
        значений словарного состава языка или какого-либо его сегмента; тематический, или идеографический способ\
        упорядочения значений слов. Отличительной особенностью тезаурусов по сравнению с формальными онтологиями\
        является выход в сферу лексических значений, установление связей не только между значениями и выражающими их\
        словами, а также между самими значениями (регистрация различных семантических отношений внутри словаря)."


class TestSentsExtractor:
    def test_init_value_error(self):
        with pytest.raises(ValueError):
            SentsExtractor(min_len=10, max_len=5)

    def test_extract(self, text):
        se = SentsExtractor()
        assert len(tuple(se.extract(text))) == 2

    def test_extract_type_error(self, text):
        tokenizers = [666, ["a", "b"], {"a": "b"}, lambda text: 42]
        for tokenizer in tokenizers:
            with pytest.raises(SourceTypeError):
                se = SentsExtractor(tokenizer=tokenizer)  # type: ignore
                se.extract(text)

    def test_tokenizer_errors_propagate(self, text):
        def failing(text):
            raise KeyError("своя ошибка токенизатора")

        with pytest.raises(KeyError):
            SentsExtractor(tokenizer=failing).extract(text)

    def test_extract_drops_empty(self):
        se = SentsExtractor(tokenizer=re.compile(r"[.]"))
        assert se.extract("Кот спит. Пёс лает.") == ("Кот спит", "Пёс лает")
        assert se.extract("...") == ()
        assert SentsExtractor(tokenizer=re.compile(r"\n")).extract("Кот.\n\n\nПёс.") == (
            "Кот.",
            "Пёс.",
        )

    def test_extract_blank_lines(self):
        """Заголовок, абзац и пункт списка без точки - отдельные предложения"""
        text = "Что нового\n\nБыстрый импорт. Меньше ошибок\n\n- первый пункт\n- второй пункт"
        assert SentsExtractor().extract(text) == (
            "Что нового",
            "Быстрый импорт.",
            "Меньше ошибок",
            "- первый пункт",
            "- второй пункт",
        )

    def test_extract_closing_dash(self):
        """Закрывающее тире реплики в конце строки - не предложение без слов"""
        assert SentsExtractor().extract("Кто там? —\nНикого.") == ("Кто там?", "—\nНикого.")

    @pytest.mark.parametrize(
        "tokenizer, expected",
        [(None, 2), (re.compile(r"[;.]"), 3), (split_sentences, 2)],
    )
    def test_extract_tokenizer(self, text, tokenizer, expected):
        se = SentsExtractor(tokenizer=tokenizer)
        assert len(tuple(se.extract(text))) == expected

    @pytest.mark.parametrize(
        "min_len, expected",
        [(400, 0), (250, 1)],
    )
    def test_extract_min_len(self, text, min_len, expected):
        se = SentsExtractor(min_len=min_len)
        assert len(tuple(se.extract(text))) == expected

    @pytest.mark.parametrize(
        "max_len, expected",
        [(250, 1), (100, 0)],
    )
    def test_extract_max_len(self, text, max_len, expected):
        se = SentsExtractor(max_len=max_len)
        assert len(tuple(se.extract(text))) == expected


class TestWordsExtractor:
    def test_init_value_error_1(self):
        with pytest.raises(ValueError):
            WordsExtractor(ngram_range=(2, 1))
        for ngram_range in ((0, 1), (-1, 1)):
            with pytest.raises(ParameterError):
                WordsExtractor(ngram_range=ngram_range)

    def test_init_value_error_2(self):
        with pytest.raises(ValueError):
            WordsExtractor(min_len=10, max_len=5)

    def test_extract(self, text):
        we = WordsExtractor()
        assert len(we.extract(text)) == 61

    @pytest.mark.parametrize("tokenizer", [666, ["a", "b"], {"a": "b"}])
    def test_extract_type_error(self, text, tokenizer):
        tokenizers = [666, ["a", "b"], {"a": "b"}]
        for tokenizer in tokenizers:
            with pytest.raises(TypeError):
                we = WordsExtractor(tokenizer=tokenizer)
                we.extract(text)

    @pytest.mark.parametrize(
        "tokenizer, expected",
        [
            (None, 61),
            (re.compile(r"[^\w]+"), 62),
            (wordpunct_tokenize, 62),
        ],
    )
    def test_extract_tokenizer(self, text, tokenizer, expected):
        we = WordsExtractor(tokenizer=tokenizer)
        assert len(we.extract(text)) == expected

    def test_extract_stopwords_after_lowercase(self):
        we = WordsExtractor(stopwords=["не", "а"], lowercase=True)
        text = "Не имей сто рублей, а имей сто друзей. А не так."
        assert we.extract(text) == ("имей", "сто", "рублей", "имей", "сто", "друзей", "так")

    @pytest.mark.parametrize(
        ("token", "is_number"),
        [
            ("100", True),
            ("2020-2021", True),
            ("5.5", True),
            ("1,5", True),
            ("3-й", True),
            ("90-х", True),
            ("10-ГО", True),
            ("слово", False),
            ("какого-либо", False),
            ("1 250 000", True),
            ("1\u00a0000", True),
            ("12:30", True),
        ],
    )
    def test_extract_filter_nums_tokens(self, token, is_number):
        we = WordsExtractor(filter_nums=True)
        expected = ("слово", "слово") if is_number else ("слово", token, "слово")
        assert we.extract(f"слово {token} слово") == expected

    def test_extract_filter_nums_particle(self):
        """Частица через дефис - отдельный токен, число перед ней отбрасывается"""
        assert WordsExtractor(filter_nums=True).extract("слово 3-мя-то слово") == (
            "слово",
            "то",
            "слово",
        )

    def test_extract_dialogue_dashes(self):
        we = WordsExtractor(lowercase=True)
        text = "-Нет -сказал он—и замолчал. Смеяться—говорил Г—в- не над чем."
        assert we.extract(text) == (
            "нет", "сказал", "он", "и", "замолчал", "смеяться", "говорил", "г", "в", "не", "над", "чем",
        )  # fmt: skip

    def test_extract_filter_multichar_punct(self):
        text = "Что?! Да!!! Нет... Слово -- слово … № 5 – да „так“ ‘вот’"
        expected = ("Что", "Да", "Нет", "Слово", "слово", "5", "да", "так", "вот")
        assert WordsExtractor().extract(text) == expected

    def test_extract_filter_punct(self, text):
        we = WordsExtractor(filter_punct=False)
        assert len(we.extract(text)) == 72

    def test_extract_filter_nums(self, text):
        we = WordsExtractor(filter_nums=True)
        assert len(we.extract(text + " 33.5 + 99")) == 61

    def test_extract_use_lexemes(self, text):
        we = WordsExtractor(use_lexemes=True)
        assert len({"онтология", "значение", "связь"}.intersection(set(we.extract(text)))) == 3

    @pytest.mark.parametrize(
        "stopwords, expected",
        [
            (["и", "а", "с", "в"], 57),
            ({"и", "а", "с", "в"}, 57),
        ],
    )
    def test_extract_stopwords(self, text, stopwords, expected):
        we = WordsExtractor(stopwords=stopwords)
        assert len(we.extract(text)) == expected

    @pytest.mark.parametrize(
        "min_len, expected",
        [(6, 41), (3, 54)],
    )
    def test_extract_min_len(self, text, min_len, expected):
        we = WordsExtractor(min_len=min_len)
        assert len(we.extract(text)) == expected

    @pytest.mark.parametrize(
        "max_len, expected",
        [(6, 26), (3, 11)],
    )
    def test_extract_max_len(self, text, max_len, expected):
        we = WordsExtractor(max_len=max_len)
        assert len(we.extract(text)) == expected

    def test_extract_ngram_range(self, text):
        we = WordsExtractor(ngram_range=(1, 3))
        assert len(we.extract(text)) == 180
        assert "формальными_онтологиями_является" in we.words

    def test_get_most_common_value_error(self):
        with pytest.raises(ValueError):
            we = WordsExtractor()
            we.get_most_common(top_n=0)

    def test_get_most_common(self, text):
        we = WordsExtractor()
        we.extract(text)
        assert we.get_most_common(top_n=1) == [("значений", 3)]


class WhitespaceExtractor(WordsExtractor):
    def tokenize(self, text):
        return text.split()


def test_lexemes_of_own_words():
    """Слова своего tokenize, которых нет среди слов строки, - по первому разбору"""
    extractor = WhitespaceExtractor(use_lexemes=True)
    assert extractor.extract("Коты спали. Псы ели") == ("кот", "спали", "пёс", "есть")
    with pytest.raises(SourceTypeError):
        extractor.extract(5)


class TestCharNgramsExtractor:
    text = "Кот сидел  на окне,\nа пёс - на полу."

    def test_extract(self):
        ce = CharNgramsExtractor()
        ngrams = ce.extract(self.text)
        assert ngrams[:8] == ("Ко", "от", "т ", " с", "си", "ид", "де", "ел")
        assert len(ngrams) == 34
        assert ce.ngrams == ngrams
        assert CharNgramsExtractor(n=1).extract("кот") == ("к", "о", "т")
        assert CharNgramsExtractor(n=4).extract("кот") == ()
        assert CharNgramsExtractor().extract("") == ()

    def test_lowercase(self):
        ce = CharNgramsExtractor(n=3, lowercase=True)
        assert ce.extract(self.text)[:6] == ("кот", "от ", "т с", " си", "сид", "иде")
        assert ce.get_most_common(top_n=2) == [(" на", 2), ("на ", 2)]

    def test_within_words(self):
        ce = CharNgramsExtractor(n=3, lowercase=True, within_words=True)
        assert ce.extract(self.text) == (
            "кот",
            "сид",
            "иде",
            "дел",
            "окн",
            "кне",
            "пёс",
            "пол",
            "олу",
        )
        assert CharNgramsExtractor(n=4, within_words=True).extract("Кот на окне") == ("окне",)
        ce = CharNgramsExtractor(n=2, within_words=True, tokenizer=re.compile(r"[\s,.-]+"))
        assert ce.extract("Кот - пёс") == ("Ко", "от", "пё", "ёс")
        ce = CharNgramsExtractor(n=2, within_words=True, tokenizer=wordpunct_tokenize)
        assert ce.extract("Кот, пёс") == ("Ко", "от", "пё", "ёс")

    def test_within_words_dialogue_dashes(self):
        ce = CharNgramsExtractor(n=3, within_words=True)
        assert ce.extract("он—над -тот") == ("над", "тот")

    def test_errors(self):
        with pytest.raises(ValueError):
            CharNgramsExtractor(n=0)
        with pytest.raises(ValueError):
            CharNgramsExtractor().get_most_common(top_n=0)
        with pytest.raises(TypeError):
            CharNgramsExtractor(within_words=True, tokenizer=42).extract(self.text)


def test_words_lexemes_in_context():
    """Леммы строки - в контексте предложения: личное «его» - «он», притяжательное - «его»"""
    text = "В 2020 году я увидел его. Его брат ушёл."
    assert WordsExtractor(use_lexemes=True, filter_nums=True).extract(text) == (
        "в",
        "год",
        "я",
        "увидеть",
        "он",
        "его",
        "брат",
        "уйти",
    )
    assert (
        WordsExtractor(use_lexemes=True, tokenizer=re.compile(r"\s+")).extract("его")[0] == "его"
    )
