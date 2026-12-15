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

import pytest

from horizons.util.mapmetadata import (
	DEFAULT_GROUND,
	LEGACY_TREES_ENABLED,
	PLAYERS_RECOMMENDED,
	RANDOM_TREES,
	apply_content_properties,
	normalize_players_recommended,
	trees_enabled,
)


@pytest.mark.parametrize('value', ['1', '4', '4-6', ' 2 ', 3, '0-2'])
def test_players_recommended_accepts_numbers_and_ranges(value):
	assert normalize_players_recommended(value) is not None


@pytest.mark.parametrize('value', ['', 'abc', '4-', '-2', '4-6-8', '2 players', None])
def test_players_recommended_rejects_garbage(value):
	assert normalize_players_recommended(value) is None


def test_players_recommended_is_stored_as_text():
	assert normalize_players_recommended(4) == '4'
	assert normalize_players_recommended(' 4-6 ') == '4-6'


def test_content_properties_reads_random_trees():
	world_properties = {}
	apply_content_properties(world_properties, {RANDOM_TREES: '0'})
	assert world_properties[RANDOM_TREES] == 0


def test_content_properties_reads_legacy_trees_enabled():
	world_properties = {}
	apply_content_properties(world_properties, {LEGACY_TREES_ENABLED: '0'})
	assert world_properties[RANDOM_TREES] == 0


def test_content_properties_prefers_new_trees_key():
	world_properties = {}
	apply_content_properties(world_properties, {RANDOM_TREES: '1', LEGACY_TREES_ENABLED: '0'})
	assert world_properties[RANDOM_TREES] == 1


def test_content_properties_does_not_override_existing_values():
	world_properties = {RANDOM_TREES: 1, DEFAULT_GROUND: '0-straight'}
	apply_content_properties(world_properties, {RANDOM_TREES: '0', DEFAULT_GROUND: '3-straight'})
	assert world_properties[RANDOM_TREES] == 1
	assert world_properties[DEFAULT_GROUND] == '0-straight'


def test_content_properties_reads_default_ground():
	world_properties = {}
	apply_content_properties(world_properties, {DEFAULT_GROUND: '3-straight'})
	assert world_properties[DEFAULT_GROUND] == '3-straight'


def test_content_properties_ignores_menu_only_and_invalid_values():
	world_properties = {}
	# players_recommended may be a range and is not JSON-safe for world properties
	apply_content_properties(world_properties, {PLAYERS_RECOMMENDED: '4-6', RANDOM_TREES: 'many'})
	assert world_properties == {}


@pytest.mark.parametrize('properties, expected', [
	({}, True),
	({RANDOM_TREES: '0'}, False),
	({RANDOM_TREES: '1'}, True),
	({LEGACY_TREES_ENABLED: '0'}, False),
	({RANDOM_TREES: '1', LEGACY_TREES_ENABLED: '0'}, True),
	({RANDOM_TREES: 'many'}, True),
])
def test_trees_enabled(properties, expected):
	assert trees_enabled(properties) is expected


def test_savegame_accessor_exposes_map_properties(tmp_path):
	from horizons.util.dbreader import DbReader
	from horizons.util.savegameaccessor import SavegameAccessor

	map_path = tmp_path / 'map.sqlite'
	db = DbReader(str(map_path))
	with open('content/map-template.sql') as map_template:
		db.execute_script(map_template.read())
	db('INSERT INTO properties VALUES(?, ?)', PLAYERS_RECOMMENDED, '2')
	db('INSERT INTO properties VALUES(?, ?)', LEGACY_TREES_ENABLED, '0')
	db.close()

	accessor = SavegameAccessor(str(map_path), True)
	try:
		assert accessor.map_properties[PLAYERS_RECOMMENDED] == '2'
		assert accessor.map_properties[LEGACY_TREES_ENABLED] == '0'
	finally:
		accessor.close()


def test_savegame_accessor_exposes_map_resources(tmp_path):
	from horizons.util.dbreader import DbReader
	from horizons.util.savegameaccessor import SavegameAccessor

	map_path = tmp_path / 'map.sqlite'
	db = DbReader(str(map_path))
	with open('content/map-template.sql') as map_template:
		db.execute_script(map_template.read())
	db('INSERT INTO resource VALUES(?, ?, ?, ?)', 17, 1, 2, 45)
	db.close()

	accessor = SavegameAccessor(str(map_path), True)
	try:
		assert accessor.map_resources == [(17, 1, 2, 45)]
	finally:
		accessor.close()


def test_savegame_accessor_without_resource_table(tmp_path):
	from horizons.util.dbreader import DbReader
	from horizons.util.savegameaccessor import SavegameAccessor

	map_path = tmp_path / 'legacy.sqlite'
	db = DbReader(str(map_path))
	db('CREATE TABLE properties (name TEXT, value TEXT)')
	db.close()

	accessor = SavegameAccessor(str(map_path), True)
	try:
		assert accessor.map_resources is None
	finally:
		accessor.close()
