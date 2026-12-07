"""Правила публичных сигнатур: опцию можно добавить или передвинуть, не сломав вызов"""

import dataclasses
import importlib
import inspect
import pkgutil

import ruts

# Параметры со значением по умолчанию, которые - данные, а не опции: остаются позиционными
DATA_WITH_DEFAULTS = {"ruts.visualizers.corpus.keyness_plot": {"negative"}}


def _public_callables():
    """Публичные функции, конструкторы и методы модулей пакета по полному имени"""
    for info in pkgutil.walk_packages(ruts.__path__, "ruts."):
        module = importlib.import_module(info.name)
        for name, value in vars(module).items():
            if name.startswith("_") or getattr(value, "__module__", None) != module.__name__:
                continue
            if inspect.isfunction(value):
                yield f"{module.__name__}.{name}", value
            elif inspect.isclass(value) and not (
                issubclass(value, (tuple, BaseException)) or dataclasses.is_dataclass(value)
            ):
                if "__init__" in vars(value):
                    yield f"{module.__name__}.{name}.__init__", value.__init__
                for attr, member in vars(value).items():
                    function = getattr(member, "__func__", member)
                    if not attr.startswith("_") and inspect.isfunction(function):
                        yield f"{module.__name__}.{name}.{attr}", function


def test_options_are_keyword_only():
    """Параметр со значением по умолчанию передается по имени, кроме данных DATA_WITH_DEFAULTS"""
    positional = {}
    for name, function in _public_callables():
        found = {
            parameter.name
            for parameter in inspect.signature(function).parameters.values()
            if parameter.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
            and parameter.default is not inspect.Parameter.empty
        } - DATA_WITH_DEFAULTS.get(name, set())
        if found:
            positional[name] = sorted(found)
    assert positional == {}
