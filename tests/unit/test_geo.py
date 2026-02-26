"""Tests for osint_simple/modules/geo.py"""
import subprocess
import pytest
from unittest.mock import patch, MagicMock, call

from osint_simple.modules.geo import extract_metadata, geolocate_ip
from tests.conftest import IP_API_SUCCESS, IP_API_FAIL


# ---------------------------------------------------------------------------
# extract_metadata
# ---------------------------------------------------------------------------

class TestExtractMetadata:
    def test_prints_metadata_on_success(self, capsys):
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "File Type: JPEG\nCamera: Canon EOS\n"

        with patch('osint_simple.modules.geo.subprocess.run', return_value=mock_proc):
            extract_metadata("/tmp/photo.jpg")

        captured = capsys.readouterr()
        assert "Metadata Report" in captured.out
        assert "JPEG" in captured.out

    def test_logs_error_on_nonzero_returncode(self, capsys):
        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = ""
        mock_proc.stderr = "File not found"

        with patch('osint_simple.modules.geo.subprocess.run', return_value=mock_proc):
            extract_metadata("/tmp/missing.jpg")

        captured = capsys.readouterr()
        assert "File not found" in captured.out or "Error" in captured.out

    def test_handles_exiftool_not_installed(self, capsys):
        with patch('osint_simple.modules.geo.subprocess.run', side_effect=FileNotFoundError):
            extract_metadata("/tmp/photo.jpg")

        captured = capsys.readouterr()
        assert "not installed" in captured.out or "ExifTool" in captured.out

    def test_handles_general_exception(self, capsys):
        with patch('osint_simple.modules.geo.subprocess.run', side_effect=Exception("permission denied")):
            extract_metadata("/tmp/photo.jpg")

        captured = capsys.readouterr()
        assert "Error" in captured.out or "permission denied" in captured.out

    def test_passes_file_path_to_exiftool(self):
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "some output"

        with patch('osint_simple.modules.geo.subprocess.run', return_value=mock_proc) as mock_run:
            extract_metadata("/tmp/document.pdf")
            args = mock_run.call_args[0][0]
            assert "exiftool" in args
            assert "/tmp/document.pdf" in args


# ---------------------------------------------------------------------------
# geolocate_ip
# ---------------------------------------------------------------------------

class TestGeolocateIp:
    def test_prints_geolocation_data_on_success(self, capsys):
        mock_resp = MagicMock()
        mock_resp.json.return_value = IP_API_SUCCESS

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp):
            geolocate_ip("8.8.8.8")

        captured = capsys.readouterr()
        assert "United States" in captured.out
        assert "Mountain View" in captured.out
        assert "Google LLC" in captured.out

    def test_prints_coordinates(self, capsys):
        mock_resp = MagicMock()
        mock_resp.json.return_value = IP_API_SUCCESS

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp):
            geolocate_ip("8.8.8.8")

        captured = capsys.readouterr()
        assert "37.386" in captured.out
        assert "-122.0838" in captured.out

    def test_prints_google_maps_link(self, capsys):
        mock_resp = MagicMock()
        mock_resp.json.return_value = IP_API_SUCCESS

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp):
            geolocate_ip("8.8.8.8")

        captured = capsys.readouterr()
        assert "google.com/maps" in captured.out

    def test_logs_error_on_api_fail_status(self, capsys):
        mock_resp = MagicMock()
        mock_resp.json.return_value = IP_API_FAIL

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp):
            geolocate_ip("192.168.1.1")

        captured = capsys.readouterr()
        assert "private range" in captured.out or "Error" in captured.out

    def test_handles_network_exception(self, capsys):
        with patch('osint_simple.modules.geo.requests.get', side_effect=Exception("connection refused")):
            geolocate_ip("1.2.3.4")

        captured = capsys.readouterr()
        assert "failed" in captured.out.lower() or "Error" in captured.out

    def test_constructs_correct_api_url(self):
        mock_resp = MagicMock()
        mock_resp.json.return_value = IP_API_SUCCESS

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp) as mock_get:
            geolocate_ip("8.8.8.8")
            url = mock_get.call_args[0][0]
            assert "ip-api.com" in url
            assert "8.8.8.8" in url

    def test_handles_malformed_json_response(self, capsys):
        mock_resp = MagicMock()
        mock_resp.json.side_effect = Exception("JSON decode error")

        with patch('osint_simple.modules.geo.requests.get', return_value=mock_resp):
            geolocate_ip("1.2.3.4")

        captured = capsys.readouterr()
        assert "Error" in captured.out or "failed" in captured.out.lower()
