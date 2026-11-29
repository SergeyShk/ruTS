"""
Картинка документации: как ruTS считает статистики текста

Описание:
    Рисует по настоящему выводу пакета конвейер на коротком тексте: предложения и токены
    anySeg, леммы и части речи ruMorph, дерево зависимостей ruSyntax, классы статистик
    на ядре anyTS с одним значением каждого и то, что из них получается
    (docs/img/pipeline.svg и английская версия docs/img/pipeline.en.svg)

Пример использования:
    uv run python scripts/figures.py
"""

from pathlib import Path

from ruts import (
    BasicStats,
    CohesionStats,
    DiversityStats,
    LexicalStats,
    MorphStats,
    PhonStats,
    ReadabilityStats,
    StyleStats,
    SyntaxStats,
    parse_document,
)

ROOT = Path(__file__).parents[1]
IMG = ROOT / "docs" / "img"
EXAMPLE = "Кошка спала на тёплом крыльце. Утром кошку разбудил дождь."
FONT = "PT Sans, Source Sans Pro, Arial, sans-serif"
INK, DARK, LIGHT, MUTED, SOFT = "#263238", "#1976d2", "#64b5f6", "#78909c", "#e3f2fd"
WIDTH = 900
# Прибавка высоты дуги дерева на каждое слово между вершиной и зависимым
ARC_STEP = 30

TEXTS = {
    "ru": {
        "steps": (
            "1. Текст - строка или документ anySeg",
            "2. anySeg делит текст на предложения и токены",
            "3. ruMorph ставит лемму, часть речи и признаки в контексте предложения",
            "4. ruSyntax строит дерево зависимостей - только для синтаксиса и его слоев подсветки",
            "5. Классы статистик на ядре anyTS с русским слоем: слоги и ударения, словари, правила",
            "6. Результат",
        ),
        "sentence": "предложение {n}",
        "pos": {
            "NOUN": "сущ.", "VERB": "глаг.", "ADP": "предлог", "ADJ": "прил.", "PRON": "мест.",
            "PUNCT": "знак", "ADV": "нареч.",
        },
        "rel": {
            "nsubj": "подлежащее", "obj": "дополнение", "obl": "обстоятельство",
            "obl:tmod": "обстоятельство", "amod": "определение", "case": "предлог",
            "punct": "знак", "root": "корень",
        },
        "stats": (
            ("BasicStats", "слов", "n_words"),
            ("ReadabilityStats", "индекс Флеша", "flesch_reading_easy"),
            ("DiversityStats", "TTR", "ttr"),
            ("MorphStats", "доля сущ.", "noun_share"),
            ("SyntaxStats", "глубина дерева", "tree_depth"),
            ("CohesionStats", "повтор сущ.", "noun_overlap_adjacent"),
            ("LexicalStats", "в топ-1000", "p_top1000"),
            ("StyleStats", "водность, %", "water"),
            ("PhonStats", "доля гласных", "p_vowels"),
        ),
        "outputs": (
            "get_stats(), describe()",
            "by_parts(): по частям текста",
            "ruts stats и ruts report",
            "подсветка и графики",
        ),
    },
    "en": {
        "steps": (
            "1. Text - a string or an anySeg document",
            "2. anySeg splits the text into sentences and tokens",
            "3. ruMorph gives the lemma, part of speech and features in the context of the sentence",
            "4. ruSyntax builds the dependency tree - only for the syntax and its highlighting layers",
            "5. Classes of statistics on the anyTS core with the Russian layer: "
            "syllables and stress, dictionaries, rules",
            "6. Result",
        ),
        "sentence": "sentence {n}",
        "pos": {
            "NOUN": "noun", "VERB": "verb", "ADP": "prep.", "ADJ": "adj.", "PRON": "pron.",
            "PUNCT": "punct.", "ADV": "adv.",
        },
        "rel": {
            "nsubj": "subject", "obj": "object", "obl": "adverbial", "obl:tmod": "adverbial",
            "amod": "modifier", "case": "preposition", "punct": "punct.", "root": "root",
        },
        "stats": (
            ("BasicStats", "words", "n_words"),
            ("ReadabilityStats", "Flesch ease", "flesch_reading_easy"),
            ("DiversityStats", "TTR", "ttr"),
            ("MorphStats", "noun share", "noun_share"),
            ("SyntaxStats", "tree depth", "tree_depth"),
            ("CohesionStats", "noun overlap", "noun_overlap_adjacent"),
            ("LexicalStats", "in top 1000", "p_top1000"),
            ("StyleStats", "water, %", "water"),
            ("PhonStats", "vowel share", "p_vowels"),
        ),
        "outputs": (
            "get_stats(), describe()",
            "by_parts(): per part of the text",
            "ruts stats and ruts report",
            "highlighting and plots",
        ),
    },
}  # fmt: skip


