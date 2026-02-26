"""Tests for osint_simple/modules/whois_lookup.py"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime

from osint_simple.modules.whois_lookup import lookup_domain, _fmt_date, _fmt_list


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _make_whois(domain_name="EXAMPLE.COM", registrar="ICANN", creation_date=None,
                expiration_date=None, updated_date=None, status="active",
                name_servers=None, name=None, org=None, emails=None,
                country="US", dnssec="unsigned"):
    w = MagicMock()
    w.domain_name = domain_name
    w.registrar = registrar
    w.creation_date = creation_date or datetime(2000, 1, 1)
    w.expiration_date = expiration_date or datetime(2030, 12, 31)
    w.updated_date = updated_date or datetime(2023, 6, 15)
    w.status = status
    w.name_servers = name_servers or ["ns1.example.com", "ns2.example.com"]
    w.name = name
    w.org = org or "Example Org"
    w.emails = emails or "admin@example.com"
    w.country = country
    w.dnssec = dnssec
    return w


# ---------------------------------------------------------------------------
# _fmt_date
# ---------------------------------------------------------------------------

class TestFmtDate:
    def test_formats_datetime(self):
        dt = datetime(2020, 3, 15, 10, 30, 0)
        result = _fmt_date(dt)
        assert "2020-03-15" in result

    def test_formats_list_of_datetimes(self):
        dts = [datetime(2020, 3, 15), datetime(2021, 1, 1)]
        result = _fmt_date(dts)
        assert "2020-03-15" in result

    def test_returns_na_for_none(self):
        assert _fmt_date(None) == "N/A"

    def test_returns_string_for_string_input(self):
        assert _fmt_date("2020-01-01") == "2020-01-01"


# ---------------------------------------------------------------------------
# _fmt_list
# ---------------------------------------------------------------------------

class TestFmtList:
    def test_joins_list(self):
        result = _fmt_list(["ns1.example.com", "ns2.example.com"])
        assert "ns1.example.com" in result
        assert "ns2.example.com" in result

    def test_returns_na_for_none(self):
        assert _fmt_list(None) == "N/A"

    def test_returns_na_for_empty_list(self):
        assert _fmt_list([]) == "N/A"

    def test_returns_string_for_scalar(self):
        assert _fmt_list("ICANN") == "ICANN"


# ---------------------------------------------------------------------------
# lookup_domain — success path
# ---------------------------------------------------------------------------

class TestLookupDomain:
    def test_prints_domain_name(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois()):
            lookup_domain("example.com")
        assert "EXAMPLE.COM" in capsys.readouterr().out

    def test_prints_registrar(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois(registrar="GoDaddy")):
            lookup_domain("example.com")
        assert "GoDaddy" in capsys.readouterr().out

    def test_prints_name_servers(self, capsys):
        ns = ["ns1.godaddy.com", "ns2.godaddy.com"]
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois(name_servers=ns)):
            lookup_domain("example.com")
        assert "ns1.godaddy.com" in capsys.readouterr().out

    def test_prints_org(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois(org="Umbrella Corp")):
            lookup_domain("example.com")
        assert "Umbrella Corp" in capsys.readouterr().out

    def test_prints_creation_date(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois()):
            lookup_domain("example.com")
        assert "2000-01-01" in capsys.readouterr().out

    def test_prints_expiry_date(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=_make_whois()):
            lookup_domain("example.com")
        assert "2030-12-31" in capsys.readouterr().out

    # ---------------------------------------------------------------------------
    # lookup_domain — no data
    # ---------------------------------------------------------------------------

    def test_warns_when_no_domain_name(self, capsys):
        w = _make_whois()
        w.domain_name = None
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=w):
            lookup_domain("unregistered.example")
        assert "No WHOIS" in capsys.readouterr().out or "unregistered" in capsys.readouterr().out.lower()

    def test_warns_when_whois_returns_none(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois', return_value=None):
            lookup_domain("nothing.tld")
        assert capsys.readouterr().out  # some output produced

    # ---------------------------------------------------------------------------
    # lookup_domain — error paths
    # ---------------------------------------------------------------------------

    def test_handles_whois_error(self, capsys):
        import whois
        with patch('osint_simple.modules.whois_lookup.whois.whois',
                   side_effect=whois.WhoisError("no match")):
            lookup_domain("bad.tld")
        out = capsys.readouterr().out
        assert "failed" in out.lower() or "Error" in out

    def test_handles_unexpected_exception(self, capsys):
        with patch('osint_simple.modules.whois_lookup.whois.whois',
                   side_effect=Exception("timeout")):
            lookup_domain("example.com")
        out = capsys.readouterr().out
        assert "Unexpected error" in out or "timeout" in out
