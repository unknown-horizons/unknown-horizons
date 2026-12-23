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

"""Regression tests for discarding or saving hotkey changes in the settings dialog."""

import pytest

import horizons.globals
from horizons.gui.modules.hotkeys_settings import HotkeyConfiguration
from horizons.gui.modules.settings import SettingsDialog
from horizons.gui.windows import Window, WindowManager


class FakeFife:
	def __init__(self):
		self.hotkeys = {'PAUSE': ['P', 'PAUSE'], 'PIPETTE': ['O']}

	def get_hotkey_settings(self):
		return self.hotkeys

	def set_key_for_action(self, action, newkey):
		self.hotkeys[action] = newkey

	def save_settings(self):
		pass


class OtherWindow(Window):
	def show(self):
		pass

	def hide(self):
		pass


@pytest.fixture
def fife(mocker):
	return mocker.patch.object(horizons.globals, 'fife', FakeFife())


@pytest.fixture
def windows():
	return WindowManager()


@pytest.fixture
def dialog(windows, fife, mocker):
	hotkeys = HotkeyConfiguration.__new__(HotkeyConfiguration)
	hotkeys.detecting = False
	hotkeys.listener = mocker.Mock()
	hotkeys.keyconf = mocker.Mock()

	dialog = SettingsDialog.__new__(SettingsDialog)
	Window.__init__(dialog, windows)
	dialog.widget = mocker.Mock()
	dialog.hotkey_interface = hotkeys
	dialog._settings = mocker.Mock()
	dialog._options = []
	dialog._previous_hotkeys = None
	mocker.patch.object(dialog, '_init_settings')
	return dialog


def test_closing_dialog_discards_hotkey_changes(windows, dialog, fife):
	windows.open(dialog)
	fife.hotkeys['PAUSE'][0] = 'Q'
	fife.set_key_for_action('PIPETTE', ['UNASSIGNED'])

	windows.close()

	assert fife.hotkeys == {'PAUSE': ['P', 'PAUSE'], 'PIPETTE': ['O']}


def test_popup_on_top_of_dialog_keeps_hotkey_changes(windows, dialog, fife):
	windows.open(dialog)
	fife.set_key_for_action('PAUSE', ['Q'])

	windows.open(OtherWindow(windows))
	windows.close()
	assert fife.hotkeys['PAUSE'] == ['Q']

	windows.close()
	assert fife.hotkeys['PAUSE'] == ['P', 'PAUSE']


def test_applying_settings_keeps_hotkey_changes(windows, dialog, fife):
	windows.open(dialog)
	fife.set_key_for_action('PAUSE', ['Q'])

	dialog.apply_settings()

	assert not windows.visible
	assert fife.hotkeys['PAUSE'] == ['Q']


def test_restoring_defaults_keeps_default_hotkeys(windows, dialog, fife, mocker):
	fife.set_key_for_action('PAUSE', ['Q'])
	windows.open(dialog)
	mocker.patch.object(windows, 'open_popup', side_effect=[True, False])
	mocker.patch.object(dialog.hotkey_interface, 'reset_to_default',
		side_effect=lambda: fife.set_key_for_action('PAUSE', ['P', 'PAUSE']))

	dialog.set_defaults()

	assert not windows.visible
	assert fife.hotkeys['PAUSE'] == ['P', 'PAUSE']


def test_closing_dialog_stops_waiting_for_a_key(windows, dialog):
	windows.open(dialog)
	dialog.hotkey_interface.detecting = True

	windows.close()

	assert not dialog.hotkey_interface.detecting
	dialog.hotkey_interface.listener.deactivate.assert_called_once_with()