def width(value: str, size: float) -> float:
    return len(value) * size * 0.56 + 6


def text(
    x: float,
    y: float,
    value: str,
    size: float = 16,
    color: str = INK,
    bold: bool = False,
    anchor: str = "middle",
) -> str:
    weight = ' font-weight="bold"' if bold else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}"{weight} '
        f'text-anchor="{anchor}">{value}</text>'
    )


def arrow(x: float, y: float, size: float = 6, color: str = LIGHT) -> str:
    return (
        f'<path d="M{x - size:.1f} {y - 1.6 * size:.1f}L{x + size:.1f} {y - 1.6 * size:.1f}'
        f'L{x:.1f} {y:.1f}Z" fill="{color}"/>'
    )


def box(x: float, y: float, w: float, h: float, fill: str = SOFT, stroke: str = DARK) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1.5"/>'
    )


def values() -> dict[str, float]:
    """Одно значение каждого класса на тексте примера"""
    found: dict[str, float] = {
        "n_words": BasicStats(EXAMPLE).n_words,
        "flesch_reading_easy": ReadabilityStats(EXAMPLE).flesch_reading_easy,
        "ttr": DiversityStats(EXAMPLE).ttr,
        "tree_depth": SyntaxStats(EXAMPLE).tree_depth,
        "noun_overlap_adjacent": CohesionStats(EXAMPLE).noun_overlap_adjacent,
        "p_top1000": LexicalStats(EXAMPLE).p_top1000,
        "water": StyleStats(EXAMPLE).water,
        "p_vowels": PhonStats(EXAMPLE).p_vowels,
    }
    morph = MorphStats(EXAMPLE)
    found["noun_share"] = morph.pos.count("NOUN") / len(morph.pos)
    return found


def number(value: float) -> str:
    return str(value) if isinstance(value, int) else f"{value:.2f}".rstrip("0").rstrip(".")


def layout(words: list[dict], lang: str, x0: float) -> list[float]:
    """Центры слов в строке: ширина - по слову и его подписи"""
    xs, x = [], x0
    for w in words:
        wd = max(
            width(w["form"], 17),
            width(w["lemma"], 12),
            width(TEXTS[lang]["pos"].get(w["upos"], ""), 12),
        )
        xs.append(x + wd / 2)
        x += wd + 18
    return xs


