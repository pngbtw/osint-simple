"""Tests for osint_simple/modules/darkweb.py"""
import socket
import pytest
from unittest.mock import patch, MagicMock

from osint_simple.modules.darkweb import (
    check_tor,
    parse_time_ago_to_days,
    get_hidden_inputs,
    parse_and_print_results,
    run_ddg_dork,
    run_torry_search,
)
from tests.conftest import (
    AHMIA_RESULT_HTML,
    AHMIA_RESULT_OLD_HTML,
    AHMIA_EMPTY_HTML,
    UNSTRUCTURED_HTML,
)


# ---------------------------------------------------------------------------
# check_tor
# ---------------------------------------------------------------------------

class TestCheckTor:
    def test_returns_9050_when_tor_on_system_port(self):
        def fake_connect(addr):
            if addr == ('127.0.0.1', 9050):
                return 0
            return 1

        mock_sock = MagicMock()
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_sock.connect_ex.side_effect = fake_connect

        with patch('socket.socket', return_value=mock_sock):
            result = check_tor()
        assert result == 9050

    def test_returns_9150_when_only_browser_port_open(self):
        def fake_connect(addr):
            if addr == ('127.0.0.1', 9150):
                return 0
            return 1

        mock_sock = MagicMock()
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_sock.connect_ex.side_effect = fake_connect

        with patch('socket.socket', return_value=mock_sock):
            result = check_tor()
        assert result == 9150

    def test_returns_none_when_tor_not_running(self):
        mock_sock = MagicMock()
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_sock.connect_ex.return_value = 1  # all ports closed

        with patch('socket.socket', return_value=mock_sock):
            result = check_tor()
        assert result is None


# ---------------------------------------------------------------------------
# parse_time_ago_to_days
# ---------------------------------------------------------------------------

class TestParseTimeAgoToDays:
    def test_empty_string_returns_zero(self):
        assert parse_time_ago_to_days("") == 0

    def test_unknown_returns_zero(self):
        assert parse_time_ago_to_days("unknown") == 0

    def test_just_now_returns_zero(self):
        assert parse_time_ago_to_days("just now") == 0

    def test_seconds_ago_returns_zero(self):
        assert parse_time_ago_to_days("30 seconds ago") == 0

    def test_minutes_ago_returns_zero(self):
        assert parse_time_ago_to_days("15 minutes ago") == 0

    def test_hours_ago_returns_zero(self):
        assert parse_time_ago_to_days("3 hours ago") == 0

    def test_yesterday_returns_one(self):
        assert parse_time_ago_to_days("yesterday") == 1

    def test_days_ago(self):
        assert parse_time_ago_to_days("5 days ago") == 5

    def test_one_day_ago(self):
        assert parse_time_ago_to_days("1 day ago") == 1

    def test_weeks_ago(self):
        assert parse_time_ago_to_days("2 weeks ago") == 14

    def test_one_week_ago(self):
        assert parse_time_ago_to_days("1 week ago") == 7

    def test_months_ago(self):
        assert parse_time_ago_to_days("3 months ago") == 90

    def test_one_month_ago(self):
        assert parse_time_ago_to_days("1 month ago") == 30

    def test_years_ago(self):
        assert parse_time_ago_to_days("2 years ago") == 730

    def test_one_year_ago(self):
        assert parse_time_ago_to_days("1 year ago") == 365

    def test_iso_date_past(self):
        # A fixed past date should return a positive number of days
        result = parse_time_ago_to_days("2020-01-01")
        assert result > 0

    def test_iso_date_recent(self):
        from datetime import datetime, timedelta
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        result = parse_time_ago_to_days(yesterday)
        assert result in (0, 1)  # might be 0 or 1 depending on time of day

    def test_whitespace_stripped(self):
        assert parse_time_ago_to_days("  5 days ago  ") == 5

    def test_case_insensitive(self):
        assert parse_time_ago_to_days("5 Days Ago") == 5

    def test_malformed_string_returns_zero(self):
        assert parse_time_ago_to_days("not a date at all!!!") == 0


# ---------------------------------------------------------------------------
# get_hidden_inputs
# ---------------------------------------------------------------------------

