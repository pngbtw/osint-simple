"""Tests for osint_simple/main.py — interactive_mode and main()"""
import sys
import pytest
from unittest.mock import patch, MagicMock, call


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _run_interactive(inputs, tools_status=None, extra_patches=None):
    """Run interactive_mode with scripted inputs, exiting at '0'.

    sys.exit is patched to raise SystemExit so the while-loop actually stops.
    extra_patches is a dict of {target: mock_value} applied via patch.
    """
    if tools_status is None:
        tools_status = {
            'maigret': True, 'sherlock': True, 'holehe': True,
            'ghunt': True, 'h8mail': True, 'telegram-checker': True,
            'exiftool': True,
        }
    inputs_with_exit = list(inputs) + ["0"]
    extra_patches = extra_patches or {}

    from osint_simple.main import interactive_mode

    with patch('osint_simple.main.print_banner'), \
         patch('osint_simple.main.check_tools', return_value=tools_status), \
         patch('builtins.input', side_effect=inputs_with_exit), \
         patch('sys.exit', side_effect=SystemExit):
        # Apply any additional patches
        patches = [patch(t, v) for t, v in extra_patches.items()]
        for p in patches:
            p.start()
        try:
            interactive_mode()
        except SystemExit:
            pass
        finally:
            for p in patches:
                p.stop()


# ---------------------------------------------------------------------------
# interactive_mode — menu rendering
# ---------------------------------------------------------------------------

