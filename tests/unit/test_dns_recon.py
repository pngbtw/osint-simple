"""Tests for osint_simple/modules/dns_recon.py"""
import pytest
from unittest.mock import patch, MagicMock, call
import dns.resolver
import dns.exception

from osint_simple.modules.dns_recon import enumerate_dns, _resolve, _try_zone_transfer


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_answer(records):
    """Return a list of mock DNS answer objects whose str() gives each record."""
    answers = []
    for r in records:
        m = MagicMock()
        m.__str__ = lambda self, val=r: val
        answers.append(m)
    return answers


# ---------------------------------------------------------------------------
# _resolve
# ---------------------------------------------------------------------------

class TestResolve:
    def test_returns_list_of_strings_on_success(self):
        mock_resolver = MagicMock()
        mock_resolver.resolve.return_value = _make_answer(["1.2.3.4"])
        result = _resolve("example.com", "A", mock_resolver)
        assert result == ["1.2.3.4"]

    def test_returns_empty_on_nxdomain(self):
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN
        result = _resolve("nxdomain.example", "A", mock_resolver)
        assert result == []

    def test_returns_empty_on_no_answer(self):
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = dns.resolver.NoAnswer
        result = _resolve("example.com", "AAAA", mock_resolver)
        assert result == []

    def test_returns_timeout_marker_on_timeout(self):
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = dns.exception.Timeout
        result = _resolve("example.com", "MX", mock_resolver)
        assert result == ["(timeout)"]

    def test_returns_error_marker_on_exception(self):
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = Exception("network unreachable")
        result = _resolve("example.com", "TXT", mock_resolver)
        assert len(result) == 1
        assert "error" in result[0]


# ---------------------------------------------------------------------------
# _try_zone_transfer
# ---------------------------------------------------------------------------

class TestTryZoneTransfer:
    def test_returns_empty_when_all_refused(self):
        with patch('osint_simple.modules.dns_recon.dns.zone.from_xfr', side_effect=Exception("REFUSED")):
            with patch('osint_simple.modules.dns_recon.dns.query.xfr'):
                result = _try_zone_transfer("example.com", ["ns1.example.com"])
        assert result == []

    def test_returns_hostnames_on_success(self):
        mock_zone = MagicMock()
        node_a = MagicMock()
        node_a.__str__ = lambda self: "www"
        node_b = MagicMock()
        node_b.__str__ = lambda self: "mail"
        # sorted(z.nodes.keys()) must return real strings
        mock_zone.nodes = {"www": node_a, "mail": node_b, "@": MagicMock()}

        with patch('osint_simple.modules.dns_recon.dns.query.xfr'):
            with patch('osint_simple.modules.dns_recon.dns.zone.from_xfr', return_value=mock_zone):
                result = _try_zone_transfer("example.com", ["ns1.example.com"])

        assert len(result) == 1
        ns, hosts = result[0]
        assert ns == "ns1.example.com"
        # "@" is excluded
        assert not any(h.startswith("@") for h in hosts)


# ---------------------------------------------------------------------------
# enumerate_dns
# ---------------------------------------------------------------------------

class TestEnumerateDns:
    def _patch_resolve(self, data: dict):
        """Return a side_effect function mapping rtype -> records."""
        def _side_effect(domain, rtype, lifetime=None):
            records = data.get(rtype, [])
            if not records:
                raise dns.resolver.NoAnswer
            return _make_answer(records)
        return _side_effect

    def test_prints_a_records(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = self._patch_resolve({"A": ["93.184.216.34"]})
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=[]):
                enumerate_dns("example.com")
        assert "93.184.216.34" in capsys.readouterr().out

    def test_prints_mx_records(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = self._patch_resolve({"MX": ["10 mail.example.com."]})
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=[]):
                enumerate_dns("example.com")
        assert "mail.example.com" in capsys.readouterr().out

    def test_prints_ns_records(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = self._patch_resolve({"NS": ["ns1.example.com."]})
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=[]):
                enumerate_dns("example.com")
        assert "ns1.example.com" in capsys.readouterr().out

    def test_warns_on_no_records(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = dns.resolver.NXDOMAIN
            enumerate_dns("nxdomain.invalid")
        out = capsys.readouterr().out
        assert "No DNS records" in out or "not exist" in out

    def test_skips_zone_transfer_when_no_ns(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            # A records present, no NS
            inst.resolve.side_effect = self._patch_resolve({"A": ["1.2.3.4"]})
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=[]) as mock_xfr:
                enumerate_dns("example.com")
        # Code exits early when no nameservers — zone transfer not attempted
        mock_xfr.assert_not_called()
        assert "No nameservers" in capsys.readouterr().out

    def test_reports_successful_zone_transfer(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = self._patch_resolve({
                "NS": ["ns1.example.com."],
                "A": ["1.2.3.4"],
            })
            transfer_result = [("ns1.example.com", ["www.example.com", "mail.example.com"])]
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=transfer_result):
                enumerate_dns("example.com")
        out = capsys.readouterr().out
        assert "zone transfer" in out.lower() or "Success" in out

    def test_reports_refused_zone_transfer(self, capsys):
        with patch('osint_simple.modules.dns_recon.dns.resolver.Resolver') as MockResolver:
            inst = MockResolver.return_value
            inst.resolve.side_effect = self._patch_resolve({"NS": ["ns1.example.com."]})
            with patch('osint_simple.modules.dns_recon._try_zone_transfer', return_value=[]):
                enumerate_dns("example.com")
        assert "refused" in capsys.readouterr().out.lower()
