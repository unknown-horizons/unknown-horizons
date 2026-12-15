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

from collections import deque

from horizons.constants import GROUND

DEEP_WATER = 0
SHALLOW_WATER = 1
SAND = 2
GRASS = 3


class IntermediateMap:

	def __init__(self, world):
		self.world = world
		self.session = world.session
		self._init_map()

	def _get_tile_repr(self, coords):
		if coords not in self.world.full_map:
			return 0

		tile = self.world.full_map[coords]
		if tile.id <= 0:
			return DEEP_WATER
		elif tile.id == 1:
			return SHALLOW_WATER
		elif tile.id == 6:
			return SAND
		elif tile.id == 3:
			return GRASS
		else:
			offset = 0 if tile.id == 2 else (1 if tile.id == 5 else 2)
			rotation = tile.rotation // 90
			if tile.shape == 'straight':
				return offset + (1, 0, 0, 1)[rotation] # 2 low, 2 high
			elif tile.shape == 'curve_in':
				return offset + (1, 1, 0, 1)[rotation] # 1 low, 3 high
			else:
				return offset + (1, 0, 0, 0)[rotation] # 3 low, 1 high

	def _init_map(self):
		self._map = {}
		width = self.world.max_x - self.world.min_x + 1
		height = self.world.max_y - self.world.min_y + 1
		for y in range(height + 2):
			orig_y = y + self.world.min_y - 1
			for x in range(width + 2):
				orig_x = x + self.world.min_x - 1
				self._map[(x, y)] = self._get_tile_repr((orig_x, orig_y))

		self.max_x = width - 1
		self.max_y = height - 1

	def _get_intermediate_coords(self, coords):
		return (coords[0] - self.world.min_x, coords[1] - self.world.min_y)

	def distance_from_edge(self, coords):
		x, y = coords
		return max(0, min(x, self.max_x - x, y, self.max_y - y))

	def _update_intermediate_coords(self, coords, new_type):
		new_value = min(new_type, self.distance_from_edge(coords))
		if self._map[coords] == new_value:
			return False
		self._map[coords] = new_value
		return True

	def _clamp_around(self, source_coords, target):
		"""Pull every cell within two rings of source_coords towards target."""
		distances = dict.fromkeys(source_coords, 0)
		queue = deque(source_coords)
		while queue:
			x, y = queue.popleft()
			d = distances[(x, y)]
			if d == 2:
				continue
			for dx, dy in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
				coords2 = (x + dx, y + dy)
				if coords2 in self._map and coords2 not in distances:
					distances[coords2] = d + 1
					queue.append(coords2)

		changed = set()
		for coords, d in distances.items():
			value = min(max(self._map[coords], target - d), target + d)
			value = min(value, self.distance_from_edge(coords))
			if value != self._map[coords]:
				self._map[coords] = value
				changed.add(coords)
		return changed

	def _resolve_saddles(self, source_coords, target):
		"""Remove diagonal touches next to source_coords, bounded and terminating."""
		candidates = set()
		for x, y in source_coords:
			for bx in (x - 1, x):
				for by in (y - 1, y):
					if (bx, by) in self._map and (bx + 1, by + 1) in self._map:
						candidates.add((bx, by))

		modified_all = set()
		limit = 64 + 8 * len(candidates)
		for _ in range(limit):
			saddle = None
			for (x, y) in sorted(candidates):
				a = self._map[(x, y)]
				b = self._map[(x + 1, y)]
				if a == self._map[(x + 1, y + 1)] and b == self._map[(x, y + 1)] and a != b:
					saddle = (x, y, a, b)
					break
			if saddle is None:
				return modified_all

			x, y, a, b = saddle
			high, low = max(a, b), min(a, b)
			if target >= high:
				# fill: raise the low diagonal pair
				touched = [(x + 1, y), (x, y + 1)] if a > b else [(x, y), (x + 1, y + 1)]
				resolved = high
			else:
				# carve: lower the high diagonal pair
				touched = [(x, y), (x + 1, y + 1)] if a > b else [(x + 1, y), (x, y + 1)]
				resolved = low

			modified = set()
			for coords in touched:
				value = min(resolved, self.distance_from_edge(coords))
				if value != self._map[coords]:
					self._map[coords] = value
					modified.add(coords)
			modified |= self._clamp_around(modified, resolved)
			modified_all |= modified
			for x2, y2 in modified:
				for bx in (x2 - 1, x2):
					for by in (y2 - 1, y2):
						if (bx, by) in self._map and (bx + 1, by + 1) in self._map:
							candidates.add((bx, by))
		return modified_all

	#: A low region larger than this is treated as open water, not a hole.
	MAX_HOLE_SIZE = 4000

	def _fill_enclosed_holes(self, source_coords, target):
		"""Fill low regions that are fully enclosed by corners of *target* height.

		Drawing an island outline otherwise leaves the interior as water holes.
		Only land painting is filled; open water is discarded by the size cap.
		"""
		if target != 3:
			return set()

		visited = set()
		filled = set()
		for (sx, sy) in source_coords:
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					start = (sx + dx, sy + dy)
					if start in visited or self._map.get(start, target) >= target:
						continue

					region = set()
					queue = [start]
					open_region = False
					while queue:
						current = queue.pop()
						if current in region:
							continue
						value = self._map.get(current)
						if value is None:  # outside the canvas
							open_region = True
							break
						if value >= target:
							continue
						region.add(current)
						if len(region) > self.MAX_HOLE_SIZE:
							open_region = True
							break
						x, y = current
						queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
						              (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1), (x - 1, y - 1)))

					visited |= region
					if not open_region and region:
						for coords in region:
							self._map[coords] = target
						filled |= region
		return filled

	def set_south_east_corner(self, raw_coords_list, tile_details):
		new_type = tile_details[0] if tile_details[0] != 6 else 2
		coords_list = []
		for coords in raw_coords_list:
			if coords not in self.world.fake_tile_map:
				continue

			coords2 = self._get_intermediate_coords(coords)
			assert coords2 in self._map
			if self._map[coords2] != new_type:
				coords_list.append(coords2)

		if coords_list:
			self._set_tiles(coords_list, new_type)

	def _set_tiles(self, initial_coords_list, new_type):
		changed = set()
		for coords in initial_coords_list:
			if self._update_intermediate_coords(coords, new_type):
				changed.add(coords)

		changed |= self._clamp_around(initial_coords_list, new_type)
		changed |= self._resolve_saddles(set(initial_coords_list) | changed, new_type)
		changed |= self._fill_enclosed_holes(initial_coords_list, new_type)

		to_render = set()
		for x, y in changed:
			for bx in (x - 1, x):
				for by in (y - 1, y):
					to_render.add((bx, by))
		changes = {}
		for coords in sorted(to_render):
			change = self._update_tile(*coords)
			if change is not None:
				changes[change[0]] = change[1]
		if changes:
			self.session.world_editor.apply_tile_changes(changes)

	def _update_tile(self, x, y):
		"""Returns (coords, tile details) for the tile at x/y, or None if it is not drawn."""
		if (x, y) not in self._map:
			return None
		if (x + 1, y + 1) not in self._map:
			return None

		data = []
		for dy in range(2):
			for dx in range(2):
				data.append(self._map[(x + dx, y + dy)])
		coords = (x + self.world.min_x, y + self.world.min_y)

		minimum = min(data)
		for i in range(4):
			data[i] -= minimum

		if max(data) == 0:
			ground_class = {
				DEEP_WATER: GROUND.WATER,
				SHALLOW_WATER: GROUND.SHALLOW_WATER,
				SAND: GROUND.SAND,
				GRASS: GROUND.DEFAULT_LAND,
			}[minimum]
			return coords, ground_class
		else:
			if max(data) != 1 or tuple(data) not in {
					(0, 1, 0, 1), (1, 1, 0, 0), (1, 0, 1, 0), (0, 0, 1, 1),
					(0, 1, 1, 1), (1, 1, 0, 1), (1, 1, 1, 0), (1, 0, 1, 1),
					(0, 0, 0, 1), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0)}:
				raise ValueError(f'Inconsistent ground block at {coords}: {data}')
			tile_type = 2 if minimum == 0 else (5 if minimum == 1 else 4)
			tile_def = {
				(0, 1, 0, 1): (tile_type, 'straight', 45),
				(1, 1, 0, 0): (tile_type, 'straight', 135),
				(1, 0, 1, 0): (tile_type, 'straight', 225),
				(0, 0, 1, 1): (tile_type, 'straight', 315),
				(0, 1, 1, 1): (tile_type, 'curve_in', 45),
				(1, 1, 0, 1): (tile_type, 'curve_in', 135),
				(1, 1, 1, 0): (tile_type, 'curve_in', 225),
				(1, 0, 1, 1): (tile_type, 'curve_in', 315),
				(0, 0, 0, 1): (tile_type, 'curve_out', 45),
				(0, 1, 0, 0): (tile_type, 'curve_out', 135),
				(1, 0, 0, 0): (tile_type, 'curve_out', 225),
				(0, 0, 1, 0): (tile_type, 'curve_out', 315),
			}[tuple(data)]
			return coords, tile_def

	def __str__(self):
		res = ''
		width = self.world.max_x - self.world.min_x + 1
		height = self.world.max_y - self.world.min_y + 1
		for y in range(height + 2):
			for x in range(width + 2):
				res += str(self._map[(x, y)])
			res += '\n'
		return res
