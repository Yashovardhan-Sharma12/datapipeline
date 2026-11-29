# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request

from functions import functions_api_client as client

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests


class ApiClientTests(unittest.TestCase):
    def test_loopback_calls_bypass_system_proxy(self):
        with (
            patch.object(client.loopback_opener, "open") as direct,
            patch.object(client.urllib_request, "urlopen") as regular,
        ):
            for host in ("127.0.0.1", "localhost", "[::1]"):
                request = Request(f"http://{host}:8000/query-catalog")
                client.func_api_client_send(request, timeout=3)
                direct.assert_called_with(request, timeout=3)
            regular.assert_not_called()
            request = Request("https://pipeline.example.com/query-catalog")
            client.func_api_client_send(request, timeout=3)
            regular.assert_called_once_with(request, timeout=3)

    def test_runner_connection_error_identifies_service_and_config(self):
        with (
            patch.object(client, "RUNNER_URL", "http://127.0.0.1:9101"),
            patch.object(client, "func_api_client_send", side_effect=URLError("connection refused")),
            self.assertRaises(client.ApiClientError) as error,
        ):
            client.func_api_client_json("runner", "/projects")
        self.assertIn("127.0.0.1:9101", str(error.exception))
        self.assertIn("RUNNER_URL", str(error.exception))
