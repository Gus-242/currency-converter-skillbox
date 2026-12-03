import unittest
from unittest.mock import MagicMock, patch

import requests

import api


class TestFetchRates(unittest.TestCase):
    def _mock_response(self, payload):
        response = MagicMock()
        response.json.return_value = payload
        return response

    def test_fetch_rates_success(self):
        payload = {"success": True, "Valute": {"USD": {"CharCode": "USD", "Value": 90.5, "Nominal": 1}}}
        with patch.object(api.requests, "get", return_value=self._mock_response(payload)):
            data = api.fetch_rates()
        self.assertEqual(data["Valute"]["USD"]["Value"], 90.5)

    def test_fetch_rates_success_without_success_field(self):
        payload = {"Valute": {"USD": {"CharCode": "USD", "Value": 90.5, "Nominal": 1}}}
        with patch.object(api.requests, "get", return_value=self._mock_response(payload)):
            data = api.fetch_rates()
        self.assertIn("Valute", data)

    def test_fetch_rates_http_error(self):
        response = MagicMock()
        response.raise_for_status.side_effect = requests.HTTPError("500")
        with patch.object(api.requests, "get", return_value=response):
            self.assertEqual(api.fetch_rates(), {})

    def test_fetch_rates_connection_error(self):
        with patch.object(api.requests, "get", side_effect=requests.ConnectionError("refused")):
            self.assertEqual(api.fetch_rates(), {})

    def test_fetch_rates_timeout_error(self):
        with patch.object(api.requests, "get", side_effect=requests.Timeout("timed out")):
            self.assertEqual(api.fetch_rates(), {})

    def test_fetch_rates_empty_valute(self):
        payload = {"Valute": {}}
        with patch.object(api.requests, "get", return_value=self._mock_response(payload)):
            data = api.fetch_rates()
        self.assertEqual(data["Valute"], {})

    def test_fetch_rates_malformed_json(self):
        response = MagicMock()
        response.json.side_effect = ValueError("bad json")
        with patch.object(api.requests, "get", return_value=response):
            self.assertEqual(api.fetch_rates(), {})

    def test_fetch_rates_ssl_error(self):
        with patch.object(api.requests, "get", side_effect=requests.exceptions.SSLError("ssl")):
            self.assertEqual(api.fetch_rates(), {})


if __name__ == "__main__":
    unittest.main()
