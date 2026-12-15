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

import os

from fife import fife

import horizons.globals
from horizons.constants import EDITOR, GROUND, PATHS
from tests.gui import gui_test

editor_test = gui_test(additional_cmdline=["--edit-map", "development"])


@editor_test
def test_place_tiles(gui):
	"""Place different tiles with different tile sizes."""

	gui.trigger('editor_settings/water')
	gui.cursor_click(27, 36, 'left')
	gui.cursor_click(27, 37, 'left')
	gui.cursor_click(27, 38, 'left')

	gui.find('editor_settings/brush_size_slider').slide(2)
	gui.trigger('editor_settings/sand')
	gui.cursor_click(34, 34, 'left')

	gui.find('editor_settings/brush_size_slider').slide(3)
	gui.trigger('editor_settings/default_land')
	gui.cursor_click(34, 27, 'left')

	# Map edge and largest brush size
	gui.find('editor_settings/brush_size_slider').slide(EDITOR.MAX_BRUSH_SIZE)
	gui.cursor_click(-8, 78, 'left')


@editor_test
def test_tool_switch_restores_cursor_scale(gui):
	"""Switching tools restores the user-configured cursor scale."""

	horizons.globals.fife.engine_settings.setCursorScale(2.0)
	horizons.globals.fife.cursor.setScale(0.5)

	gui.trigger('editor_settings/default_land')

	assert horizons.globals.fife.cursor.getScale() == 2.0


@editor_test
def test_corner_highlight_covers_four_tiles(gui):
	"""The tile tool edits terrain corners, so one corner affects four tiles."""

	gui.trigger('editor_settings/default_land')

	assert gui.cursor._affected_tiles((20, 20)) == {(20, 20), (19, 20), (20, 19), (19, 19)}


@editor_test
def test_grid_active_only_with_tile_tool(gui):
	"""The grid helps while placing tiles and is restored on tool switch."""

	grid = gui.session.view.renderer['GridRenderer']
	assert not grid.isEnabled()

	gui.trigger('editor_settings/default_land')
	assert grid.isEnabled()

	gui.cursor_click(30, 30, 'right')
	assert not grid.isEnabled()


@editor_test
def test_water_cursor_is_visible(gui):
	"""Deep water has no usable preview image, so show a native crosshair."""

	gui.trigger('editor_settings/water')

	cursor = horizons.globals.fife.cursor
	assert cursor.getType() == fife.CURSOR_NATIVE
	assert cursor.getId() == fife.NC_CROSS


@editor_test
def test_tile_preview_hotspot_is_west_anchor(gui):
	"""The tile preview is anchored at its west corner, not its top-left."""

	gui.trigger('editor_settings/default_land')

	cursor = horizons.globals.fife.cursor
	img = cursor.getImage()
	assert img.getHeight() == 64
	assert cursor.getEffectiveHotspot() == (0, img.getHeight() // 2)


@editor_test
def test_save_map(gui):
	"""Save a map in the editor."""

	# FIXME escape doesn't work
	#gui.press_key(gui.Key.ESCAPE)
	gui.trigger('mainhud/gameMenuButton')

	def func1():
		gui.find('savegamefile').write('test_map')
		gui.trigger('load_game_window/okButton')

	with gui.handler(func1):
		gui.trigger('menu/button_images/savegameButton')

	assert os.path.exists(os.path.join(PATHS.USER_MAPS_DIR, "test_map.sqlite"))


@editor_test
def test_drag_mouse(gui):
	"""Test that tiles are placed while dragging the mouse."""
	# TODO This is a really simple demonstration of mouse drag support in tests.
	# TODO We should add better tests to show that the tile algorithm really works.

	gui.trigger('editor_settings/water')
	gui.cursor_drag((30, 30), (30, 37), 'left')

	# quick check if the mouse drag had any effect on the map
	for y in range(30, 36):
		tile = gui.session.world.full_map[(30, y)]
		assert (tile.id, tile.shape, tile.rotation) == GROUND.DEEP_WATER_SOUTH


@editor_test
def test_drag_land(gui):
	"""Drawing land continuously must keep the terrain consistent."""

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)
	for start, end in [((20, 20), (60, 20)), ((60, 20), (60, 50)),
	                   ((60, 50), (20, 50)), ((20, 50), (20, 25)), ((20, 25), (45, 40))]:
		gui.cursor_drag(start, end, 'left')

	imap = gui.session.world_editor.intermediate_map
	for (x, y) in imap._map:
		block = [imap._map.get((x + dx, y + dy)) for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))]
		if any(value is None for value in block):
			continue
		assert min(block) >= 0, ((x, y), block)
		assert max(block) - min(block) <= 1, ((x, y), block)
		assert not (block[0] == block[3] and block[1] == block[2] and block[0] != block[1]), ((x, y), block)


