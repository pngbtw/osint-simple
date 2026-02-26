"""Tests for osint_simple/modules/telegram.py"""
import os
import subprocess
import pytest
from unittest.mock import patch, MagicMock, mock_open


class TestSetupConfig:
    """Tests for telegram.setup_config()"""

    def test_does_nothing_if_env_file_exists(self, tmp_path):
        from osint_simple.modules.telegram import setup_config

        env_path = str(tmp_path / ".env")
        # Create the file so exists() returns True
        with open(env_path, "w") as f:
            f.write("API_ID=123\n")

        with patch('osint_simple.modules.telegram.ENV_FILE', env_path), \
             patch('builtins.input') as mock_input:
            setup_config()
            mock_input.assert_not_called()

    def test_prompts_user_when_env_missing(self, tmp_path):
        from osint_simple.modules.telegram import setup_config

        env_path = str(tmp_path / ".env")

        with patch('osint_simple.modules.telegram.ENV_FILE', env_path), \
             patch('builtins.input', side_effect=["12345", "+1234567890"]), \
             patch('getpass.getpass', return_value="myhash"):
            setup_config()
            # Should not raise — the function completes

    def test_writes_credentials_to_env_file(self, tmp_path):
        from osint_simple.modules.telegram import setup_config

        env_path = str(tmp_path / ".env")

        with patch('osint_simple.modules.telegram.ENV_FILE', env_path), \
             patch('builtins.input', side_effect=["99999", "+9876543210"]), \
             patch('getpass.getpass', return_value="secrethash"):
            setup_config()

        with open(env_path) as f:
            content = f.read()

        assert "API_ID=99999" in content
        assert "API_HASH=secrethash" in content
        assert "PHONE_NUMBER=+9876543210" in content

    def test_logs_error_when_credentials_missing(self, tmp_path, capsys):
        from osint_simple.modules.telegram import setup_config

        env_path = str(tmp_path / ".env")

        # Empty inputs
        with patch('osint_simple.modules.telegram.ENV_FILE', env_path), \
             patch('builtins.input', side_effect=["", ""]), \
             patch('getpass.getpass', return_value=""):
            setup_config()

        captured = capsys.readouterr()
        assert "Missing" in captured.out or "ERR" in captured.out

    def test_handles_file_write_exception(self, tmp_path, capsys):
        from osint_simple.modules.telegram import setup_config

        env_path = str(tmp_path / ".env")

        with patch('osint_simple.modules.telegram.ENV_FILE', env_path), \
             patch('builtins.input', side_effect=["123", "+1234"]), \
             patch('getpass.getpass', return_value="hash"), \
             patch('builtins.open', side_effect=PermissionError("No write access")):
            setup_config()

        captured = capsys.readouterr()
        assert "Failed" in captured.out or "Error" in captured.out or "ERR" in captured.out


class TestCheckPhone:
    """Tests for telegram.check_phone()"""

    def test_calls_subprocess_with_phone_number(self):
        from osint_simple.modules.telegram import check_phone

        mock_proc = MagicMock()
        mock_proc.returncode = 0

        with patch('osint_simple.modules.telegram.setup_config'), \
             patch('osint_simple.modules.telegram.subprocess.run', return_value=mock_proc) as mock_run:
            check_phone("+1234567890")

        args = mock_run.call_args[0][0]
        assert "+1234567890" in args

    def test_logs_error_on_nonzero_returncode(self, capsys):
        from osint_simple.modules.telegram import check_phone

        mock_proc = MagicMock()
        mock_proc.returncode = 1

        with patch('osint_simple.modules.telegram.setup_config'), \
             patch('osint_simple.modules.telegram.subprocess.run', return_value=mock_proc):
            check_phone("+1234567890")

        captured = capsys.readouterr()
        assert "failed" in captured.out.lower() or "ERR" in captured.out

    def test_handles_execution_exception(self, capsys):
        from osint_simple.modules.telegram import check_phone

        with patch('osint_simple.modules.telegram.setup_config'), \
             patch('osint_simple.modules.telegram.subprocess.run', side_effect=Exception("exec error")):
            check_phone("+1234567890")

        captured = capsys.readouterr()
        assert "Execution failed" in captured.out or "exec error" in captured.out

    def test_always_calls_setup_config_first(self):
        from osint_simple.modules.telegram import check_phone

        mock_proc = MagicMock()
        mock_proc.returncode = 0

        with patch('osint_simple.modules.telegram.setup_config') as mock_setup, \
             patch('osint_simple.modules.telegram.subprocess.run', return_value=mock_proc):
            check_phone("+1234567890")

        mock_setup.assert_called_once()


class TestShowInstructions:
    """Tests for telegram.show_instructions()"""

    def test_calls_setup_config(self):
        from osint_simple.modules.telegram import show_instructions

        with patch('osint_simple.modules.telegram.setup_config') as mock_setup:
            show_instructions()
        mock_setup.assert_called_once()
