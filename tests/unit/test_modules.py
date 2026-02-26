"""Tests for the feature module wrappers:
   usernames.py, social.py, email_check.py, leaks.py, google_intel.py, intel.py
"""
import subprocess
import pytest
from unittest.mock import patch, MagicMock, call


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_proc(stdout_lines=None, returncode=0, stderr=""):
    """Build a mock Popen-like process object."""
    mock_proc = MagicMock()
    mock_proc.returncode = returncode
    mock_proc.stdout = iter(stdout_lines or [])
    mock_proc.stderr = MagicMock()
    mock_proc.stderr.read.return_value = stderr
    mock_proc.wait.return_value = None
    return mock_proc


# ---------------------------------------------------------------------------
# usernames.py — check_usernames (Sherlock)
# ---------------------------------------------------------------------------

class TestCheckUsernames:
    def test_streams_stdout_to_output(self, capsys):
        from osint_simple.modules.usernames import check_usernames

        mock_proc = _make_proc(["[+] Twitter: https://twitter.com/alice\n"])

        with patch('osint_simple.modules.usernames.subprocess.Popen', return_value=mock_proc):
            check_usernames("alice")

        captured = capsys.readouterr()
        assert "Twitter" in captured.out

    def test_logs_error_on_nonzero_returncode(self, capsys):
        from osint_simple.modules.usernames import check_usernames

        mock_proc = _make_proc(returncode=1, stderr="something went wrong")

        with patch('osint_simple.modules.usernames.subprocess.Popen', return_value=mock_proc):
            check_usernames("alice")

        captured = capsys.readouterr()
        assert "something went wrong" in captured.out or "error" in captured.out.lower()

    def test_handles_file_not_found(self, capsys):
        from osint_simple.modules.usernames import check_usernames

        with patch('osint_simple.modules.usernames.subprocess.Popen',
                   side_effect=FileNotFoundError):
            check_usernames("alice")

        captured = capsys.readouterr()
        assert "not found" in captured.out.lower() or "ERR" in captured.out

    def test_passes_username_in_command(self):
        from osint_simple.modules.usernames import check_usernames

        mock_proc = _make_proc()

        with patch('osint_simple.modules.usernames.subprocess.Popen', return_value=mock_proc) as mock_popen:
            check_usernames("bob")
            cmd = mock_popen.call_args[0][0]
            assert "bob" in cmd

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.usernames import check_usernames

        with patch('osint_simple.modules.usernames.subprocess.Popen',
                   side_effect=Exception("exec error")):
            check_usernames("alice")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "exec error" in captured.out


# ---------------------------------------------------------------------------
# social.py — search_username (Maigret)
# ---------------------------------------------------------------------------

class TestSearchUsername:
    def test_prints_found_lines(self, capsys):
        from osint_simple.modules.social import search_username

        mock_proc = _make_proc([
            "Search in progress...\n",
            "Found: https://instagram.com/alice\n",
            "Processing...\n",
        ])

        with patch('osint_simple.modules.social.subprocess.Popen', return_value=mock_proc):
            search_username("alice")

        captured = capsys.readouterr()
        assert "Found" in captured.out

    def test_filters_out_non_found_lines(self, capsys):
        from osint_simple.modules.social import search_username

        mock_proc = _make_proc(["Processing site 1...\n", "Processing site 2...\n"])

        with patch('osint_simple.modules.social.subprocess.Popen', return_value=mock_proc):
            search_username("alice")

        captured = capsys.readouterr()
        # These lines should be filtered (no "Found" or "Search in")
        assert "Processing" not in captured.out

    def test_passes_username_in_command(self):
        from osint_simple.modules.social import search_username

        mock_proc = _make_proc()

        with patch('osint_simple.modules.social.subprocess.Popen', return_value=mock_proc) as mock_popen:
            search_username("charlie")
            cmd = mock_popen.call_args[0][0]
            assert "charlie" in cmd

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.social import search_username

        with patch('osint_simple.modules.social.subprocess.Popen',
                   side_effect=Exception("failed")):
            search_username("alice")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "failed" in captured.out