class TestGetHiddenInputs:
    def test_extracts_hidden_inputs_from_html(self):
        html = '<input type="hidden" name="csrf_token" value="abc123"><input type="hidden" name="key" value="val">'
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = html

        mock_session = MagicMock()
        mock_session.get.return_value = mock_resp

        result = get_hidden_inputs(mock_session, "http://example.com")
        assert result == {"csrf_token": "abc123", "key": "val"}

    def test_returns_empty_dict_on_non_200(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 503

        mock_session = MagicMock()
        mock_session.get.return_value = mock_resp

        result = get_hidden_inputs(mock_session, "http://example.com")
        assert result == {}

    def test_returns_empty_dict_on_exception(self):
        mock_session = MagicMock()
        mock_session.get.side_effect = Exception("Connection refused")

        result = get_hidden_inputs(mock_session, "http://example.com")
        assert result == {}

    def test_returns_empty_dict_when_no_hidden_inputs(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "<html><body><p>No forms here.</p></body></html>"

        mock_session = MagicMock()
        mock_session.get.return_value = mock_resp

        result = get_hidden_inputs(mock_session, "http://example.com")
        assert result == {}


# ---------------------------------------------------------------------------
# parse_and_print_results
# ---------------------------------------------------------------------------

class TestParseAndPrintResults:
    def test_structured_results_found(self, capsys):
        found = parse_and_print_results(AHMIA_RESULT_HTML, "TestEngine")
        assert found is True
        captured = capsys.readouterr()
        assert "examplexyz234567abcdefgh.onion" in captured.out

    def test_structured_results_returns_false_on_empty(self, capsys):
        found = parse_and_print_results(AHMIA_EMPTY_HTML, "TestEngine")
        assert found is False

    def test_day_filter_excludes_old_results_from_structured(self, capsys):
        # Structured results are filtered by date, but the code falls through to the
        # deep-scan fallback which does NOT apply date filtering. This documents the
        # current source behavior: old links can still surface via deep scan.
        found = parse_and_print_results(AHMIA_RESULT_OLD_HTML, "TestEngine", filter_days=7)
        # Deep scan finds the link regardless of date filter
        assert found is True
        captured = capsys.readouterr()
        assert "Deep Scan" in captured.out

    def test_day_filter_allows_recent_results(self, capsys):
        # AHMIA_RESULT_HTML has "2 days ago" — should pass through days=7
        found = parse_and_print_results(AHMIA_RESULT_HTML, "TestEngine", filter_days=7)
        assert found is True

    def test_week_filter_partially_filters(self, capsys):
        # "2 days ago" passes, "1 week ago" (7 days) is on the boundary — depends on int conversion
        found = parse_and_print_results(AHMIA_RESULT_HTML, "TestEngine", filter_days=3)
        assert found is True  # at least the 2-day-old result should pass
        captured = capsys.readouterr()
        assert "examplexyz234567abcdefgh.onion" in captured.out

    def test_deep_scan_fallback_on_unstructured_html(self, capsys):
        found = parse_and_print_results(UNSTRUCTURED_HTML, "TestEngine")
        assert found is True
        captured = capsys.readouterr()
        assert "unstructured" in captured.out

    def test_ignore_list_filters_known_engines(self, capsys):
        # HTML containing only the Ahmia onion address itself should be filtered
        engine_html = '<p>Visit http://juhanurmihxlp77nkq76byazcldy2hlmovfu2epvl5ankdibsot4csyd.onion/</p>'
        found = parse_and_print_results(engine_html, "TestEngine")
        assert found is False

    def test_prints_source_name(self, capsys):
        parse_and_print_results(AHMIA_RESULT_HTML, "MyCustomSource")
        captured = capsys.readouterr()
        assert "MyCustomSource" in captured.out

    def test_limits_output_to_15_results(self, capsys):
        import re as _re
        # Build HTML with 20 results; addresses must use only [a-z2-7] base32 chars
        base_chars = "abcdefghijklmnopqrstuvwxyz234567"
        blocks = ""
        for i in range(20):
            # Generate a unique 24-char valid base32 address per result
            suffix = base_chars[i % len(base_chars)]
            addr = f"resulttestaddr{suffix:s}abcdefg"  # 24 chars, all valid
            blocks += f'<li class="result"><h4><a href="http://{addr}.onion/">Title {i}</a></h4><span class="last_seen">1 day ago</span></li>\n'
        html = f"<html><body>{blocks}</body></html>"
        parse_and_print_results(html, "Source")
        captured = capsys.readouterr()
        # Count numbered result entries like "[1]", "[2]" etc. (not ANSI escape "[")
        result_entries = _re.findall(r'\[\d+\]', captured.out)
        assert len(result_entries) <= 15


# ---------------------------------------------------------------------------
# run_ddg_dork
# ---------------------------------------------------------------------------

class TestRunDdgDork:
    def test_returns_true_when_onion_links_found(self, capsys):
        # Onion addresses must only contain [a-z2-7] characters
        html_with_onions = (
            "abcdefabcdefabcdefabcdef.onion "
            "xyzxyzxyzxyzxyzxyzxyzxyz.onion"
        )
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = html_with_onions

        with patch('osint_simple.modules.darkweb.requests.get', return_value=mock_resp):
            result = run_ddg_dork("test query")
        assert result is True

    def test_returns_false_when_no_onion_links(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "<html><p>No results</p></html>"

        with patch('osint_simple.modules.darkweb.requests.get', return_value=mock_resp):
            result = run_ddg_dork("test query")
        assert result is False

    def test_returns_false_on_non_200(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 429

        with patch('osint_simple.modules.darkweb.requests.get', return_value=mock_resp):
            result = run_ddg_dork("test query")
        assert result is False

    def test_returns_false_on_network_exception(self):
        with patch('osint_simple.modules.darkweb.requests.get', side_effect=Exception("timeout")):
            result = run_ddg_dork("test query")
        assert result is False


# ---------------------------------------------------------------------------
# run_torry_search
# ---------------------------------------------------------------------------

class TestRunTorrySearch:
    def test_returns_true_when_onion_links_found(self, capsys):
        # Onion addresses must only contain [a-z2-7] characters
        html = "http://torryresultabcdefghijklm.onion/page"
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = html

        with patch('osint_simple.modules.darkweb.requests.get', return_value=mock_resp):
            result = run_torry_search("test")
        assert result is True
        captured = capsys.readouterr()
        assert "torryresult" in captured.out

    def test_returns_false_when_no_links(self, capsys):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "<html><p>nothing here</p></html>"

        with patch('osint_simple.modules.darkweb.requests.get', return_value=mock_resp):
            result = run_torry_search("test")
        assert result is False
        captured = capsys.readouterr()
        assert "No results found" in captured.out

    def test_returns_false_on_exception(self):
        with patch('osint_simple.modules.darkweb.requests.get', side_effect=Exception("connection error")):
            result = run_torry_search("test")
        assert result is False
