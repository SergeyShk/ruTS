"""
Сверка текстовых выводов ноутбуков examples/ с закоммиченными

Ноутбуки хранят выводы, а их текст цитирует числа из выводов; после прогона
`pytest --nbmake --overwrite examples` скрипт сравнивает текст каждого вывода (потоки
ячейки вместе, обычный текст и HTML результатов, без адресов объектов) с версией файла
в HEAD и падает, когда сдвинулось число, чтобы текст перечитали. Картинки не сравниваются:
их байты зависят от платформы.

Использование:
    uv run python scripts/check_notebooks.py [NOTEBOOK ...]
"""

import difflib
import re
import subprocess
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
ADDRESS = re.compile(r" at 0x[0-9a-f]+")
TEXTS = ("text/plain", "text/html")


def outputs(notebook: nbformat.NotebookNode) -> list[list[str]]:
    """Текст выводов каждой ячейки кода"""
    cells = []
    for cell in notebook.cells:
        if cell.cell_type != "code":
            continue
        texts, streams = [], {}
        for output in cell.get("outputs", []):
            if output.output_type == "stream":
                streams[output.name] = streams.get(output.name, "") + output.text
            elif output.output_type == "error":
                texts.append(f"{output.ename}: {output.evalue}")
            else:
                data = output.get("data", {})
                texts.extend(ADDRESS.sub("", data[kind]) for kind in TEXTS if kind in data)
        cells.append([*(f"{name}: {text}" for name, text in sorted(streams.items())), *texts])
    return cells


def main() -> int:
    paths = [Path(arg) for arg in sys.argv[1:]] or sorted((ROOT / "examples").glob("*.ipynb"))
    failed = 0
    for path in paths:
        relative = path.resolve().relative_to(ROOT).as_posix()
        committed = subprocess.run(
            ["git", "show", f"HEAD:{relative}"], cwd=ROOT, capture_output=True, encoding="utf-8"
        )
        if committed.returncode:
            print(f"{relative}: не закоммичен")
            continue
        old = outputs(nbformat.reads(committed.stdout, as_version=4))
        new = outputs(nbformat.read(path, as_version=4))
        changed = [index for index, (a, b) in enumerate(zip(old, new, strict=False)) if a != b]
        if len(old) != len(new) or changed:
            failed += 1
            print(f"{relative}: изменились выводы ячеек кода {changed}")
            for index in changed:
                diff = difflib.unified_diff(
                    "\n".join(old[index]).splitlines(),
                    "\n".join(new[index]).splitlines(),
                    f"ячейка {index}, в HEAD",
                    f"ячейка {index}, сейчас",
                    lineterm="",
                )
                print("\n".join(diff))
        else:
            print(f"{relative}: выводы те же")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
