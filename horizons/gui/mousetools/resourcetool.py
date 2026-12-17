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

from fife import fife

import horizons.globals
from horizons.constants import BUILDINGS, LAYERS

from .navigationtool import NavigationTool


class ResourceTool(NavigationTool):
	"""Tool to place and remove resource deposits in the map editor."""

	PLACEABLE_COLOR = (0, 200, 90)
	BLOCKED_COLOR = (200, 0, 0)

	CURSOR_IMAGES = {
		BUILDINGS.TREE: 'content/gui/icons/editor/resources.png',
		BUILDINGS.FISH_DEPOSIT: 'content/gui/icons/resources/32/028.png',
		BUILDINGS.CLAY_DEPOSIT: 'content/gui/icons/resources/32/020.png',
		BUILDINGS.STONE_DEPOSIT: 'content/gui/icons/resources/32/051.png',
		BUILDINGS.MOUNTAIN: 'content/gui/icons/resources/32/051.png',
	}

	def __init__(self, session, building_id):
		super().__init__(session)
		self._building_id = building_id
		self._last_pos = None
		self._renderer = session.view.renderer['InstanceRenderer']
		self._set_cursor_image()

	def _set_cursor_image(self):
		path = self.CURSOR_IMAGES.get(self._building_id)
		if path is None:
			horizons.globals.fife.set_cursor_image('default')
			return
		image = horizons.globals.fife.imagemanager.load(path)
		horizons.globals.fife.cursor.set(image, 0, image.getHeight() // 2)

	def remove(self):
		self._remove_coloring()
		horizons.globals.fife.set_cursor_image('default')
		super().remove()

	def on_escape(self):
		self.session.ingame_gui.set_cursor()

	def _get_tile(self, evt):
		"""Returns the tile under the cursor (floored exact coordinates).

		Rounding to the nearest lattice corner (as the tile tool does) would
		target a neighbouring tile for half of the click area.
		"""
		pos = self.get_exact_world_location(evt)
		return (int(pos.x // 1), int(pos.y // 1))

	def mouseMoved(self, evt):
		if evt.isConsumedByWidgets():
			self._remove_coloring()
		else:
			self._update_coloring(evt)

	def _update_coloring(self, evt):
		self._remove_coloring()
		coords = self._get_tile(evt)
		tile = self.session.world.full_map.get(coords)
		if tile is None or getattr(tile, 'layer', None) != LAYERS.GROUND:
			return
		instance = getattr(tile, '_instance', None)
		if instance is None:
			return
		if self.session.world_editor.can_place_resource(self._building_id, coords):
			color = self.PLACEABLE_COLOR
		else:
			color = self.BLOCKED_COLOR
		self._renderer.addColored(instance, *color)

	def _remove_coloring(self):
		self._renderer.removeAllColored()

	def mousePressed(self, evt):
		if evt.isConsumedByWidgets():
			return
		coords = self._get_tile(evt)
		if evt.getButton() == fife.MouseEvent.LEFT:
			self._last_pos = coords
			self._place(coords)
			evt.consume()
		elif evt.getButton() == fife.MouseEvent.RIGHT:
			if not self._remove(coords):
				self.on_escape()
			evt.consume()

	def mouseDragged(self, evt):
		if evt.getButton() != fife.MouseEvent.LEFT:
			return
		coords = self._get_tile(evt)
		if coords != self._last_pos:
			self._last_pos = coords
			self._place(coords)
		evt.consume()

	def mouseReleased(self, evt):
		if evt.getButton() == fife.MouseEvent.LEFT:
			self._last_pos = None
		super().mouseReleased(evt)

	def _place(self, coords):
		self.session.world_editor.place_resource(self._building_id, coords)

	def _remove(self, coords):
		return self.session.world_editor.remove_resource(coords)
