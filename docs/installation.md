# Установка

Библиотеку можно установить через `pip` или из репозитория проекта через `git`.

## Зависимости

*   `python` - 3.11 и выше
*   [`anyts`](https://sergeyshk.github.io/anyTS/) - 1.1.0.dev6 и выше в пределах 1.1, независимое от языка ядро, на котором построен ruTS
*   [`rumorph`](https://github.com/SergeyShk/ruMorph) - 0.8 и выше в пределах 0.8, морфологический анализатор
*   [`rusyntax`](https://github.com/SergeyShk/ruSyntax) - 0.3 и выше в пределах 0.3, синтаксический анализатор
*   [`anyseg`](https://github.com/SergeyShk/anySeg) - 0.6 и выше в пределах 0.6, сегментатор на токены и предложения
*   `scipy`
*   `numpy`
*   `pandas`
*   `matplotlib`, `graphviz` - для графиков, extra `viz`

## Установка с помощью `pip`

Релизная версия ставится с зависимостями статистик, графики - с extra `viz`:

``` bash
pip install ruts
pip install "ruts[viz]"
```

Без `viz` работают статистики, корпусные функции, подсветка и команда `ruts`, отчет выходит без графиков, а график поднимает `MissingDependencyError`.

!!! warning "Graphviz"
    Только [дереву слов](visualizers/word_tree.md) и [сети коллокаций](visualizers/corpus.md#collocation_network) нужны исполняемые файлы [Graphviz](https://graphviz.org/download/) (`brew install graphviz`, `apt install graphviz`, `conda install graphviz`): пакет `graphviz` из extra `viz` - лишь обертка, без них `render()` и показ графа в Jupyter завершатся ошибкой `ExecutableNotFound`. Сеть коллокаций строит раскладка `neato`, которая в новых версиях Ubuntu ставится отдельно (`apt install libgvplugin-neato-layout8`).

!!! note "Наборы данных"
    [Наборы данных](datasets/sovchlit.md) по умолчанию загружаются в директорию `ruts_data` рядом с пакетом (`DEFAULT_DATA_DIR` в `ruts.constants`), при установке из колеса - в `site-packages/ruts_data`, куда у системного Python запись может быть запрещена. Свою директорию задает аргумент `data_dir` набора данных или переменная окружения `RUTS_DATA_DIR` до импорта пакета:

    ``` bash
    export RUTS_DATA_DIR=~/ruts_data
    ```

!!! note "Примечание"
    Руководство по `pip` - на [сайте разработчика](https://pip.pypa.io/en/stable/).

## Установка с помощью `git`

Последняя версия устанавливается из репозитория проекта:

1. Склонировать репозиторий:

    ``` bash
    git clone https://github.com/SergeyShk/ruTS.git
    ```

2. Перейти в директорию репозитория:

    ``` bash
    cd ruTS
    ```

3. Установить библиотеку в текущее окружение:

    ``` bash
    pip install .
    ```

    Для разработки удобнее [uv](https://docs.astral.sh/uv/): он создаст изолированное окружение со всеми зависимостями, включая инструменты разработки:

    ``` bash
    uv sync --all-groups --no-group examples
    ```

    Группа `examples` с Jupyter нужна только для [ноутбуков с примерами](examples.md).

!!! note "Примечание"
    Руководство по `git` - на [сайте разработчика](https://git-scm.com/).

## Совместимость { #compatibility }

Версии ruTS следуют [семантическому версионированию](https://semver.org/lang/ru/) по правилам ядра anyTS ([Versions and compatibility](https://sergeyshk.github.io/anyTS/versions/)). Минорная версия не ломает то, что описано на страницах этой документации: имена, параметры и значения опций, ключи статистик, классы исключений, записи JSON и столбцы CSV команды `ruts`. Числа статистик могут сдвинуться с исправлением правила или с новой версией anyTS, ruMorph, ruSyntax или anySeg - заметки релиза называют такие сдвиги. Имена, которых нет на страницах, и тексты описаний - не API. Порядок и число записей наборов данных могут меняться, запись текстового набора определяет поле `id`; директория данных по умолчанию не меняется.
