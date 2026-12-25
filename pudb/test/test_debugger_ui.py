from io import StringIO
from unittest.mock import Mock

import pytest
from urwid import CheckBox

from pudb.debugger import CONFIG, Debugger, DebuggerUI
from pudb.settings import edit_config
from pudb.source_view import SourceLine


def test_hidden_cmdline_does_not_take_focus(monkeypatch, tmp_path):
    monkeypatch.setitem(CONFIG, "hide_cmdline_win", True)
    monkeypatch.setitem(CONFIG, "hotkeys_toggle_cmdline_focus", "ctrl x")
    monkeypatch.setattr("pudb.debugger.get_save_config_path", lambda: str(tmp_path))
    size = (80, 24)
    ui = DebuggerUI(Mock(spec=Debugger), StringIO(), StringIO(), size)
    ui.source[:] = [SourceLine(ui, "pass")]

    ui.top.keypress(size, "down")
    assert ui.lhs_col.focus is ui.source_attr

    ui.top.keypress(size, "ctrl x")
    assert ui.lhs_col.focus is ui.cmdline_sigwrap
    assert ui.cmdline_on

    ui.top.keypress(size, "ctrl x")
    ui.top.keypress(size, "down")
    assert ui.lhs_col.focus is ui.source_attr
    assert not ui.cmdline_on


@pytest.mark.parametrize("toggles", [0, 1, 2])
@pytest.mark.parametrize(("hide_cmdline_win", "open_by_hotkey"), [
    (False, False),
    (True, False),
    (True, True),
])
def test_cancelled_preferences_restore_cmdline(
        monkeypatch, tmp_path, hide_cmdline_win, open_by_hotkey, toggles):
    monkeypatch.setitem(CONFIG, "hide_cmdline_win", hide_cmdline_win)
    monkeypatch.setitem(CONFIG, "hotkeys_toggle_cmdline_focus", "ctrl x")
    monkeypatch.setattr("pudb.debugger.get_save_config_path", lambda: str(tmp_path))
    size = (80, 24)
    debugger = Mock(spec=Debugger, stack=[], curframe=Mock(f_locals={}, f_globals={}))
    ui = DebuggerUI(debugger, StringIO(), StringIO(), size)
    ui.source[:] = [SourceLine(ui, "pass")]
    if open_by_hotkey:
        ui.top.keypress(size, "ctrl x")

    def cmdline_shown():
        return any(w is ui.cmdline_sigwrap for w, _ in ui.lhs_col.contents)

    shown_before = cmdline_shown()
    assert shown_before == (open_by_hotkey or not hide_cmdline_win)

    def toggle_and_cancel(lb, *args, **kwargs):
        check_box, = (
            w for w in lb.body
            if isinstance(w, CheckBox) and "Hide command line" in w.label)
        for _ in range(toggles):
            check_box.toggle_state()
        return False

    monkeypatch.setattr(ui, "dialog", toggle_and_cancel)
    edit_config(ui, CONFIG)

    assert CONFIG["hide_cmdline_win"] == hide_cmdline_win
    assert cmdline_shown() == shown_before
    assert ui.cmdline_on == shown_before