# ---------------------------------------------------------------------------
# email_check.py — check_email_presence (Holehe)
# ---------------------------------------------------------------------------

class TestCheckEmailPresence:
    def test_streams_holehe_output(self, capsys):
        from osint_simple.modules.email_check import check_email_presence

        mock_proc = _make_proc(["[+] twitter.com\n", "[-] github.com\n"])

        with patch('osint_simple.modules.email_check.subprocess.Popen', return_value=mock_proc):
            check_email_presence("alice@example.com")

        captured = capsys.readouterr()
        assert "twitter.com" in captured.out

    def test_passes_email_in_command(self):
        from osint_simple.modules.email_check import check_email_presence

        mock_proc = _make_proc()

        with patch('osint_simple.modules.email_check.subprocess.Popen', return_value=mock_proc) as mock_popen:
            check_email_presence("test@example.com")
            cmd = mock_popen.call_args[0][0]
            assert "test@example.com" in cmd

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.email_check import check_email_presence

        with patch('osint_simple.modules.email_check.subprocess.Popen',
                   side_effect=Exception("network error")):
            check_email_presence("alice@example.com")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "network error" in captured.out


# ---------------------------------------------------------------------------
# leaks.py — check_leaks (h8mail)
# ---------------------------------------------------------------------------

class TestCheckLeaks:
    def test_streams_h8mail_output(self, capsys):
        from osint_simple.modules.leaks import check_leaks

        mock_proc = _make_proc(["[>] Breach found: Collection #1\n"])

        with patch('osint_simple.modules.leaks.subprocess.Popen', return_value=mock_proc):
            check_leaks("alice@example.com")

        captured = capsys.readouterr()
        assert "Breach" in captured.out

    def test_passes_target_with_flag(self):
        from osint_simple.modules.leaks import check_leaks

        mock_proc = _make_proc()

        with patch('osint_simple.modules.leaks.subprocess.Popen', return_value=mock_proc) as mock_popen:
            check_leaks("target@example.com")
            cmd = mock_popen.call_args[0][0]
            assert "-t" in cmd
            assert "target@example.com" in cmd

    def test_handles_file_not_found(self, capsys):
        from osint_simple.modules.leaks import check_leaks

        with patch('osint_simple.modules.leaks.subprocess.Popen',
                   side_effect=FileNotFoundError):
            check_leaks("alice@example.com")

        captured = capsys.readouterr()
        assert "not found" in captured.out.lower() or "ERR" in captured.out

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.leaks import check_leaks

        with patch('osint_simple.modules.leaks.subprocess.Popen',
                   side_effect=Exception("exec error")):
            check_leaks("alice@example.com")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "exec error" in captured.out


# ---------------------------------------------------------------------------
# google_intel.py — ghunt_login, check_gmail (GHunt)
# ---------------------------------------------------------------------------

class TestGhuntLogin:
    def test_runs_ghunt_login_command(self):
        from osint_simple.modules.google_intel import ghunt_login

        with patch('osint_simple.modules.google_intel.subprocess.run') as mock_run:
            ghunt_login()
            cmd = mock_run.call_args[0][0]
            assert "login" in cmd

    def test_handles_exception(self, capsys):
        from osint_simple.modules.google_intel import ghunt_login

        with patch('osint_simple.modules.google_intel.subprocess.run',
                   side_effect=Exception("not found")):
            ghunt_login()

        captured = capsys.readouterr()
        assert "failed" in captured.out.lower() or "Login failed" in captured.out


