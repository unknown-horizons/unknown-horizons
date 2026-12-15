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
import os
import os.path
import sqlite3
from collections import deque

from horizons.command.building import Build, Tear
from horizons.command.unit import RemoveUnit
from horizons.constants import BUILDINGS, EDITOR, LAYERS, NATURE_BUILDINGS
from horizons.editor.intermediatemap import IntermediateMap
from horizons.entities import Entities
from horizons.gui.widgets.minimap import Minimap
from horizons.util import mapmetadata
from horizons.util.dbreader import DbReader
from horizons.util.shapes import Point


class WorldEditor:
	def __init__(self, world):
		super().__init__() # TODO: check whether this call is needed
		self.world = world
		self.session = world.session
		self.intermediate_map = IntermediateMap(world)
		self._remove_unnecessary_objects()
		self._center_view()

		self.brush_size = EDITOR.DEFAULT_BRUSH_SIZE

		# Set when resources are placed or removed in the editor; the map file
		# then stores the complete resource list instead of regenerating it.
		# Maps that already have a resource table keep it on every save.
		self.resources_dirty = self.session.map_resources is not None

		# Metadata stored in the map file (players_recommended, RandomTrees, ...).
		# Existing keys are preserved on save, even ones the editor does not know.
		self.map_properties = dict(self.session.map_properties)

		self.log = logging.getLogger("gui")

	def _remove_unnecessary_objects(self):
		# Delete all ships.
		for ship in (ship for ship in self.world.ships):
			RemoveUnit(ship).execute(self.session)

	def _center_view(self):
		min_x = min(list(zip(*self.world.full_map.keys(), strict=True))[0])
		max_x = max(list(zip(*self.world.full_map.keys(), strict=True))[0])
		min_y = min(list(zip(*self.world.full_map.keys(), strict=True))[1])
		max_y = max(list(zip(*self.world.full_map.keys(), strict=True))[1])
		self.session.view.center((min_x + max_x) // 2, (min_y + max_y) // 2)

	def _iter_islands(self):
		ground = {}
		for coords, tile in self.world.full_map.items():
			if tile.id <= 0:
				continue
			ground[coords] = None

		moves = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

		n = 0
		for coords in sorted(ground.keys()):
			if ground[coords] is not None:
				continue

			coords_list = [coords]
			ground[coords] = n
			queue = deque([coords])
			while queue:
				x, y = queue.popleft()
				for dx, dy in moves:
					coords2 = (x + dx, y + dy)
					if coords2 in ground and ground[coords2] is None:
						ground[coords2] = n
						queue.append(coords2)
						coords_list.append(coords2)
			yield (n, coords_list)
			n += 1

	def save_map(self, path, prefix, metadata=None):
		map_file = os.path.join(path, prefix + '.sqlite')
		if os.path.exists(map_file):
			os.unlink(map_file) # the process relies on having an empty file

		db = DbReader(map_file)
		with open('content/map-template.sql') as map_template:
			db.execute_script(map_template.read())

		properties = dict(self.map_properties)
		for name, value in (metadata or {}).items():
			if name == mapmetadata.PLAYERS_RECOMMENDED:
				normalized = mapmetadata.normalize_players_recommended(value)
				if normalized is None:
					self.log.warning("Ignoring invalid %s value: %r", name, value)
					continue
				properties[name] = normalized
			elif value is not None:
				properties[name] = value

		save_successful = True
		try:
			db('BEGIN')
			for island_id, coords_list in self._iter_islands():
				for x, y in coords_list:
					tile = self.world.full_map[(x, y)]
					db('INSERT INTO ground VALUES(?, ?, ?, ?, ?, ?)', island_id, x, y, tile.id, tile.shape, tile.rotation)
			for name, value in properties.items():
				db('INSERT INTO properties VALUES(?, ?)', name, str(value))
			if self.resources_dirty:
				for (type_id, x, y, rotation) in self._iter_resource_buildings():
					db('INSERT INTO resource VALUES(?, ?, ?, ?)', type_id, x, y, rotation)
			db('COMMIT')
			self.map_properties = properties
			self.resources_dirty = False
		except sqlite3.Error as e:
			self.log.debug(f'Error: {e.args[0]}')
			save_successful = False
		finally:
			db.close()

		return save_successful

	def _get_resource_build(self, building_id, coords):
		"""Returns (owner, building class, build position) or None if not placeable."""
		tile = self.world.full_map.get(coords)
		if tile is None or tile.object is not None:
			return None

		if building_id == BUILDINGS.FISH_DEPOSIT:
			if not tile.is_water:
				return None
			owner = self.world
		else:
			owner = self.world.get_island(Point(*coords))
			if owner is None:
				return None

		building_class = Entities.buildings[building_id]
		build_position = building_class.check_build(self.session, Point(*coords), check_settlement=False)
		if not build_position.buildable:
			return None
		return owner, building_class, build_position

	def can_place_resource(self, building_id, coords):
		"""Returns whether a resource could be placed at coords."""
		return self._get_resource_build(building_id, coords) is not None

	def place_resource(self, building_id, coords):
		"""Place a resource building at coords. Returns True if it was placed."""
		build = self._get_resource_build(building_id, coords)
		if build is None:
			return False

		owner, building_class, build_position = build
		origin = build_position.position.origin
		Build(building_class, origin.x, origin.y, owner, build_position.rotation,
		      ownerless=True)(issuer=None)
		self.resources_dirty = True
		return True

	def remove_resource(self, coords):
		"""Remove the resource building at coords. Returns True if one was removed."""
		tile = self.world.full_map.get(coords)
		if tile is None or tile.object is None or tile.object.id not in NATURE_BUILDINGS:
			return False
		Tear(tile.object)(issuer=None)
		self.resources_dirty = True
		return True

	def repair_instances(self, coords_set):
		"""Reconcile the GROUND layer with full_map for the given coordinates.

		Removes stale/duplicate instances left by an earlier batch and recreates
		an instance when the tile has none. Cheap enough to run once per stroke.
		"""
		layer = self.session.view.layers[LAYERS.GROUND]
		instances_by_pos = {}
		for instance in layer.getInstances():
			position = instance.getLocation().getLayerCoordinates()
			instances_by_pos.setdefault((position.x, position.y), []).append(instance)

		for coords in coords_set:
			tile = self.world.full_map.get(coords)
			if tile is None:
				continue

			expected = getattr(tile, '_instance', None)
			instances = instances_by_pos.get(coords, [])

			if expected is None:
				for instance in instances:
					layer.deleteInstance(instance)
				continue

			keep = None
			for instance in instances:
				if instance.this == expected.this:
					keep = instance
				else:
					layer.deleteInstance(instance)
			if keep is None:
				tile.recreate_instance()

	def _iter_resource_buildings(self):
		"""Yield (type, x, y, rotation) for every nature building in the world."""
		buildings = list(self.world.buildings)
		for island in self.world.islands:
			buildings.extend(island.buildings)

		seen = set()
		for building in buildings:
			if building.id not in NATURE_BUILDINGS:
				continue
			origin = building.position.origin
			coords = (origin.x, origin.y)
			if coords in seen:
				continue
			seen.add(coords)
			yield (building.id, origin.x, origin.y, building.rotation)

	def _delete_tile_instance(self, old_tile):
		instance = old_tile._instance
		if instance is not None:
			layer = instance.getLocation().getLayer()
			layer.deleteInstance(instance)
			old_tile._instance = None

	def apply_tile_changes(self, changes):
		"""Apply a whole brush operation at once.

		Old instances are deleted immediately (the one-tick delay used to make
		replaced ground sparkle) and the camera is refreshed once per batch.
		"""
		if not changes:
			return

		changed_coords = []
		for coords, tile_details in changes.items():
			if coords not in self.world.full_map:
				continue

			old_tile = self.world.full_map[coords]
			if old_tile and old_tile.id != -1 and old_tile._instance:
				if (old_tile.id, old_tile.shape, old_tile.rotation) == tile_details:
					continue
				self._delete_tile_instance(old_tile)

			(ground_id, shape, rotation) = tile_details
			if ground_id != 0:
				ground = Entities.grounds[f'{ground_id:d}-{shape}'](self.session, *coords)
				ground.act(rotation)
				self.world.full_map[coords] = ground
			else:
				self.world.full_map[coords] = self.world.fake_tile_map[coords]
			self._update_island_map(self.world, coords, self.world.full_map[coords])
			changed_coords.append(coords)

		for coords in changed_coords:
			Minimap.update(coords)

		self._assign_pending_islands(self.world, changed_coords)

		if changed_coords:
			# update cam, that's necessary because of the static layer WATER
			self.session.view.cam.refresh()

	@staticmethod
	def _update_island_map(world, coords, new_tile):
		"""Keep island bookkeeping in sync when the editor replaces a tile.

		New land is assigned to an adjacent island; water is removed from the
		island it belonged to. Islands are not created or merged here.
		"""
		island_map = getattr(world, 'island_map', None)
		if island_map is None:
			return

		island = island_map.get(coords)
		if new_tile.id > 0:
			if island is None:
				x, y = coords
				for dx in (-1, 0, 1):
					for dy in (-1, 0, 1):
						if dx == 0 and dy == 0:
							continue
						island = island_map.get((x + dx, y + dy))
						if island is not None:
							break
					if island is not None:
						break
			if island is not None:
				island.ground_map[coords] = new_tile
				island_map[coords] = island
		elif island is not None:
			island.ground_map.pop(coords, None)
			island_map.pop(coords, None)

	@staticmethod
	def _assign_pending_islands(world, coords_list):
		"""Assign new land to islands, repeating until neighbours are linked.

		A tile in the middle of a freshly painted area may only find an island
		after its neighbours have been assigned, so one pass is not enough.
		"""
		island_map = getattr(world, 'island_map', None)
		if island_map is None:
			return

		pending = [coords for coords in coords_list
		           if world.full_map[coords].id > 0 and coords not in island_map]
		while pending:
			next_pending = []
			for coords in pending:
				WorldEditor._update_island_map(world, coords, world.full_map[coords])
				if coords not in island_map:
					next_pending.append(coords)
			if len(next_pending) == len(pending):
				break  # no progress possible, e.g. land with no adjacent island
			pending = next_pending

		for coords in pending:
			if coords not in island_map:
				WorldEditor._create_island_for(world, coords)

	@classmethod
	def _create_island_for(cls, world, coords):
		"""Create an Island for the land component at coords (editor only)."""
		from horizons.world.island import Island

		island_map = world.island_map
		component = set()
		queue = [coords]
		while queue:
			current = queue.pop()
			if current in component or current in island_map:
				continue
			tile = world.full_map.get(current)
			if tile is None or tile.id <= 0:
				continue
			component.add(current)
			x, y = current
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					if dx != 0 or dy != 0:
						queue.append((x + dx, y + dy))

		if not component:
			return None

		island = Island.from_ground_map(
			world.session, None, {coords: world.full_map[coords] for coords in component})
		world.islands.append(island)
		for coords in component:
			island_map[coords] = island
		return island

	def set_tile(self, coords, tile_details):
		self.apply_tile_changes({coords: tile_details})
