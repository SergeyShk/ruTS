from doctest import UnexpectedException

import pytest
from _pytest.doctest import DoctestItem, MultipleDoctestFailures

from ruts.exceptions import DatasetNotFoundError, MissingDependencyError


def _cannot_run(error: BaseException) -> bool:
    failures = error.failures if isinstance(error, MultipleDoctestFailures) else [error]
    return any(
        isinstance(failure, UnexpectedException)
        and isinstance(failure.exc_info[1], (DatasetNotFoundError, MissingDependencyError))
        for failure in failures
    )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Пример в докстринге, упавший без набора данных или без extra viz, считается пропущенным
    """
    outcome = yield
    report = outcome.get_result()
    if (
        isinstance(item, DoctestItem)
        and call.when == "call"
        and call.excinfo is not None
        and _cannot_run(call.excinfo.value)
    ):
        report.outcome = "skipped"
        report.longrepr = (str(item.path), item.reportinfo()[1], "нет набора данных или extra viz")
