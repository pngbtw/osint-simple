"""Tests for osint_simple/manager.py"""
import os
import subprocess
import pytest
from unittest.mock import patch, MagicMock, call


class TestCheckTools:
    """Tests for manager.check_tools()"""

    def test_all_tools_present(self, capsys):
        from osint_simple.manager import check_tools

        with patch('os.path.exists', return_value=True), \
             patch('osint_simple.manager.check_command', return_value=True):
            status = check_tools()

        assert all(status.values())

    def test_all_tools_missing(self, capsys):
        from osint_simple.manager import check_tools

        with patch('os.path.exists', return_value=False), \
             patch('osint_simple.manager.check_command', return_value=False):
            status = check_tools()

        assert not any(status.values())

    def test_exiftool_detected_via_check_command(self, capsys):
        from osint_simple.manager import check_tools

        with patch('os.path.exists', return_value=False), \
             patch('osint_simple.manager.check_command', return_value=True):
            status = check_tools()

        assert status.get("exiftool") is True

    def test_exiftool_missing_when_command_not_found(self, capsys):
        from osint_simple.manager import check_tools

        with patch('os.path.exists', return_value=True), \
             patch('osint_simple.manager.check_command', return_value=False):
            status = check_tools()

        assert status.get("exiftool") is False

    def test_returns_dict_with_expected_keys(self):
        from osint_simple.manager import check_tools, TOOLS

        with patch('os.path.exists', return_value=True), \
             patch('osint_simple.manager.check_command', return_value=True):
            status = check_tools()

        expected_keys = set(TOOLS.keys()) | {"exiftool"}
        assert expected_keys == set(status.keys())

    def test_partial_installation(self):
        from osint_simple.manager import check_tools, TOOLS

        tool_names = list(TOOLS.keys())

        def exists_side_effect(path):
            # Only the first tool exists
            return TOOLS[tool_names[0]]["cmd"] in path

        with patch('os.path.exists', side_effect=exists_side_effect), \
             patch('osint_simple.manager.check_command', return_value=False):
            status = check_tools()

        assert status[tool_names[0]] is True
        assert status[tool_names[1]] is False


class TestEnsureTool:
    """Tests for manager.ensure_tool()"""

    # --- pip-installed tools ---

    def test_returns_true_if_tool_already_present(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=True):
            result = ensure_tool("sherlock")
        assert result is True

    def test_prompts_user_when_tool_missing(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False), \
             patch('builtins.input', return_value='n'):
            result = ensure_tool("sherlock")
        assert result is False

    def test_installs_via_pip_when_user_confirms(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False), \
             patch('builtins.input', return_value='y'), \
             patch('osint_simple.manager.install_package', return_value=True) as mock_install:
            result = ensure_tool("holehe")

        mock_install.assert_called_once()
        assert result is True

    def test_does_not_install_when_user_declines(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False), \
             patch('builtins.input', return_value='n'), \
             patch('osint_simple.manager.install_package') as mock_install:
            result = ensure_tool("holehe")

        mock_install.assert_not_called()
        assert result is False

    def test_empty_input_treated_as_yes(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False), \
             patch('builtins.input', return_value=''), \
             patch('osint_simple.manager.install_package', return_value=True) as mock_install:
            result = ensure_tool("sherlock")

        mock_install.assert_called_once()

    def test_upgrades_typing_extensions_for_maigret(self):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False), \
             patch('builtins.input', return_value='y'), \
             patch('osint_simple.manager.install_package', return_value=True) as mock_install:
            ensure_tool("maigret")

        calls = mock_install.call_args_list
        assert any('typing-extensions' in str(c) for c in calls)

    def test_returns_false_for_unknown_tool(self, capsys):
        from osint_simple.manager import ensure_tool

        with patch('os.path.exists', return_value=False):
            result = ensure_tool("nonexistent-tool")

        assert result is False
        captured = capsys.readouterr()
        assert "Unknown tool" in captured.out or "nknown" in captured.out

    # --- exiftool ---

    def test_exiftool_returns_true_if_already_installed(self):
        from osint_simple.manager import ensure_tool

        with patch('osint_simple.manager.check_command', return_value=True):
            result = ensure_tool("exiftool")
        assert result is True

    def test_exiftool_installs_via_apt_when_user_confirms(self):
        from osint_simple.manager import ensure_tool

        with patch('osint_simple.manager.check_command', return_value=False), \
             patch('builtins.input', return_value='y'), \
             patch('subprocess.check_call') as mock_call:
            result = ensure_tool("exiftool")

        mock_call.assert_called_once()
        assert result is True

    def test_exiftool_returns_false_when_apt_fails(self, capsys):
        from osint_simple.manager import ensure_tool

        with patch('osint_simple.manager.check_command', return_value=False), \
             patch('builtins.input', return_value='y'), \
             patch('subprocess.check_call', side_effect=subprocess.CalledProcessError(1, 'apt-get')):
            result = ensure_tool("exiftool")

        assert result is False

    def test_exiftool_returns_false_when_sudo_missing(self, capsys):
        from osint_simple.manager import ensure_tool

        with patch('osint_simple.manager.check_command', return_value=False), \
             patch('builtins.input', return_value='y'), \
             patch('subprocess.check_call', side_effect=FileNotFoundError):
            result = ensure_tool("exiftool")

        assert result is False

    def test_exiftool_returns_false_when_user_declines(self):
        from osint_simple.manager import ensure_tool

        with patch('osint_simple.manager.check_command', return_value=False), \
             patch('builtins.input', return_value='n'):
            result = ensure_tool("exiftool")

        assert result is False
