# Installation

The library can be installed with `pip` or from the project repository with `git`.

## Dependencies

*   `python` - 3.11 or newer
*   [`anyts`](https://sergeyshk.github.io/anyTS/) - 1.1.0.dev6 or newer within 1.1, the language-independent core ruTS is built on
*   [`rumorph`](https://github.com/SergeyShk/ruMorph) - 0.8 or newer within 0.8, the morphological analyzer
*   [`rusyntax`](https://github.com/SergeyShk/ruSyntax) - 0.3 or newer within 0.3, the syntactic parser
*   [`anyseg`](https://github.com/SergeyShk/anySeg) - 0.6 or newer within 0.6, the segmenter into tokens and sentences
*   `scipy`
*   `numpy`
*   `pandas`
*   `matplotlib`, `graphviz` - for the plots, the extra `viz`

## Installing with `pip`

The release version is installed with the dependencies of the statistics, the plots with the extra `viz`:

``` bash
pip install ruts
pip install "ruts[viz]"
```

Without `viz` the statistics, the corpus functions, the highlighting and the `ruts` command work, the report has no plots, and a plot raises `MissingDependencyError`.

!!! warning "Graphviz"
    Only the [word tree](visualizers/word_tree.md) and the [collocation network](visualizers/corpus.md#collocation_network) need the [Graphviz](https://graphviz.org/download/) executables (`brew install graphviz`, `apt install graphviz`, `conda install graphviz`): the `graphviz` package of the extra `viz` is just a wrapper, and without them `render()` and displaying the graph in Jupyter fail with `ExecutableNotFound`. The collocation network uses the layout engine `neato`, which newer Ubuntu ships apart (`apt install libgvplugin-neato-layout8`).

!!! note "Datasets"
    The [datasets](datasets/sovchlit.md) are downloaded by default into the `ruts_data` directory next to the package (`DEFAULT_DATA_DIR` in `ruts.constants`), for an installation from a wheel into `site-packages/ruts_data`, where writing may be forbidden for a system Python. Your own directory is set by the `data_dir` argument of a dataset or by the `RUTS_DATA_DIR` environment variable before the package is imported:

    ``` bash
    export RUTS_DATA_DIR=~/ruts_data
    ```

!!! note "Note"
    A guide to `pip` is on its [website](https://pip.pypa.io/en/stable/).

## Installing with `git`

The latest version is installed from the project repository:

1. Clone the repository:

    ``` bash
    git clone https://github.com/SergeyShk/ruTS.git
    ```

2. Change into it:

    ``` bash
    cd ruTS
    ```

3. Install the library into the current environment:

    ``` bash
    pip install .
    ```

    For development [uv](https://docs.astral.sh/uv/) is more convenient: it creates an isolated environment with all dependencies, including the development tools:

    ``` bash
    uv sync --all-groups --no-group examples
    ```

    The `examples` group with Jupyter is needed only for the [example notebooks](examples.md).

!!! note "Note"
    A guide to `git` is on its [website](https://git-scm.com/).

## Compatibility { #compatibility }

ruTS versions follow [semantic versioning](https://semver.org/) by the rules of the anyTS core ([Versions and compatibility](https://sergeyshk.github.io/anyTS/versions/)). A minor version does not break what the pages of this documentation describe: the names, the parameters and the values of the options, the keys of the statistics, the classes of the exceptions, the JSON records and the CSV columns of the `ruts` command. The numbers of a statistic may shift with a corrected rule or a new version of anyTS, ruMorph, ruSyntax or anySeg - the release notes name such shifts. Names that are not on the pages and the texts of the descriptions are not API. The order and the number of the records of a dataset may change, a record of a text dataset is identified by its `id` field; the default data directory does not change.
