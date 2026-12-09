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

from horizons.constants import GROUND
from horizons.editor.intermediatemap import IntermediateMap


class FakeTile:
	def __init__(self, id, shape='special', rotation=0):
		self.id = id
		self.shape = shape
		self.rotation = rotation
		self._instance = None


class FakeWorldEditor:
	def __init__(self):
		self.placed = {}

	def set_tile(self, coords, tile_details):
		self.placed[coords] = tile_details


class FakeSession:
	def __init__(self):
		self.world_editor = FakeWorldEditor()


class FakeWorld:
	def __init__(self, width, height):
		self.min_x = self.min_y = 0
		self.max_x, self.max_y = width - 1, height - 1
		self.session = FakeSession()
		self.fake_tile_map = {(x, y): FakeTile(-1) for x in range(width) for y in range(height)}
		self.full_map = dict(self.fake_tile_map)


def make_map(width=20, height=20):
	world = FakeWorld(width, height)
	return world, IntermediateMap(world)


def circle(cx, cy, radius):
	for x in range(cx - radius, cx + radius + 1):
		for y in range(cy - radius, cy + radius + 1):
			if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius:
				yield (x, y)


def blocks(imap):
	for (x, y) in imap._map:
		block = [imap._map.get((x + dx, y + dy)) for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))]
		if any(value is None for value in block):
			continue
		yield (x, y), block


def assert_consistent(imap):
	for coords, block in blocks(imap):
		assert min(block) >= 0, (coords, block)
		assert max(block) - min(block) <= 1, (coords, block)
		assert not (block[0] == block[3] and block[1] == block[2] and block[0] != block[1]), ('saddle', coords, block)


def test_distance_from_edge_clamped_at_zero():
	world, imap = make_map()
	assert imap.distance_from_edge((0, 0)) == 0
	assert imap.distance_from_edge((5, 5)) == 5
	# the outer rings exist in _map but are outside the drawable area
	assert imap.distance_from_edge((20, 10)) == 0
	assert imap.distance_from_edge((21, 21)) == 0


def test_update_intermediate_coords_returns_change():
	world, imap = make_map()
	assert imap._update_intermediate_coords((5, 5), 3) is True
	assert imap._update_intermediate_coords((5, 5), 3) is False
	# clamped by the border distance, so the value does not change
	assert imap._update_intermediate_coords((0, 5), 3) is False
	assert imap._map[(0, 5)] == 0
	# one in from the border it can rise to 1
	assert imap._update_intermediate_coords((1, 5), 3) is True
	assert imap._map[(1, 5)] == 1


def test_outer_ring_never_negative():
	world, imap = make_map()
	# the outer rings are clamped to water instead of getting negative heights
	assert imap._update_intermediate_coords((20, 10), 3) is False
	assert imap._map[(20, 10)] == 0
	assert imap._update_intermediate_coords((21, 21), 3) is False
	assert imap._map[(21, 21)] == 0
	assert min(imap._map.values()) >= 0
