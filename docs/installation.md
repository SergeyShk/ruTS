# Установка

Библиотеку можно установить через `pip` или из репозитория проекта через `git`.

## Зависимости

*   `python` - 3.11 и выше
*   [`anyts`](https://sergeyshk.github.io/anyTS/) - 1.0.0.dev15 и выше в пределах 1.0, независимое от языка ядро, на котором построен ruTS
*   [`rumorph`](https://github.com/SergeyShk/ruMorph) - 0.8 и выше в пределах 0.8, морфологический анализатор
*   [`rusyntax`](https://github.com/SergeyShk/ruSyntax) - 0.3.0.dev6 и выше в пределах 0.3, синтаксический анализатор
*   [`anyseg`](https://github.com/SergeyShk/anySeg) - 0.6.0.dev7 и выше в пределах 0.6, сегментатор на токены и предложения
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
    Только [дереву слов](visualizers/word_tree.md) и [сети коллокаций](visualizers/corpus.md#collocation_network) нужны исполняемые файлы [Graphviz](https://graphviz.org/download/) (`brew install graphviz`, `apt install graphviz`, `conda install graphviz`): пакет `graphviz` из extra `viz` - лишь обертка, без них `render()` и показ графа в Jupyter завершатся ошибкой `ExecutableNotFound`.

`import ruts` не загружает pandas: он подключается при первом обращении к корпусным функциям.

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

2. Перейти в неё:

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