class TestInteractiveModeMenu:
    def test_prints_banner_on_start(self):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner') as mock_banner, \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_banner.assert_called_once()

    def test_calls_check_tools_on_start(self):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}) as mock_check, \
             patch('builtins.input', side_effect=["0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_check.assert_called_once()

    def test_exit_on_choice_zero(self):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', return_value="0"), \
             patch('sys.exit', side_effect=SystemExit) as mock_exit:
            with pytest.raises(SystemExit):
                interactive_mode()
        mock_exit.assert_called_with(0)

    def test_invalid_option_prints_message(self, capsys):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["999", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        captured = capsys.readouterr()
        assert "Invalid option" in captured.out


# ---------------------------------------------------------------------------
# Menu option routing
# ---------------------------------------------------------------------------

class TestMenuRouting:
    def test_choice_1_calls_maigret(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'maigret': True}), \
             patch('osint_simple.main.ensure_tool', return_value=True), \
             patch('builtins.input', side_effect=["1", "testuser", "0"]), \
             patch('osint_simple.main.social.search_username', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("testuser")

    def test_choice_2_calls_sherlock(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'sherlock': True}), \
             patch('osint_simple.main.ensure_tool', return_value=True), \
             patch('builtins.input', side_effect=["2", "testuser", "0"]), \
             patch('osint_simple.main.usernames.check_usernames', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("testuser")

    def test_choice_3_calls_holehe(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'holehe': True}), \
             patch('osint_simple.main.ensure_tool', return_value=True), \
             patch('builtins.input', side_effect=["3", "test@example.com", "0"]), \
             patch('osint_simple.main.email_check.check_email_presence', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("test@example.com")

    def test_choice_5_calls_h8mail(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'h8mail': True}), \
             patch('osint_simple.main.ensure_tool', return_value=True), \
             patch('builtins.input', side_effect=["5", "target@example.com", "0"]), \
             patch('osint_simple.main.leaks.check_leaks', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("target@example.com")

    def test_choice_6_calls_telegram_checker(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'telegram-checker': True}), \
             patch('osint_simple.main.ensure_tool', return_value=True), \
             patch('builtins.input', side_effect=["6", "+1234567890", "0"]), \
             patch('osint_simple.main.telegram.check_phone', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("+1234567890")

    def test_choice_9_calls_geolocate_ip(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["9", "8.8.8.8", "0"]), \
             patch('osint_simple.main.geo.geolocate_ip', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("8.8.8.8")

    def test_choice_7_calls_darkweb_search(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["7", "keyword", "0", "0"]), \
             patch('osint_simple.main.darkweb.search_ahmia', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once()
        assert mock_fn.call_args[0][0] == "keyword"

    def test_choice_10_sub1_calls_archive_search(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["10", "1", "example.com", "0"]), \
             patch('osint_simple.main.archive.search_history', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("example.com")

    def test_choice_10_sub2_calls_save_url(self):
        from osint_simple.main import interactive_mode

        mock_fn = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["10", "2", "http://example.com", "0"]), \
             patch('osint_simple.main.archive.save_url', mock_fn), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_fn.assert_called_once_with("http://example.com")


# ---------------------------------------------------------------------------
# Missing tool handling
# ---------------------------------------------------------------------------

class TestMissingToolHandling:
    def test_choice_1_logs_error_when_maigret_missing(self, capsys):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'maigret': False}), \
             patch('osint_simple.main.ensure_tool', return_value=False), \
             patch('builtins.input', side_effect=["1", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        captured = capsys.readouterr()
        assert "required" in captured.out.lower() or "ERR" in captured.out

    def test_choice_8_logs_error_when_exiftool_missing(self, capsys):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'exiftool': False}), \
             patch('osint_simple.main.ensure_tool', return_value=False), \
             patch('builtins.input', side_effect=["8", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        captured = capsys.readouterr()
        assert "missing" in captured.out.lower() or "ERR" in captured.out


# ---------------------------------------------------------------------------
# Choice 99 — Install missing tools
# ---------------------------------------------------------------------------

class TestInstallMissingTools:
    def test_choice_99_calls_ensure_tool_for_missing(self):
        from osint_simple.main import interactive_mode

        mock_ensure = MagicMock(return_value=True)
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'sherlock': False, 'holehe': True}), \
             patch('osint_simple.main.ensure_tool', mock_ensure), \
             patch('builtins.input', side_effect=["99", "", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        called_tools = [c[0][0] for c in mock_ensure.call_args_list]
        assert "sherlock" in called_tools

    def test_choice_99_skips_installed_tools(self):
        from osint_simple.main import interactive_mode

        mock_ensure = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'sherlock': True, 'holehe': True}), \
             patch('osint_simple.main.ensure_tool', mock_ensure), \
             patch('builtins.input', side_effect=["99", "", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        mock_ensure.assert_not_called()

    def test_choice_99_prints_all_installed_message(self, capsys):
        from osint_simple.main import interactive_mode

        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={'sherlock': True}), \
             patch('builtins.input', side_effect=["99", "", "0"]), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        captured = capsys.readouterr()
        assert "already installed" in captured.out.lower() or "ready" in captured.out.lower()


# ---------------------------------------------------------------------------
# Darkweb time filter mapping
# ---------------------------------------------------------------------------

class TestDarkwebTimeFilter:
    def _run_with_filter(self, filter_choice):
        from osint_simple.main import interactive_mode

        mock_search = MagicMock()
        with patch('osint_simple.main.print_banner'), \
             patch('osint_simple.main.check_tools', return_value={}), \
             patch('builtins.input', side_effect=["7", "kw", filter_choice, "0"]), \
             patch('osint_simple.main.darkweb.search_ahmia', mock_search), \
             patch('sys.exit', side_effect=SystemExit):
            try:
                interactive_mode()
            except SystemExit:
                pass
        return mock_search.call_args[0]

    def test_filter_0_means_no_filter(self):
        args = self._run_with_filter("0")
        assert args[1] is None

    def test_filter_1_means_one_day(self):
        args = self._run_with_filter("1")
        assert args[1] == "1"

    def test_filter_2_means_seven_days(self):
        args = self._run_with_filter("2")
        assert args[1] == "7"

    def test_filter_3_means_thirty_days(self):
        args = self._run_with_filter("3")
        assert args[1] == "30"


# ---------------------------------------------------------------------------
# main() entry point
# ---------------------------------------------------------------------------

class TestMain:
    def test_main_starts_interactive_mode(self):
        from osint_simple.main import main

        with patch('osint_simple.main.interactive_mode') as mock_interactive, \
             patch('sys.argv', ['main.py']):
            main()
        mock_interactive.assert_called_once()

    def test_main_handles_keyboard_interrupt(self):
        from osint_simple.main import main

        with patch('osint_simple.main.interactive_mode', side_effect=KeyboardInterrupt), \
             patch('sys.argv', ['main.py']), \
             patch('sys.exit', side_effect=SystemExit) as mock_exit:
            with pytest.raises(SystemExit):
                main()
        mock_exit.assert_called_with(0)
