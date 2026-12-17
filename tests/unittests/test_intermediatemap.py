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

import random

import pytest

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
		self.batches = []
		self.world = None

	def apply_tile_changes(self, changes):
		self.batches.append(dict(changes))
		self.placed.update(changes)
		if self.world is not None:
			for coords, (gid, shape, rotation) in changes.items():
				self.world.full_map[coords] = FakeTile(gid, shape, rotation)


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
	world.session.world_editor.world = world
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


def test_single_cell_creates_ramp():
	world, imap = make_map()
	imap.set_south_east_corner([(10, 10)], GROUND.DEFAULT_LAND)
	assert imap._map[(10, 10)] == 3
	for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
		assert imap._map[(10 + dx, 10 + dy)] == 2
	assert imap._map[(12, 10)] == 1
	assert imap._map[(13, 10)] == 0
	assert_consistent(imap)


def test_changes_are_applied_as_one_batch():
	world, imap = make_map()
	imap.set_south_east_corner(circle(10, 10, 2), GROUND.DEFAULT_LAND)

	assert len(world.session.world_editor.batches) == 1
	assert world.session.world_editor.batches[0]


def test_unchanged_stroke_does_not_apply_another_batch():
	world, imap = make_map()
	imap.set_south_east_corner(circle(10, 10, 2), GROUND.SAND)
	imap.set_south_east_corner(circle(10, 10, 2), GROUND.SAND)

	assert len(world.session.world_editor.batches) == 1


def test_water_over_land():
	world, imap = make_map(30, 30)
	imap.set_south_east_corner(circle(15, 15, 5), GROUND.DEFAULT_LAND)
	assert_consistent(imap)
	imap.set_south_east_corner(circle(15, 15, 2), GROUND.WATER)
	assert_consistent(imap)
	assert imap._map[(15, 15)] == 0


def test_edge_stroke_stays_consistent():
	world, imap = make_map(20, 20)
	for coords in [(0, 0), (0, 19), (19, 0), (19, 19), (0, 10), (19, 10), (10, 0), (10, 19)]:
		imap.set_south_east_corner(circle(coords[0], coords[1], 7), GROUND.DEFAULT_LAND)
		assert_consistent(imap)


def test_saddle_is_resolved():
	world, imap = make_map()
	# a consistent 2/1 ramp with a diagonal touch at (5,5)/(6,6)
	for coords in imap._map:
		imap._map[coords] = 1
	imap._map[(5, 5)] = 2
	imap._map[(6, 6)] = 2
	imap._set_tiles([(5, 5)], 2)
	assert_consistent(imap)


def test_repeated_stroke_is_idempotent():
	world, imap = make_map()
	imap.set_south_east_corner(circle(10, 10, 2), GROUND.SAND)
	snapshot = dict(imap._map)
	imap.set_south_east_corner(circle(10, 10, 2), GROUND.SAND)
	assert imap._map == snapshot


def test_random_strokes_stay_consistent():
	rng = random.Random(0)
	world, imap = make_map(40, 40)
	tools = [GROUND.DEFAULT_LAND, GROUND.SAND, GROUND.SHALLOW_WATER, GROUND.WATER]
	cx = cy = 20
	for _ in range(300):
		cx = max(5, min(34, cx + rng.randint(-2, 2)))
		cy = max(5, min(34, cy + rng.randint(-2, 2)))
		imap.set_south_east_corner(circle(cx, cy, rng.choice([0, 1, 2, 7])), rng.choice(tools))
		assert_consistent(imap)


def test_invalid_block_raises_explicit_error():
	world, imap = make_map()
	imap._map[(10, 10)] = 0
	imap._map[(11, 10)] = 2
	imap._map[(10, 11)] = 0
	imap._map[(11, 11)] = 0
	with pytest.raises(ValueError, match=r'\(10, 10\)'):
		imap._update_tile(10, 10)


def test_every_block_around_a_change_is_rerendered():
	rng = random.Random(0)
	world, imap = make_map(30, 30)
	tools = [GROUND.DEFAULT_LAND, GROUND.SAND, GROUND.SHALLOW_WATER, GROUND.WATER]
	cx = cy = 15
	for _ in range(150):
		before = dict(imap._map)
		world.session.world_editor.placed.clear()
		cx = max(5, min(24, cx + rng.randint(-2, 2)))
		cy = max(5, min(24, cy + rng.randint(-2, 2)))
		imap.set_south_east_corner(circle(cx, cy, rng.choice([0, 1, 2])), rng.choice(tools))
		changed = {coords for coords, value in imap._map.items() if before[coords] != value}
		for (x, y) in changed:
			for bx in (x - 1, x):
				for by in (y - 1, y):
					if (bx, by) in imap._map and (bx + 1, by + 1) in imap._map:
						assert (bx, by) in world.session.world_editor.placed, ((bx, by), (x, y))


def test_ring_stroke_fills_enclosed_interior():
	import math

	world, imap = make_map(40, 40)
	imap.begin_stroke()
	for angle in range(0, 360, 5):
		x = int(round(20 + 8 * math.cos(math.radians(angle))))
		y = int(round(20 + 8 * math.sin(math.radians(angle))))
		imap.set_south_east_corner(circle(x, y, 1), GROUND.DEFAULT_LAND)
	imap.finish_stroke()

	for dx in range(-4, 5):
		for dy in range(-4, 5):
			if dx * dx + dy * dy <= 16:
				assert imap._map[(20 + dx, 20 + dy)] == 3, (
					(dx, dy), imap._map[(20 + dx, 20 + dy)])