def draw(lang: str, words: list[dict], found: dict[str, float]) -> None:
    t = TEXTS[lang]
    steps = t["steps"]
    body = [
        text(20, 30, steps[0], 15, DARK, True, "start"),
        text(20, 58, EXAMPLE, 19, INK, False, "start"),
    ]
    xs = layout(words, lang, 24)
    # Предложения anySeg - скобкой под токенами
    body.append(text(20, 96, steps[1], 15, DARK, True, "start"))
    for w, x in zip(words, xs, strict=True):
        bw = width(w["form"], 17) + 8
        body.append(box(x - bw / 2, 106, bw, 28, "white", LIGHT))
        body.append(text(x, 126, w["form"], 17))
    for n in sorted({w["sentence"] for w in words}):
        group = [x for w, x in zip(words, xs, strict=True) if w["sentence"] == n]
        left, right = group[0] - 24, group[-1] + 16
        body.append(
            f'<path d="M{left:.1f} 142L{left:.1f} 148L{right:.1f} 148L{right:.1f} 142" '
            f'fill="none" stroke="{MUTED}" stroke-width="1.5"/>'
        )
        body.append(text((left + right) / 2, 164, t["sentence"].format(n=n + 1), 12, MUTED))
    # Разбор ruMorph под словами
    body.append(text(20, 198, steps[2], 15, DARK, True, "start"))
    for w, x in zip(words, xs, strict=True):
        body.append(text(x, 224, w["form"], 17))
        body.append(text(x, 242, w["lemma"], 12, MUTED))
        body.append(text(x, 257, t["pos"].get(w["upos"], w["upos"]), 12, DARK))
    # Дуги ruSyntax от вершины к зависимому
    body.append(text(20, 292, steps[3], 15, DARK, True, "start"))
    spans = [abs(w["first"] + w["head"] - 1 - i) for i, w in enumerate(words) if w["head"]]
    base = 312 + 30 + ARC_STEP * max(spans) + 30
    labels = []
    for i, w in enumerate(words):
        if w["head"] == 0:
            top = base - 8 - (30 + ARC_STEP * max(spans))
            body.append(
                f'<path d="M{xs[i]:.1f} {top:.1f}L{xs[i]:.1f} {base - 18}" stroke="{DARK}" '
                f'stroke-width="2"/>'
            )
            body.append(arrow(xs[i], base - 8, 6, DARK))
            labels.append(text(xs[i], top - 6, t["rel"]["root"], 12, DARK, True))
            continue
        h = w["first"] + w["head"] - 1
        x1, x2 = xs[h], xs[i]
        height = 18 + ARC_STEP * abs(h - i)
        cy = base - 8 - height
        body.append(
            f'<path fill="none" stroke="{LIGHT}" stroke-width="2" '
            f'd="M{x1:.1f} {base - 8}C{x1:.1f} {cy:.1f} {x2:.1f} {cy:.1f} {x2:.1f} {base - 16}"/>'
        )
        body.append(arrow(x2, base - 8))
        name = t["rel"].get(w["deprel"], w["deprel"])
        my = cy + 0.25 * height + 4
        labels.append(
            f'<rect x="{(x1 + x2) / 2 - width(name, 11) / 2:.1f}" y="{my - 12:.1f}" '
            f'width="{width(name, 11):.1f}" height="16" rx="4" fill="white"/>'
        )
        labels.append(text((x1 + x2) / 2, my, name, 11, DARK))
    body += labels
    for w, x in zip(words, xs, strict=True):
        body.append(text(x, base + 10, w["form"], 17, INK, True))
    # Классы статистик с одним значением
    y = base + 50
    body.append(text(20, y, steps[4], 15, DARK, True, "start"))
    columns, cw, ch = 3, (WIDTH - 60) / 3, 46
    for k, (cls, label, key) in enumerate(t["stats"]):
        bx, by = 20 + (k % columns) * (cw + 10), y + 14 + (k // columns) * (ch + 10)
        body.append(box(bx, by, cw, ch))
        body.append(text(bx + 12, by + 20, cls, 15, DARK, True, "start"))
        body.append(
            text(bx + 12, by + 38, f"{label}: {number(found[key])}", 13, INK, False, "start")
        )
    y += 14 + 3 * (ch + 10) + 30
    body.append(text(20, y, steps[5], 15, DARK, True, "start"))
    ow = (WIDTH - 70) / 4
    for k, output in enumerate(t["outputs"]):
        bx = 20 + k * (ow + 10)
        body.append(box(bx, y + 14, ow, 36, "white", DARK))
        body.append(text(bx + ow / 2, y + 37, output, 12.5, INK))
    height = y + 64
    suffix = "" if lang == "ru" else ".en"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height:.0f}" '
        f'width="{WIDTH}" height="{height:.0f}" font-family="{FONT}" role="img">\n'
        f'<rect width="{WIDTH}" height="{height:.0f}" rx="12" fill="white"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )
    (IMG / f"pipeline{suffix}.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    document = parse_document(EXAMPLE)
    words, first = [], 0
    for n, sentence in enumerate(document.sentences):
        words.extend(
            {
                "form": word.form,
                "lemma": word.lemma or "",
                "upos": word.upos or "",
                "head": word.head or 0,
                "deprel": word.deprel or "",
                "sentence": n,
                "first": first,
            }
            for word in sentence.words
        )
        first = len(words)
    found = values()
    for lang in TEXTS:
        draw(lang, words, found)


if __name__ == "__main__":
    main()
