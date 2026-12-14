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


class FakeWorld:
	def __init__(self, width=3, height=3):
		self.min_x = self.min_y = 0
		self.max_x = width - 1
		self.max_y = height - 1
		self.ships = []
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
