---
title: ruTS
emoji: 📈
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
python_version: "3.11"
app_file: app.py
pinned: false
license: mit
short_description: Статистики русского текста и подсветка его фрагментов
---

# ruTS

Демонстрация библиотеки [ruTS](https://github.com/SergeyShk/ruTS): вставьте текст на русском языке и получите
класс удобочитаемости с возрастом читателя, метрики лексического разнообразия, морфологический профиль
по ruMorph и синтаксический по ruSyntax, связность, частотность слов по словарю Ляшевской и Шарова, SEO-метрики стиля, фоностатистики, метр и рифму стиха по словарю ударений Козиева, ключевые слова и коллокации, графики закона Ципфа и длин предложений и подсветку фрагментов,
из которых складываются эти числа: длинные предложения, сложные слова, стоп-слова, пассив, обороты, цепочки
родительных падежей и аллитерации.

Документация библиотеки: <https://sergeyshk.github.io/ruTS/>. Код демонстрации лежит в папке
[`demo`](https://github.com/SergeyShk/ruTS/tree/master/demo) репозитория и обновляется при каждом релизе.

Запуск локально из репозитория - `make demo`, заливка в Space - `make demo-login` и `make demo-upload`.
Без репозитория:

```bash
pip install -r demo/requirements.txt
python demo/app.py
```
