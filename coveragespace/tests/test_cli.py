# pylint: disable=unused-variable,expression-not-assigned,singleton-comparison

from unittest.mock import Mock, patch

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

    @patch("coveragespace.cache.Cache.get", Mock(return_value=None))
    @patch("requests.put")
    def it_handles_connection_errors(requests_put):
        requests_put.side_effect = requests.exceptions.ConnectionError(
            "[Errno 8] nodename nor servname provided, or not known"
        )

        expect(cli.call("slug", "metric", 42)) == False

    @patch("time.sleep", Mock())
    @patch("requests.delete")
    def it_handles_connection_errors_when_resetting(requests_delete):
        requests_delete.side_effect = requests.exceptions.ConnectionError(
            "[Errno 8] nodename nor servname provided, or not known"
        )

        expect(cli.call("slug", reset=True)) == False
