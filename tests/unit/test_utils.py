"""Tests for osint_simple/utils.py"""
import subprocess
import sys
import pytest
from unittest.mock import patch, MagicMock

from osint_simple.utils import (
    log_info,
    log_success,
    log_warning,
    log_error,
    check_command,
    install_package,
    print_banner,
)


# ---------------------------------------------------------------------------
# Logging helpers
# ---------------------------------------------------------------------------

class TestLoggingFunctions:
    def test_log_info_prints_info_tag(self, capsys):
        log_info("some message")
        captured = capsys.readouterr()
        assert "INFO" in captured.out
        assert "some message" in captured.out

    def test_log_success_prints_ok_tag(self, capsys):
        log_success("all good")
        captured = capsys.readouterr()
        assert "OK" in captured.out
        assert "all good" in captured.out

    def test_log_warning_prints_warn_tag(self, capsys):
        log_warning("watch out")
        captured = capsys.readouterr()
        assert "WARN" in captured.out
        assert "watch out" in captured.out

    def test_log_error_prints_err_tag(self, capsys):
        log_error("something broke")
        captured = capsys.readouterr()
        assert "ERR" in captured.out
        assert "something broke" in captured.out

    def test_log_functions_accept_empty_string(self, capsys):
        log_info("")
        log_success("")
        log_warning("")
        log_error("")
        captured = capsys.readouterr()
        # Should not raise — output just has the tags
        assert "INFO" in captured.out


# ---------------------------------------------------------------------------
# check_command
# ---------------------------------------------------------------------------

class TestCheckCommand:
    def test_returns_true_for_existing_command(self):
        with patch('osint_simple.utils.shutil.which', return_value='/usr/bin/python3'):
            assert check_command("python3") is True

    def test_returns_false_for_missing_command(self):
        with patch('osint_simple.utils.shutil.which', return_value=None):
            assert check_command("nonexistent-cmd-xyz") is False

    def test_passes_command_name_to_which(self):
        with patch('osint_simple.utils.shutil.which', return_value=None) as mock_which:
            check_command("mycommand")
            mock_which.assert_called_once_with("mycommand")


# ---------------------------------------------------------------------------
# install_package
# ---------------------------------------------------------------------------

class TestInstallPackage:
    def test_returns_true_on_successful_install(self, capsys):
        with patch('osint_simple.utils.subprocess.check_call'):
            result = install_package("requests")
        assert result is True

    def test_returns_false_on_install_failure(self, capsys):
        with patch('osint_simple.utils.subprocess.check_call',
                   side_effect=subprocess.CalledProcessError(1, 'pip')):
            result = install_package("bad-package")
        assert result is False

    def test_logs_success_message(self, capsys):
        with patch('osint_simple.utils.subprocess.check_call'):
            install_package("requests")
        captured = capsys.readouterr()
        assert "Successfully installed" in captured.out or "requests" in captured.out

    def test_logs_failure_message(self, capsys):
        with patch('osint_simple.utils.subprocess.check_call',
                   side_effect=subprocess.CalledProcessError(1, 'pip')):
            install_package("bad-package")
        captured = capsys.readouterr()
        assert "Failed" in captured.out or "bad-package" in captured.out

    def test_upgrade_flag_appends_argument(self):
        with patch('osint_simple.utils.subprocess.check_call') as mock_call:
            install_package("requests", upgrade=True)
            cmd = mock_call.call_args[0][0]
            assert "--upgrade" in cmd

    def test_no_upgrade_flag_by_default(self):
        with patch('osint_simple.utils.subprocess.check_call') as mock_call:
            install_package("requests")
            cmd = mock_call.call_args[0][0]
            assert "--upgrade" not in cmd

    def test_uses_current_python_executable(self):
        with patch('osint_simple.utils.subprocess.check_call') as mock_call:
            install_package("requests")
            cmd = mock_call.call_args[0][0]
            assert cmd[0] == sys.executable

    def test_includes_pip_module_flag(self):
        with patch('osint_simple.utils.subprocess.check_call') as mock_call:
            install_package("requests")
            cmd = mock_call.call_args[0][0]
            assert "-m" in cmd
            assert "pip" in cmd


# ---------------------------------------------------------------------------
# print_banner
# ---------------------------------------------------------------------------

class TestPrintBanner:
    def test_prints_something(self, capsys):
        print_banner()
        captured = capsys.readouterr()
        assert len(captured.out) > 0

    def test_banner_contains_project_name(self, capsys):
        print_banner()
        captured = capsys.readouterr()
        # The banner ASCII art spells out OSINT Simple
        assert "OSINT" in captured.out or "Unified OSINT" in captured.out