@editor_test
def test_fast_drag_leaves_no_gaps(gui):
	"""A single drag event that jumps several cells must draw a connected line."""

	# the padding outside the island is guaranteed to be water
	start = (-5, 20)
	end = (-5, 40)

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(1)

	imap = gui.session.world_editor.intermediate_map
	x, y0 = imap._get_intermediate_coords(start)
	_, y1 = imap._get_intermediate_coords(end)
	assert all(imap._map[(x, y)] < 3 for y in range(y0, y1 + 1))

	gui.cursor_move(*start)
	gui.cursor_press_button(*start, 'left')
	# one drag event twenty cells away, like a fast mouse movement
	gui.cursor.mouseDragged(gui._make_mouse_event(*end, 'left'))
	gui.cursor_release_button(*end, 'left')

	column = [imap._map[(x, y)] for y in range(y0, y1 + 1)]
	assert column == [3] * len(column), column


@editor_test
def test_save_dialog_metadata_roundtrip(gui):
	"""Metadata entered in the save dialog is written to the saved map."""
	import sqlite3
	import tempfile

	from horizons.gui.modules import SelectSavegameDialog

	world_editor = gui.session.world_editor
	world_editor.map_properties = {'players_recommended': '1', 'RandomTrees': '0'}

	dialog = SelectSavegameDialog('editor-save', gui.session.ingame_gui.windows,
	                              world_editor.map_properties)
	assert dialog.get_map_metadata() == {'players_recommended': '1'}

	dialog._players_recommended.text = '3'
	metadata = dialog.get_map_metadata()
	assert metadata == {'players_recommended': '3'}

	path = tempfile.mkdtemp()
	assert world_editor.save_map(path, 'metadata-test', metadata)

	db = sqlite3.connect(os.path.join(path, 'metadata-test.sqlite'))
	try:
		properties = dict(db.execute('SELECT name, value FROM properties'))
	finally:
		db.close()
	assert properties['players_recommended'] == '3'
	# untouched keys from the map file are preserved
	assert properties['RandomTrees'] == '0'
	dialog._gui.hide()


@editor_test
def test_save_dialog_rejects_invalid_players(gui):
	from horizons.gui.modules import SelectSavegameDialog

	dialog = SelectSavegameDialog('editor-save', gui.session.ingame_gui.windows, {})
	dialog._players_recommended.text = 'many'

	assert dialog.validate_map_metadata() is not None
	assert dialog.get_map_metadata() == {}
	dialog._gui.hide()


@editor_test
def test_replaced_tile_instance_is_deleted_immediately(gui):
	"""Replacing ground must not leave the old instance visible for a tick."""
	gui.trigger('editor_settings/default_land')
	gui.cursor_click(30, 30, 'left')
	old_tile = gui.session.world.full_map[(30, 30)]

	gui.trigger('editor_settings/water')
	gui.cursor_click(30, 30, 'left')

	assert old_tile._instance is None
	new_tile = gui.session.world.full_map[(30, 30)]
	assert new_tile is not old_tile
	assert new_tile._instance is not None


@editor_test
def test_brush_operation_refreshes_camera_once(gui):
	"""A whole brush operation is applied as one batch."""
	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)

	cam = gui.session.view.cam
	calls = []
	original_refresh = cam.refresh

	def counting_refresh():
		calls.append(1)
		original_refresh()

	cam.refresh = counting_refresh
	try:
		gui.cursor_click(30, 30, 'left')
	finally:
		cam.refresh = original_refresh

	assert len(calls) == 1


@editor_test
def test_brush_slider_updates_brush_size(gui):
	gui.find('editor_settings/brush_size_slider').slide(EDITOR.MAX_BRUSH_SIZE)

	assert gui.session.world_editor.brush_size == EDITOR.MAX_BRUSH_SIZE
	assert gui.find('editor_settings/brush_size_value').text == str(EDITOR.MAX_BRUSH_SIZE)


@editor_test
def test_max_brush_paints_consistent_terrain(gui):
	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(EDITOR.MAX_BRUSH_SIZE)
	gui.cursor_click(40, 40, 'left')

	imap = gui.session.world_editor.intermediate_map
	for (x, y) in imap._map:
		block = [imap._map.get((x + dx, y + dy)) for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))]
		if any(value is None for value in block):
			continue
		assert min(block) >= 0, ((x, y), block)
		assert max(block) - min(block) <= 1, ((x, y), block)
		assert not (block[0] == block[3] and block[1] == block[2] and block[0] != block[1]), ((x, y), block)
