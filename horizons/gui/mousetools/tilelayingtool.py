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


from fife import fife

import horizons.globals
from horizons.constants import GROUND
from horizons.util.loaders.tilesetloader import TileSetLoader
from horizons.util.shapes import Circle, Point

from .navigationtool import NavigationTool


class TileLayingTool(NavigationTool):
	"""Tool to lay ground tiles."""
	HIGHLIGHT_COLOR = (0, 200, 90)

	tile_images = {} # type: dict[tuple[int, str, int], fife.SharedImagePointer]

	def __init__(self, session, tile_details):
		super().__init__(session)
		self.renderer = session.view.renderer['InstanceRenderer']
		self._grid_renderer = session.view.renderer['GridRenderer']
		self._grid_was_enabled = self._grid_renderer.isEnabled()
		self._grid_renderer.setEnabled(True)
		self._tile_details = (None, None, None)
		if tile_details[0] in [0, 2]:
			self._tile_details = GROUND.WATER
		elif tile_details[0] in [1, 5]:
			self._tile_details = GROUND.SHALLOW_WATER
		elif tile_details[0] in [6, 4]:
			self._tile_details = GROUND.SAND
		else:
			self._tile_details = GROUND.DEFAULT_LAND
		self._last_pos = None
		self._stroke_path = None
		self._set_cursor_image()

	def _set_cursor_image(self):
		"""Replace the cursor with an image of the selected tile."""
		# Deep water images are 640x320, far too large to use as a cursor.
		if self._tile_details[0] == 0:
			horizons.globals.fife.cursor.set(fife.NC_CROSS)
			return

		tile = tuple(self._tile_details)
		image = TileLayingTool.tile_images.get(tile)
		if not image:
			tile_sets = TileSetLoader.get_sets()

			ground_id, action_id, rotation = tile
			set_id = horizons.globals.db.get_random_tile_set(ground_id)
			filename = list(tile_sets[set_id][action_id][rotation].keys())[0]

			image = horizons.globals.fife.imagemanager.load(filename)
			TileLayingTool.tile_images[tile] = image

		# Anchor the preview at the west corner of the tile.
		horizons.globals.fife.cursor.set(image, 0, image.getHeight() // 2)

	def remove(self):
		self._remove_coloring()
		self._last_pos = None
		self._stroke_path = None
		self.session.world_editor.intermediate_map.cancel_stroke()
		self._grid_renderer.setEnabled(self._grid_was_enabled)
		horizons.globals.fife.set_cursor_image('default')
		super().remove()

	def on_escape(self):
		self._stroke_path = None
		self.session.world_editor.intermediate_map.cancel_stroke()
		self.session.ingame_gui.set_cursor()

	def mouseMoved(self, evt):
		if evt.isConsumedByWidgets():
			self._remove_coloring()
		else:
			self.update_coloring(evt)

	def _place_tile(self, coords):
		self._place_tiles([coords])

	def _place_tiles(self, coords_list):
		"""Place the brush at every position in coords_list as one operation."""
		if self._stroke_path is not None:
			self._stroke_path.extend(coords_list)
		brush_cells = set()
		for coords in coords_list:
			brush = Circle(Point(*coords), self.session.world_editor.brush_size - 1)
			brush_cells.update(brush.tuple_iter())
		self._grow_map_if_needed(brush_cells)
		self.session.world_editor.intermediate_map.set_south_east_corner(brush_cells, self._tile_details)

	def _grow_map_if_needed(self, brush_cells):
		"""Extend the editor canvas when the brush reaches its edge."""
		if not brush_cells:
			return
		world = self.session.world
		editor = self.session.world_editor
		margin = 2
		step = 10

		min_x = min(x for (x, y) in brush_cells)
		max_x = max(x for (x, y) in brush_cells)
		min_y = min(y for (x, y) in brush_cells)
		max_y = max(y for (x, y) in brush_cells)

		new_min_x = world.min_x - step if min_x <= world.min_x + margin else world.min_x
		new_max_x = world.max_x + step if max_x >= world.max_x - margin else world.max_x
		new_min_y = world.min_y - step if min_y <= world.min_y + margin else world.min_y
		new_max_y = world.max_y + step if max_y >= world.max_y - margin else world.max_y

		if (new_min_x, new_min_y, new_max_x, new_max_y) != (
				world.min_x, world.min_y, world.max_x, world.max_y):
			editor.resize_map(new_min_x, new_min_y, new_max_x, new_max_y)

	@staticmethod
	def _line_coords(start, end):
		"""All integer positions on the straight line from start to end, inclusive."""
		(x0, y0), (x1, y1) = start, end
		dx, dy = abs(x1 - x0), abs(y1 - y0)
		sx = 1 if x0 < x1 else -1
		sy = 1 if y0 < y1 else -1
		err = dx - dy
		result = []
		x, y = x0, y0
		while True:
			result.append((x, y))
			if (x, y) == (x1, y1):
				return result
			e2 = 2 * err
			if e2 > -dy:
				err -= dy
				x += sx
			if e2 < dx:
				err += dx
				y += sy

	def get_world_location(self, evt):
		screenpoint = self._get_screenpoint(evt)
		mapcoords = self.session.view.cam.toMapCoordinates(screenpoint, False)
		# +0.5 picks the nearest lattice corner instead of the tile containing the point;
		# the tile tool edits corner heights, so a corner is what it needs.
		return self._round_map_coords(mapcoords.x + 0.5, mapcoords.y + 0.5)

	def mousePressed(self, evt):
		if evt.getButton() == fife.MouseEvent.LEFT and not evt.isConsumedByWidgets():
			self.session.world_editor.intermediate_map.begin_stroke()
			self._stroke_path = []
			coords = self.get_world_location(evt).to_tuple()
			self._last_pos = coords
			self._place_tile(coords)
			evt.consume()
		elif evt.getButton() == fife.MouseEvent.RIGHT:
			self.on_escape()
			evt.consume()
		else:
			super().mouseClicked(evt)

	def mouseDragged(self, evt):
		"""Allow placing tiles continuously while moving the mouse."""
		if evt.getButton() == fife.MouseEvent.LEFT:
			coords = self.get_world_location(evt).to_tuple()
			if self._last_pos is None:
				self._place_tile(coords)
			elif coords != self._last_pos:
				# a fast mouse can jump several cells between two events, so
				# fill the line to avoid leaving isolated tiles behind
				self._place_tiles(self._line_coords(self._last_pos, coords))
			self._last_pos = coords
			self.update_coloring(evt)
			evt.consume()

	def mouseReleased(self, evt):
		if evt.getButton() == fife.MouseEvent.LEFT:
			self._last_pos = None
			path = self._stroke_path
			self._stroke_path = None
			self.session.world_editor.intermediate_map.finish_stroke(path)
		super().mouseReleased(evt)

	def update_coloring(self, evt):
		self._remove_coloring()
		self._add_coloring(self.get_world_location(evt).to_tuple())

	def _affected_tiles(self, pos):
		"""Return the deduplicated tiles touched by the brush corners at pos."""
		brush = Circle(Point(*pos), self.session.world_editor.brush_size - 1)
		tiles = set()
		for corner in brush.tuple_iter():
			x, y = corner
			# A corner is shared by four tiles: c, c-(1,0), c-(0,1), c-(1,1).
			tiles.update(((x, y), (x - 1, y), (x, y - 1), (x - 1, y - 1)))
		return tiles

	def _add_coloring(self, pos):
		for p in self._affected_tiles(pos):
			if p not in self.session.world.full_map:
				continue

			tile = self.session.world.full_map[p]
			if hasattr(tile, '_instance'):
				self.renderer.addColored(tile._instance, *self.HIGHLIGHT_COLOR)

	def _remove_coloring(self):
		self.renderer.removeAllColored()
