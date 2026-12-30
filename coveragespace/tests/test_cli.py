# pylint: disable=unused-variable,expression-not-assigned,singleton-comparison

from unittest.mock import Mock, patch

import pytest
import requests
from expecter import expect

from .. import cli


def describe_call():
    @patch("coveragespace.cache.Cache.get", Mock())
    def it_handles_invalid_response():
        expect(cli.call("slug", "metric", 42)) == False

    @patch("coveragespace.cache.Cache.get", Mock(return_value=None))
    @patch("coveragespace.cache.Cache.set", Mock(return_value=None))
    @patch("time.sleep", Mock())
    @patch("requests.put")
    def it_retries_500s(requests_put):
        requests_put.return_value = Mock(status_code=500)

        cli.call("slug", "metric", 42)

        expect(requests_put.call_count) == 3

    @pytest.mark.parametrize(
        "error",
        [
            requests.exceptions.ConnectionError("nodename nor servname provided"),
            requests.exceptions.Timeout("read timed out"),
        ],
    )
    @patch("coveragespace.cache.Cache.get", Mock(return_value=None))
    @patch("requests.put")
    def it_handles_connection_errors(requests_put, error, capsys):
        requests_put.side_effect = error

        expect(cli.call("slug", "metric", 42)) == False

        captured = capsys.readouterr()
        expect(captured.out).contains("Unable to connect")
        expect(captured.err) == ""

    @patch("requests.delete")
    def it_handles_connection_errors_on_reset(requests_delete, capsys):
        requests_delete.side_effect = requests.exceptions.ConnectionError(
            "nodename nor servname provided"
        )

        expect(cli.call("slug", reset=True)) == False

        expect(capsys.readouterr().out).contains("Unable to connect")
