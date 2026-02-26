"""Tests for osint_simple/modules/archive.py"""
import pytest
from unittest.mock import patch, MagicMock

from osint_simple.modules.archive import search_history, save_url
from tests.conftest import WAYBACK_CDX_RESPONSE, WAYBACK_CDX_EMPTY


# ---------------------------------------------------------------------------
# search_history
# ---------------------------------------------------------------------------

class TestSearchHistory:
    def test_prints_snapshots_on_success(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = WAYBACK_CDX_RESPONSE

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "2 snapshots" in captured.out
        assert "http://example.com/" in captured.out
        assert "2020-01-01" in captured.out

    def test_generates_archive_view_url(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = WAYBACK_CDX_RESPONSE

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "web.archive.org/web/20200101120000" in captured.out

    def test_prints_no_archives_on_empty_response(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = WAYBACK_CDX_EMPTY

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "No archives found" in captured.out

    def test_handles_truly_empty_json(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = []

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "No archives found" in captured.out

    def test_handles_503_error(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 503

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "503" in captured.out or "unavailable" in captured.out.lower()

    def test_handles_other_http_error(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 404

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "404" in captured.out

    def test_handles_network_exception(self, capsys):
        with patch('osint_simple.modules.archive.requests.get', side_effect=Exception("DNS failure")):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "Failed to connect" in captured.out or "DNS failure" in captured.out

    def test_respects_limit_parameter(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = WAYBACK_CDX_EMPTY

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp) as mock_get:
            search_history("example.com", limit=5)
            call_kwargs = mock_get.call_args
            params = call_kwargs[1].get('params') or call_kwargs[0][1]
            assert params['limit'] == 5

    def test_timestamp_parsing_format(self, capsys):
        # Verify "20210615083000" is rendered as a readable datetime
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            ["timestamp", "original", "statuscode"],
            ["20210615083000", "http://example.com/", "200"],
        ]

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            search_history("example.com")

        captured = capsys.readouterr()
        assert "2021-06-15" in captured.out


# ---------------------------------------------------------------------------
# save_url
# ---------------------------------------------------------------------------

class TestSaveUrl:
    def test_success_on_200(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            save_url("http://example.com")

        captured = capsys.readouterr()
        assert "Archived successfully" in captured.out or "rchived" in captured.out

    def test_forbidden_on_403(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 403

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            save_url("http://example.com")

        captured = capsys.readouterr()
        assert "403" in captured.out or "Forbidden" in captured.out or "blocking" in captured.out

    def test_error_on_other_status(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 500

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp):
            save_url("http://example.com")

        captured = capsys.readouterr()
        assert "500" in captured.out or "Failed" in captured.out

    def test_handles_network_exception(self, capsys):
        with patch('osint_simple.modules.archive.requests.get', side_effect=Exception("timeout")):
            save_url("http://example.com")

        captured = capsys.readouterr()
        assert "Error" in captured.out or "timeout" in captured.out

    def test_constructs_correct_archive_url(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp) as mock_get:
            save_url("http://example.com/test")
            called_url = mock_get.call_args[0][0]
            assert "web.archive.org/save/http://example.com/test" in called_url

    def test_sends_user_agent_header(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        with patch('osint_simple.modules.archive.requests.get', return_value=mock_resp) as mock_get:
            save_url("http://example.com")
            kwargs = mock_get.call_args[1]
            assert 'headers' in kwargs
            assert 'User-Agent' in kwargs['headers']
