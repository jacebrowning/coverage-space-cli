# pylint: disable=unused-variable,unused-argument,expression-not-assigned,singleton-comparison,redefined-outer-name

import os
import time
from unittest.mock import Mock, patch

import coverage
import pytest

from ..coverage import _launched_recently, cache, get_coverage, get_report


class MockCoverage(Mock):
    @staticmethod
    def report(*args, **kwargs):
        return 42.456


@pytest.fixture
def coveragepy_data(tmpdir):
    cwd = tmpdir.chdir()
    with open("foobar.py", "w", encoding="utf-8") as stream:
        pass
    with open(".coverage", "w", encoding="utf-8") as stream:
        stream.write(
            """
            !coverage.py: This is a private format, don\'t read it directly!
            {"arcs":{"foobar.py": [[-1, 2]]}}
            """
        )


@pytest.fixture
def coveragepy_data_custom(tmpdir):
    cwd = tmpdir.chdir()
    with open("foobar.py", "w", encoding="utf-8") as stream:
        pass
    with open(".coveragerc", "w", encoding="utf-8") as stream:
        stream.write(
            """
            [run]
            data_file = .cache/coverage
            """
        )
    os.makedirs(".cache")
    with open(".cache/coverage", "w", encoding="utf-8") as stream:
        stream.write(
            """
            !coverage.py: This is a private format, don\'t read it directly!
            {"arcs":{"foobar.py": [[-1, 3]]}}
            """
        )


def describe_get_coverage():
    @patch("coverage.Coverage", MockCoverage)
    def it_supports_coveragepy(expect, coveragepy_data):
        expect(get_coverage()) == 42.5

    @patch("coverage.Coverage", MockCoverage)
    def it_supports_coveragepy_with_custom_location(expect, coveragepy_data_custom):
        expect(get_coverage()) == 42.5


def describe_get_report():
    @pytest.fixture
    def project(tmp_path, monkeypatch):
        monkeypatch.delenv("COVERAGE_FILE", raising=False)
        monkeypatch.delenv("COVERAGE_RCFILE", raising=False)
        return tmp_path

    def _save_data(directory, name=".coverage"):
        source = directory / "example.py"
        source.write_text("x = 1\ny = 2\n", encoding="utf-8")
        cov = coverage.Coverage(config_file=False, data_file=str(directory / name))
        cov.get_data().add_lines({str(source): {1}})
        cov.save()

    def it_generates_html_from_coverage_data(project):
        _save_data(project)
        original = os.getcwd()
        index = project / "htmlcov" / "index.html"

        assert get_report(project) == str(index)
        assert os.getcwd() == original
        assert "example.py" in index.read_text(encoding="utf-8")

    def it_honors_configured_paths_and_reuses_the_result(project):
        (project / ".coveragerc").write_text(
            "[run]\ndata_file = metrics\n[html]\ndirectory = reports/web\n",
            encoding="utf-8",
        )
        _save_data(project, "metrics")
        index = project / "reports" / "web" / "index.html"

        assert get_report(project) == str(index)
        assert index.is_file()
        with patch.object(coverage.Coverage, "html_report") as generate:
            assert get_report(project) == str(index)
            generate.assert_not_called()

    def it_prefers_an_existing_nested_report(project):
        _save_data(project)
        index = project / "build" / "htmlcov" / "index.html"
        index.parent.mkdir(parents=True)
        index.touch()
        with patch.object(coverage.Coverage, "html_report") as generate:
            assert get_report(project) == str(index)
            generate.assert_not_called()

    def it_does_not_create_files_for_a_config_without_data(project):
        (project / ".coveragerc").touch()
        assert get_report(project) is None
        assert not (project / ".coverage").exists()
        assert not (project / "htmlcov").exists()

    def it_handles_invalid_data(project):
        (project / ".coverage").write_bytes(b"not coverage data")
        assert get_report(project) is None
        assert not (project / "htmlcov").exists()

    def it_restores_the_working_directory_on_write_error(project):
        _save_data(project)
        original = os.getcwd()
        with patch.object(coverage.Coverage, "html_report", side_effect=OSError):
            assert get_report(project) is None
        assert os.getcwd() == original


def describe_launched_recently():
    def when_never_launched(expect):
        cache.set("mock/path", 0)
        expect(_launched_recently("mock/path")) == False

    def when_just_launched(expect):
        cache.set("mock/path", time.time())
        expect(_launched_recently("mock/path")) == True

    def when_launched_59_minutes_ago(expect):
        cache.set("mock/path", time.time() - 60 * 59)
        expect(_launched_recently("mock/path")) == True

    def when_launched_61_minutes_ago(expect):
        cache.set("mock/path", time.time() - 60 * 61)
        expect(_launched_recently("mock/path")) == False