def test_fill_does_not_cross_an_open_coast():
	world, imap = make_map(40, 40)
	imap.begin_stroke()
	# an open arc, not a closed ring
	for angle in range(0, 180, 5):
		import math
		x = int(round(20 + 10 * math.cos(math.radians(angle))))
		y = int(round(20 + 10 * math.sin(math.radians(angle))))
		imap.set_south_east_corner(circle(x, y, 1), GROUND.DEFAULT_LAND)
	imap.finish_stroke()

	# the water inside the arc is connected to the ocean and must stay water
	assert imap._map[(20, 18)] == 0


def test_grass_fill_inside_sand_ring():
	import math

	world, imap = make_map(50, 50)
	imap.begin_stroke()
	for angle in range(0, 360, 5):
		x = int(round(25 + 10 * math.cos(math.radians(angle))))
		y = int(round(25 + 10 * math.sin(math.radians(angle))))
		imap.set_south_east_corner(circle(x, y, 1), GROUND.SAND)

	# painting grass inside a beach-enclosed island fills the interior
	imap.set_south_east_corner(circle(25, 25, 1), GROUND.DEFAULT_LAND)
	imap.finish_stroke()

	for dx in range(-5, 6):
		for dy in range(-5, 6):
			if dx * dx + dy * dy <= 25:
				assert imap._map[(25 + dx, 25 + dy)] >= 2, (
					(dx, dy), imap._map[(25 + dx, 25 + dy)])
	assert imap._map[(25, 25)] == 3


def test_large_enclosed_area_is_filled():
	import math

	world, imap = make_map(200, 200)
	imap.begin_stroke()
	for angle in range(0, 360, 5):
		x = int(round(100 + 60 * math.cos(math.radians(angle))))
		y = int(round(100 + 60 * math.sin(math.radians(angle))))
		imap.set_south_east_corner(circle(x, y, 2), GROUND.DEFAULT_LAND)
	imap.finish_stroke()

	assert imap._map[(100, 100)] == 3


def test_closed_path_fills_polygon_interior():
	import math

	world, imap = make_map(50, 50)
	path = [(int(round(25 + 10 * math.cos(math.radians(a)))),
	         int(round(25 + 10 * math.sin(math.radians(a))))) for a in range(0, 360, 5)]

	filled = imap.fill_polygon(path)

	assert (25, 25) in filled
	assert imap._map[(25, 25)] == 3
	assert_consistent(imap)


def test_open_path_does_not_fill():
	import math

	world, imap = make_map(50, 50)
	path = [(int(round(25 + 10 * math.cos(math.radians(a)))),
	         int(round(25 + 10 * math.sin(math.radians(a))))) for a in range(0, 180, 5)]

	assert imap.fill_polygon(path) == set()
	assert imap._map[(25, 25)] == 0


def test_resize_preserves_existing_heights():
	world, imap = make_map(20, 20)
	imap.set_south_east_corner([(10, 10)], GROUND.DEFAULT_LAND)
	before = dict(imap._map)

	imap.resize(world.min_x - 10, world.min_y - 10, world.max_x + 10, world.max_y + 10)
	world.min_x -= 10
	world.min_y -= 10
	world.max_x += 10
	world.max_y += 10

	for (x, y), value in before.items():
		assert imap._map[(x + 10, y + 10)] == value
	assert imap.max_x == 39
	assert imap.max_y == 39


def test_resize_only_grows():
	world, imap = make_map(20, 20)
	with pytest.raises(ValueError):
		imap.resize(world.min_x + 1, world.min_y, world.max_x, world.max_y)


def test_get_tile_repr_is_inverse_of_update_tile():
	patterns = [
		(0, 1, 0, 1), (1, 1, 0, 0), (1, 0, 1, 0), (0, 0, 1, 1),
		(0, 1, 1, 1), (1, 1, 0, 1), (1, 1, 1, 0), (1, 0, 1, 1),
		(0, 0, 0, 1), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0),
	]
	for minimum in (0, 1, 2):
		for pattern in patterns:
			block = tuple(value + minimum for value in pattern)
			world, imap = make_map(30, 30)
			x = y = 10
			imap._map[(x, y)] = block[0]
			imap._map[(x + 1, y)] = block[1]
			imap._map[(x, y + 1)] = block[2]
			imap._map[(x + 1, y + 1)] = block[3]
			change = imap._update_tile(x, y)
			if change is None:
				continue
			coords, (gid, shape, rotation) = change
			world.full_map[coords] = FakeTile(gid, shape, rotation)
			assert imap._get_tile_repr(coords) == block[0], (block, gid, shape, rotation)


def test_sync_tiles_repairs_stale_ground():
	world, imap = make_map(30, 30)
	imap.set_south_east_corner(circle(15, 15, 3), GROUND.DEFAULT_LAND)
	coords = (15, 15)
	assert world.full_map[coords].id == 3

	world.full_map[coords] = FakeTile(0)
	imap._sync_tiles({coords})

	assert world.full_map[coords].id == 3
