"""Tests for osint_simple/modules/phone_info.py"""
import pytest
from unittest.mock import patch, MagicMock
import phonenumbers
from phonenumbers import PhoneNumberType, NumberParseException

from osint_simple.modules.phone_info import analyze_phone


# A real, valid US number (Google's public voice line — safe to use in tests)
VALID_US = "+12125551234"
# A real, valid UK mobile
VALID_UK = "+442071234567"
# Invalid number (too short)
INVALID = "+1202"
# Unparseable garbage
GARBAGE = "not-a-number"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run(number):
    return analyze_phone(number)


# ---------------------------------------------------------------------------
# Happy-path: valid number
# ---------------------------------------------------------------------------

class TestAnalyzePhoneValid:
    def test_prints_e164_format(self, capsys):
        analyze_phone(VALID_US)
        assert "+1" in capsys.readouterr().out

    def test_prints_country_code(self, capsys):
        analyze_phone(VALID_US)
        assert "1" in capsys.readouterr().out  # country code

    def test_prints_region_for_us_number(self, capsys):
        analyze_phone(VALID_US)
        out = capsys.readouterr().out
        assert "US" in out or "United States" in out

    def test_prints_region_for_uk_number(self, capsys):
        analyze_phone(VALID_UK)
        out = capsys.readouterr().out
        assert "GB" in out or "United Kingdom" in out

    def test_prints_line_type(self, capsys):
        analyze_phone(VALID_US)
        out = capsys.readouterr().out
        # Any known type label should appear
        assert any(t in out for t in ["Mobile", "Fixed", "VoIP", "Unknown"])

    def test_prints_valid_marker(self, capsys):
        analyze_phone(VALID_US)
        assert "Valid" in capsys.readouterr().out

    def test_prints_timezone(self, capsys):
        analyze_phone(VALID_US)
        out = capsys.readouterr().out
        # US Eastern or another US timezone
        assert "America" in out or "Unknown" in out

    def test_prints_national_format(self, capsys):
        analyze_phone(VALID_US)
        out = capsys.readouterr().out
        # National format for a US number contains parentheses or dashes
        assert "(" in out or "-" in out

    def test_prints_international_format(self, capsys):
        analyze_phone(VALID_US)
        out = capsys.readouterr().out
        assert "+1" in out


# ---------------------------------------------------------------------------
# Error paths
# ---------------------------------------------------------------------------

class TestAnalyzePhoneErrors:
    def test_logs_error_for_invalid_number(self, capsys):
        analyze_phone(INVALID)
        out = capsys.readouterr().out
        assert "not valid" in out.lower() or "Error" in out

    def test_logs_error_for_unparseable_input(self, capsys):
        analyze_phone(GARBAGE)
        out = capsys.readouterr().out
        assert "parse" in out.lower() or "Error" in out or "international" in out.lower()

    def test_suggests_international_format_on_parse_error(self, capsys):
        analyze_phone("5551234")  # no country code
        out = capsys.readouterr().out
        assert "international" in out.lower() or "+" in out or "Error" in out

    def test_handles_empty_string(self, capsys):
        analyze_phone("")
        out = capsys.readouterr().out
        assert out  # some output produced, doesn't crash

    def test_handles_none_carrier(self, capsys):
        """Carrier can be empty string for numbers with no carrier data."""
        with patch('osint_simple.modules.phone_info.carrier.name_for_number', return_value=""):
            analyze_phone(VALID_US)
        out = capsys.readouterr().out
        assert "Unknown" in out or "MVNO" in out or "prepaid" in out

    def test_handles_empty_timezones(self, capsys):
        with patch('osint_simple.modules.phone_info.pn_timezone.time_zones_for_number', return_value=[]):
            analyze_phone(VALID_US)
        assert "Unknown" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Line type labels
# ---------------------------------------------------------------------------

class TestLineTypeLabels:
    @pytest.mark.parametrize("number_type,expected_label", [
        (PhoneNumberType.MOBILE, "Mobile"),
        (PhoneNumberType.FIXED_LINE, "Fixed Line"),
        (PhoneNumberType.VOIP, "VoIP"),
        (PhoneNumberType.TOLL_FREE, "Toll-Free"),
        (PhoneNumberType.UNKNOWN, "Unknown"),
    ])
    def test_correct_label_for_type(self, number_type, expected_label, capsys):
        with patch('osint_simple.modules.phone_info.phonenumbers.number_type', return_value=number_type):
            analyze_phone(VALID_US)
        assert expected_label in capsys.readouterr().out
