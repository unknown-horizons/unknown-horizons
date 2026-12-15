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

import sqlite3
from collections import namedtuple

from horizons.constants import BUILDINGS
from horizons.editor.worldeditor import WorldEditor


class FakeTile:
	def __init__(self, id, shape='straight', rotation=45):
		self.id = id
		self.shape = shape
		self.rotation = rotation
		self._instance = None


class FakeView:
	def __init__(self):
		self.centered = None

	def center(self, x, y):
		self.centered = (x, y)


class FakeSession:
	def __init__(self):
		self.view = FakeView()
		self.map_properties = {}
		self.map_resources = None


class FakeBuilding:
	def __init__(self, id, x, y, rotation=45):
		self.id = id
		self.position = namedtuple('Position', 'origin')(namedtuple('Coord', 'x y')(x, y))
		self.rotation = rotation


class FakeIsland:
	def __init__(self, buildings):
		self.buildings = buildings


class FakeWorld:
	def __init__(self, width=3, height=3):
		self.min_x = self.min_y = 0
		self.max_x = width - 1
		self.max_y = height - 1
		self.ships = []
		self.buildings = []
		self.islands = []
		self.session = FakeSession()
		self.fake_tile_map = {(x, y): FakeTile(0) for x in range(width) for y in range(height)}
		self.full_map = dict(self.fake_tile_map)
		self.full_map[(1, 1)] = FakeTile(3)  # one land tile, the rest is deep water


def read_properties(path):
	db = sqlite3.connect(path)
	try:
		return dict(db.execute('SELECT name, value FROM properties'))
	finally:
		db.close()


def read_ground(path):
	db = sqlite3.connect(path)
	try:
		return list(db.execute('SELECT island_id, x, y, ground_id, action_id, rotation FROM ground'))
	finally:
		db.close()


def make_editor():
	world = FakeWorld()
	editor = WorldEditor(world)
	editor.map_properties = {'author': 'uh', 'players_recommended': '1'}
	return editor


def test_save_map_preserves_existing_metadata(tmp_path):
	editor = make_editor()
	assert editor.save_map(str(tmp_path), 'map')

	properties = read_properties(tmp_path / 'map.sqlite')
	assert properties['author'] == 'uh'
	assert properties['players_recommended'] == '1'


def test_save_map_applies_metadata_overrides(tmp_path):
	editor = make_editor()
	assert editor.save_map(str(tmp_path), 'map',
	                       metadata={'players_recommended': '2', 'RandomTrees': 0})

	properties = read_properties(tmp_path / 'map.sqlite')
	assert properties['author'] == 'uh'
	assert properties['players_recommended'] == '2'
	assert properties['RandomTrees'] == '0'


def test_save_map_writes_ground(tmp_path):
	editor = make_editor()
	assert editor.save_map(str(tmp_path), 'map')

	ground = read_ground(tmp_path / 'map.sqlite')
	assert len(ground) == 1
	island_id, x, y, ground_id, action_id, rotation = ground[0]
	assert (x, y) == (1, 1)
	assert ground_id == 3
	assert action_id == 'straight'
	assert rotation == 45
	assert island_id == 0


def test_save_map_drops_invalid_metadata(tmp_path):
	editor = make_editor()
	assert editor.save_map(str(tmp_path), 'map', metadata={'players_recommended': 'many'})

	properties = read_properties(tmp_path / 'map.sqlite')
	assert properties['players_recommended'] == '1'  # existing value is kept


def read_resources(path):
	db = sqlite3.connect(path)
	try:
		return set(db.execute('SELECT type, x, y, rotation FROM resource'))
	finally:
		db.close()


def test_save_map_without_resource_edits_writes_no_resources(tmp_path):
	editor = make_editor()
	editor.world.buildings.append(FakeBuilding(BUILDINGS.FISH_DEPOSIT, 5, 5))
	assert editor.save_map(str(tmp_path), 'map')

	assert read_resources(tmp_path / 'map.sqlite') == set()


def test_save_map_writes_edited_resources(tmp_path):
	editor = make_editor()
	editor.world.buildings.append(FakeBuilding(BUILDINGS.FISH_DEPOSIT, 5, 5, 135))
	editor.world.islands.append(FakeIsland([FakeBuilding(BUILDINGS.TREE, 1, 2)]))
	editor.resources_dirty = True
	assert editor.save_map(str(tmp_path), 'map')

	assert read_resources(tmp_path / 'map.sqlite') == {
		(BUILDINGS.FISH_DEPOSIT, 5, 5, 135),
		(BUILDINGS.TREE, 1, 2, 45),
	}


def test_save_map_keeps_existing_resources(tmp_path):
	# a map that was saved with resources must not lose them when re-saved
	world = FakeWorld()
	world.session.map_resources = [(BUILDINGS.TREE, 1, 2, 45)]
	world.islands.append(FakeIsland([FakeBuilding(BUILDINGS.TREE, 1, 2)]))
	editor = WorldEditor(world)

	assert editor.save_map(str(tmp_path), 'map')
	assert read_resources(tmp_path / 'map.sqlite') == {(BUILDINGS.TREE, 1, 2, 45)}


def test_update_island_map_assigns_new_land_to_neighbour():
	island = FakeIsland([])
	island.ground_map = {(0, 0): FakeTile(3)}
	world = FakeWorld()
	world.island_map = {(0, 0): island}

	WorldEditor._update_island_map(world, (1, 0), FakeTile(3))

	assert world.island_map[(1, 0)] is island
	assert (1, 0) in island.ground_map


def test_update_island_map_removes_water():
	island = FakeIsland([])
	island.ground_map = {(0, 0): FakeTile(3)}
	world = FakeWorld()
	world.island_map = {(0, 0): island}

	WorldEditor._update_island_map(world, (0, 0), FakeTile(0))

	assert (0, 0) not in world.island_map
	assert (0, 0) not in island.ground_map


def test_update_island_map_replaces_tile():
	island = FakeIsland([])
	island.ground_map = {(0, 0): FakeTile(3)}
	world = FakeWorld()
	world.island_map = {(0, 0): island}
	new_tile = FakeTile(6)

	WorldEditor._update_island_map(world, (0, 0), new_tile)

	assert island.ground_map[(0, 0)] is new_tile


def test_assign_pending_islands_propagates():
	world = FakeWorld()
	world.full_map = {(0, 0): FakeTile(3), (1, 0): FakeTile(3), (2, 0): FakeTile(3)}
	island = FakeIsland([])
	island.ground_map = {(0, 0): world.full_map[(0, 0)]}
	world.island_map = {(0, 0): island}

	# process the far tile before its link to the island is known
	WorldEditor._assign_pending_islands(world, [(2, 0), (1, 0)])

	assert world.island_map.get((1, 0)) is island
	assert world.island_map.get((2, 0)) is island
