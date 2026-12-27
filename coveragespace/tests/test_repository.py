# pylint: disable=unused-variable,unused-argument,expression-not-assigned,singleton-comparison,redefined-outer-name

import os

import pytest

from ..repository import get_slug


@pytest.fixture
def git_config(tmp_path):
    os.chdir(tmp_path)
    config = tmp_path / ".git" / "config"
    config.parent.mkdir()
    config.write_text(
        """
        [remote "origin"]
            url = https://github.com/owner/project.git
        """
    )
    return config


@pytest.fixture
def unknown_data(tmp_path):
    os.chdir(tmp_path)


def describe_get_slug():
    def it_supports_git(expect, git_config):
        expect(get_slug()) == "owner/project"

    @pytest.mark.parametrize(
        ("url", "slug"),
        [
            ("git@github.com:owner/project.git", "owner/project"),
            ("git@github.com:owner/project", "owner/project"),
            ("https://github.com/owner/project.git/", "owner/project"),
            ("https://github.com/owner.gitlab/project.git", "owner.gitlab/project"),
            ("ssh://git@host:2222/owner/my.gitlab.git", "owner/my.gitlab"),
            ("ssh://git@host:2222/group/owner/project.git", "owner/project"),
        ],
    )
    def it_extracts_the_slug_from_git_remotes(expect, git_config, url, slug):
        git_config.write_text(f'[remote "origin"]\nurl = {url}\n')
        expect(get_slug()) == slug

    def it_handles_missing_remote(expect, git_config):
        git_config.write_text(
            """
            [branch "main"]
	            remote = https://github.com/owner/project.git
            """
        )
        expect(get_slug()) == "owner/project"

    def it_handles_duplicate_options_in_git_config(expect, git_config):
        git_config.write_text(
            """
            [remote "origin"]
                url = https://github.com/owner/project.git
            [branch "main"]
                remote = origin
                merge = refs/heads/main
                vscode-merge-base = abc123
                vscode-merge-base = def456
            """
        )
        expect(get_slug()) == "owner/project"

    def it_raise_an_exception_when_no_match(expect, unknown_data):
        with expect.raises(RuntimeError):
            get_slug()
