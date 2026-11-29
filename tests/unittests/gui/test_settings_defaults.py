# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""Regression tests for the Restore-defaults settings dialog action."""

import sys

from horizons.gui.modules import settings as settings_module
from horizons.gui.modules.settings import SettingsDialog


def _dialog(restart_answer):
	dialog = SettingsDialog.__new__(SettingsDialog)
	calls = []
	answers = iter([True, restart_answer])

	class Windows:
		def open_popup(self, *args, **kwargs):
			calls.append("popup")
			return next(answers)

		def close(self):
			calls.append("close")

	class HotkeyInterface:
		def reset_to_default(self):
			calls.append("reset_hotkeys")

	class Settings:
		def set_defaults(self):
			calls.append("set_defaults")

	dialog._windows = Windows()
	dialog.hotkey_interface = HotkeyInterface()
	dialog._settings = Settings()
	return dialog, calls


def test_set_defaults_restarts_when_confirmed(mocker):
	execv = mocker.patch.object(settings_module.os, "execv")
	horizons = mocker.patch.object(settings_module, "horizons")
	engine = horizons.globals.fife.engine

	dialog, calls = _dialog(restart_answer=True)
	dialog.set_defaults()

	assert calls == ["popup", "reset_hotkeys", "set_defaults", "popup", "close"]
	engine.destroy.assert_called_once_with()
	execv.assert_called_once_with(sys.executable, [sys.executable] + sys.argv)


def test_set_defaults_does_not_restart_when_declined(mocker):
	execv = mocker.patch.object(settings_module.os, "execv")
	horizons = mocker.patch.object(settings_module, "horizons")
	engine = horizons.globals.fife.engine

	dialog, calls = _dialog(restart_answer=False)
	dialog.set_defaults()

	assert calls == ["popup", "reset_hotkeys", "set_defaults", "popup", "close"]
	engine.destroy.assert_not_called()
	execv.assert_not_called()