class TestCheckGmail:
    def test_streams_output(self, capsys):
        from osint_simple.modules.google_intel import check_gmail

        mock_proc = _make_proc(["Name: Alice\n", "Profile found\n"])

        with patch('osint_simple.modules.google_intel.subprocess.Popen', return_value=mock_proc):
            check_gmail("alice@gmail.com")

        captured = capsys.readouterr()
        assert "Name: Alice" in captured.out

    def test_passes_email_in_command(self):
        from osint_simple.modules.google_intel import check_gmail

        mock_proc = _make_proc()

        with patch('osint_simple.modules.google_intel.subprocess.Popen', return_value=mock_proc) as mock_popen:
            check_gmail("test@gmail.com")
            cmd = mock_popen.call_args[0][0]
            assert "test@gmail.com" in cmd
            assert "email" in cmd

    def test_logs_error_on_nonzero_returncode(self, capsys):
        from osint_simple.modules.google_intel import check_gmail

        mock_proc = _make_proc(returncode=1)

        with patch('osint_simple.modules.google_intel.subprocess.Popen', return_value=mock_proc):
            check_gmail("alice@gmail.com")

        captured = capsys.readouterr()
        assert "error" in captured.out.lower() or "cookies" in captured.out.lower()

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.google_intel import check_gmail

        with patch('osint_simple.modules.google_intel.subprocess.Popen',
                   side_effect=Exception("exec error")):
            check_gmail("alice@gmail.com")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "exec error" in captured.out


# ---------------------------------------------------------------------------
# intel.py — gather_intel (theHarvester)
#
# NOTE: intel.py references TOOLS["theHarvester"] which does NOT exist in
# manager.py — this is a latent bug in the source code that these tests expose.
# Each test patches TOOLS so we can verify subprocess behaviour in isolation.
# ---------------------------------------------------------------------------

_FAKE_TOOLS = {"theHarvester": {"cmd": "/fake/bin/theHarvester"}}


class TestGatherIntel:
    def test_passes_domain_in_command(self):
        from osint_simple.modules.intel import gather_intel

        mock_proc = _make_proc()

        with patch('osint_simple.modules.intel.TOOLS', _FAKE_TOOLS), \
             patch('osint_simple.modules.intel.subprocess.Popen', return_value=mock_proc) as mock_popen:
            gather_intel("example.com")
            cmd = mock_popen.call_args[0][0]
            assert "example.com" in cmd
            assert "-d" in cmd

    def test_passes_limit_in_command(self):
        from osint_simple.modules.intel import gather_intel

        mock_proc = _make_proc()

        with patch('osint_simple.modules.intel.TOOLS', _FAKE_TOOLS), \
             patch('osint_simple.modules.intel.subprocess.Popen', return_value=mock_proc) as mock_popen:
            gather_intel("example.com", limit=25)
            cmd = mock_popen.call_args[0][0]
            assert "-l" in cmd
            assert "25" in cmd

    def test_passes_source_in_command(self):
        from osint_simple.modules.intel import gather_intel

        mock_proc = _make_proc()

        with patch('osint_simple.modules.intel.TOOLS', _FAKE_TOOLS), \
             patch('osint_simple.modules.intel.subprocess.Popen', return_value=mock_proc) as mock_popen:
            gather_intel("example.com", source="google")
            cmd = mock_popen.call_args[0][0]
            assert "-b" in cmd
            assert "google" in cmd

    def test_theharvester_is_registered_in_tools(self):
        """theHarvester is now registered in TOOLS — no KeyError on call."""
        from osint_simple.modules.intel import gather_intel
        from osint_simple.manager import TOOLS
        # Bug is fixed: key now exists
        assert "theHarvester" in TOOLS
        # Calling gather_intel should not raise KeyError; it may log an error
        # if the binary is absent, but should not crash on a missing dict key.
        with patch('osint_simple.modules.intel.subprocess.Popen',
                   side_effect=FileNotFoundError):
            gather_intel("example.com")  # no KeyError raised

    def test_handles_file_not_found(self, capsys):
        from osint_simple.modules.intel import gather_intel

        with patch('osint_simple.modules.intel.TOOLS', _FAKE_TOOLS), \
             patch('osint_simple.modules.intel.subprocess.Popen',
                   side_effect=FileNotFoundError):
            gather_intel("example.com")

        captured = capsys.readouterr()
        assert "not found" in captured.out.lower() or "ERR" in captured.out

    def test_handles_general_exception(self, capsys):
        from osint_simple.modules.intel import gather_intel

        with patch('osint_simple.modules.intel.TOOLS', _FAKE_TOOLS), \
             patch('osint_simple.modules.intel.subprocess.Popen',
                   side_effect=Exception("failed")):
            gather_intel("example.com")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "failed" in captured.out
