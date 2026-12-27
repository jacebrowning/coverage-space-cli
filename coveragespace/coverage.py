"""Plugins to extract coverage data from various formats."""

import os
import time
import webbrowser
from abc import ABC, abstractmethod
from typing import cast

import coverage
import log

from .cache import Cache

cache = Cache()


class BasePlugin(ABC):
    """Base class for coverage plugins."""

    @abstractmethod
    def matches(self, cwd):
        """Determine if the current directory contains coverage data.

        :return bool: Indicates that the current directory should be processed.

        """
        raise NotImplementedError

    @abstractmethod
    def get_coverage(self, cwd):
        """Extract the coverage data from the current directory.

        :return float: Percentage of lines covered.

        """
        raise NotImplementedError

    @abstractmethod
    def get_report(self, cwd):
        """Get the path to the coverage report.

        :return str: Path to coverage report or `None` if not available.

        """
        raise NotImplementedError


def get_coverage(cwd=None, *, always=False) -> float:
    """Extract the current coverage data."""
    cwd = cwd or os.getcwd()

    plugin = _find_plugin(cwd, allow_missing=always)
    if plugin is None:
        return 0.0

    percentage = plugin.get_coverage(cwd)
    return round(percentage, 1)


def get_report(cwd=None):
    """Find the coverage report or build it from collected data."""
    cwd = cwd or os.getcwd()

    plugin = _find_plugin(cwd, allow_missing=True)

    return plugin.get_report(cwd) if plugin else None


def launch_report(cwd=None, *, always=False):
    """Open the generated coverage report in a web browser."""
    cwd = cwd or os.getcwd()

    plugin = _find_plugin(cwd, allow_missing=True)

    if plugin:
        report = plugin.get_report(cwd)

        if report and (not _launched_recently(report) or always):
            log.info("Launching report: %s", report)
            webbrowser.open("file://" + report, new=2, autoraise=True)
        elif always:
            log.error("No coverage report found")


def _find_plugin(cwd, allow_missing=False):
    """Find an return a matching coverage plugin."""
    for cls in BasePlugin.__subclasses__():  # pylint: disable=no-member
        plugin = cls()  # type: ignore
        if plugin.matches(cwd):
            return plugin

    msg = f"No coverage data found: {cwd}"
    log.info(msg)

    if allow_missing:
        return None

    raise RuntimeError(msg)


def _launched_recently(path):
    now = time.time()
    then = cache.get(path, default=0)
    elapsed = round(now - then, 1)
    log.info("Report last launched %s seconds ago", elapsed)
    cache.set(path, now)
    return elapsed < 60 * 60  # 1 hour


class CoveragePy(BasePlugin):
    """Coverage extractor for the coverage.py format."""

    def matches(self, cwd):
        return any((".coverage" in os.listdir(cwd), ".coveragerc" in os.listdir(cwd)))

    def get_coverage(self, cwd):
        os.chdir(cwd)

        cov = coverage.Coverage()
        cov.load()

        with open(os.devnull, "w", encoding="utf-8") as ignore:
            total = cov.report(file=ignore)

        return total

    def get_report(self, cwd):
        for root, _, _ in os.walk(cwd):
            path = os.path.join(root, "htmlcov", "index.html")

            if os.path.isfile(path):
                log.info("Found coverage report: %s", path)
                return path

        # Resolve coverage.py's configuration and relative paths in the project.
        previous = os.getcwd()
        try:
            os.chdir(cwd)
            cov = coverage.Coverage()
            directory = cast(str, cov.get_option("html:directory"))
            path = os.path.abspath(os.path.join(directory, "index.html"))
            if os.path.isfile(path):
                return path

            # Older versions of coverage.py can create an empty file on load.
            data_file = cast(str, cov.get_option("run:data_file"))
            if not os.path.isfile(data_file) or not os.path.getsize(data_file):
                return None

            cov.load()
            if not cov.get_data().measured_files():
                return None

            cov.html_report()
            return path if os.path.isfile(path) else None
        except (coverage.CoverageException, OSError, ImportError) as exc:
            log.info("Unable to generate coverage report: %s", exc)
            return None
        finally:
            os.chdir(previous)
