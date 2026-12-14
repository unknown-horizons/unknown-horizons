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

import logging
from enum import Enum
from string import ascii_uppercase

from fife import fife

import horizons.globals
from horizons.util.python.singleton import Singleton

# Some key names changed spelling in the Fifengine key enum. Older settings files
# (and older templates) may still carry the legacy/alternate spellings, so map
# them onto the names the current fife.Key enum exposes. Without this, bindings
# like ZOOM_IN -> PAGE_DOWN silently fail to resolve.
_KEY_NAME_ALIASES = {
	'PAGE_DOWN': 'PAGEDOWN',
	'PAGE_UP': 'PAGEUP',
	'KEY_DELETE': 'DELETE',
	'ENTER': 'RETURN',
	# The digit row is exposed as _0 .. _9 (a bare digit is not an identifier).
	**{f'NUM_{d}': f'_{d}' for d in range(10)},
}


class Actions(Enum):
	LEFT = 0
	RIGHT = 1
	UP = 2
	DOWN = 3
	ROTATE_LEFT = 4
	ROTATE_RIGHT = 5
	SPEED_UP = 6
	SPEED_DOWN = 7
	PAUSE = 8
	ZOOM_IN = 9
	ZOOM_OUT = 10
	BUILD_TOOL = 11
	DESTROY_TOOL = 12
	ROAD_TOOL = 13
	PIPETTE = 14
	PLAYERS_OVERVIEW = 15
	SETTLEMENTS_OVERVIEW = 16
	SHIPS_OVERVIEW = 17
	LOGBOOK = 18
	CHAT = 19
	QUICKSAVE = 20
	QUICKLOAD = 21
	ESCAPE = 22
	TRANSLUCENCY = 23
	TILE_OWNER_HIGHLIGHT = 24
	HEALTH_BAR = 25
	SHOW_SELECTED = 26
	REMOVE_SELECTED = 27
	HELP = 28
	SCREENSHOT = 29
	DEBUG = 30
	CONSOLE = 31
	GRID = 32
	COORD_TOOLTIP = 33


class KeyConfig(metaclass=Singleton):
	"""Class for storing key bindings.
	The central function is translate().
	"""

	_Actions = Actions

	def __init__(self):
		_Actions = self._Actions
		self.log = logging.getLogger("gui.keys")

		self.all_keys = self.get_keys_by_name()
		# map key ID (int) to action it triggers (int)
		self.keyval_action_mappings = {}
		self.loadKeyConfiguration()

		self.requires_shift = {_Actions.DEBUG}

	def loadKeyConfiguration(self):
		self.keyval_action_mappings = {}
		custom_key_actions = horizons.globals.fife.get_hotkey_settings()
		for action in custom_key_actions:
			action_id = getattr(self._Actions, action, None)
			if action_id is None:
				self.log.warning('Unknown hotkey in settings: %s', action)
				continue

			keys_for_action = horizons.globals.fife.get_keys_for_action(action)
			for key in keys_for_action:
				key_id = self.get_key_by_name(key.upper())
				self.keyval_action_mappings[key_id] = action_id

	def translate(self, evt):
		"""
		@param evt: fife.Event
		@return pseudo-enum _Action
		"""
		keyval = evt.getKey().getValue()

		if keyval in self.keyval_action_mappings:
			action = self.keyval_action_mappings[keyval]
		else:
			return None

		if action in self.requires_shift and not evt.isShiftPressed():
			return None
		else:
			return action # all checks passed

	def get_key_by_name(self, keyname):
		keyname = keyname.upper()
		keyname = _KEY_NAME_ALIASES.get(keyname, keyname)
		return self.all_keys.get(keyname)

	def get_keys_by_name(self):
		def is_available(key):
			special_keys = ('WORLD_', 'ENTER', 'ALT', 'COMPOSE',
			                'LEFT_', 'RIGHT_', 'POWER', 'INVALID_KEY')
			return (key.startswith(tuple(ascii_uppercase)) and
			        not key.startswith(special_keys))
		return {k: v for k, v in fife.Key.__dict__.items()
				if is_available(k)}

	def get_keys_by_value(self):
		def is_available(key):
			special_keys = ('WORLD_', 'ENTER', 'ALT', 'COMPOSE',
			                'LEFT_', 'RIGHT_', 'POWER', 'INVALID_KEY')
			return (key.startswith(tuple(ascii_uppercase)) and
			        not key.startswith(special_keys))
		return {v: k for k, v in fife.Key.__dict__.items()
				if is_available(k)}

	def get_keyval_to_actionid_map(self):
		return self.keyval_action_mappings

	def get_current_keys(self, action):
		return horizons.globals.fife.get_keys_for_action(action)

	def get_default_keys(self, action):
		return horizons.globals.fife.get_keys_for_action(action, default=True)

	def get_actions_by_name(self):
		"""Returns a list of the names of all the actions"""
		return [action.name for action in self._Actions]

	def get_bindable_actions_by_name(self):
		"""Returns a list of the names of the actions which can be binded in the hotkeys interface"""
		actions = [action.name for action in self._Actions]
		unbindable_actions = ['DEBUG', 'ESCAPE']
		for action in unbindable_actions:
			actions.remove(action)
		return actions
