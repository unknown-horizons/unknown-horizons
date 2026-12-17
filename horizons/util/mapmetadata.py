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
# Unknown Horizons is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""Helpers for the properties stored inside map files.

A map file (``content/maps/*.sqlite``) has a ``properties(name, value)``
table, while a loaded game has a separate ``map_properties`` table.  This
module keeps the conventions for both in one place.
"""

import logging
import re

#: Suggested number of players, shown in the map selection menus.
PLAYERS_RECOMMENDED = 'players_recommended'
#: Whether nature objects (trees, deposits, ...) are generated on load.
RANDOM_TREES = 'RandomTrees'
#: Legacy key found in old maps; superseded by :data:`RANDOM_TREES`.
LEGACY_TREES_ENABLED = 'trees_enabled'
#: Ground tile used for the water around the map.
DEFAULT_GROUND = 'default_ground'
#: Extra water around the map, in tiles.
PADDING = 'padding'

#: Properties from a map file that affect the running game.
CONTENT_PROPERTIES = (RANDOM_TREES, LEGACY_TREES_ENABLED, DEFAULT_GROUND)

_PLAYERS_RECOMMENDED_RE = re.compile(r'^\d+(?:-\d+)?$')

log = logging.getLogger('util.mapmetadata')


def normalize_players_recommended(value):
	"""Return *value* as a validated string, or ``None`` if it is invalid.

	Accepted forms are a single number (``"4"``) or a range (``"4-6"``),
	because both occur in the shipped maps.
	"""
	if value is None:
		return None
	text = str(value).strip()
	if not _PLAYERS_RECOMMENDED_RE.match(text):
		return None
	return text


def trees_enabled(map_properties, default=True):
	"""Return whether nature objects should be generated for a map.

	Accepts the legacy ``trees_enabled`` key as an alias of ``RandomTrees``.
	"""
	raw = map_properties.get(RANDOM_TREES, map_properties.get(LEGACY_TREES_ENABLED))
	if raw is None:
		return default
	try:
		return bool(int(raw))
	except (TypeError, ValueError):
		return default


def apply_content_properties(world_properties, map_properties):
	"""Copy content-relevant map properties into the world property dict.

	Only known keys are copied, existing world values win, and invalid values
	are ignored with a warning.  Menu-only metadata such as
	``players_recommended`` is deliberately not copied: world properties are
	JSON-decoded on load and values like ``"4-6"`` are not valid JSON.
	"""
	if not map_properties:
		return

	if RANDOM_TREES not in world_properties:
		raw = map_properties.get(RANDOM_TREES, map_properties.get(LEGACY_TREES_ENABLED))
		if raw is not None:
			try:
				world_properties[RANDOM_TREES] = int(raw)
			except (TypeError, ValueError):
				log.warning("Ignoring invalid %s value in map properties: %r", RANDOM_TREES, raw)

	if DEFAULT_GROUND not in world_properties:
		raw = map_properties.get(DEFAULT_GROUND)
		if raw is not None:
			world_properties[DEFAULT_GROUND] = str(raw)
