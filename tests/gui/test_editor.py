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


@editor_test
def test_place_remove_and_save_resource(gui):
	"""A resource placed in the editor is persisted and can be removed."""
	import sqlite3
	import tempfile

	from horizons.constants import BUILDINGS

	world = gui.session.world

	def find_grass():
		for (x, y), tile in world.full_map.items():
			if tile.id != GROUND.DEFAULT_LAND[0] or tile.object is not None:
				continue
			neighbours = [world.full_map.get((x + dx, y + dy))
			              for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
			if all(t is not None and t.id == GROUND.DEFAULT_LAND[0] for t in neighbours):
				return (x, y)
		return None

	coords = find_grass()
	assert coords is not None

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	gui.cursor_click(*coords, 'left')

	building = world.full_map[coords].object
	assert building is not None
	assert building.id == BUILDINGS.TREE

	path = tempfile.mkdtemp()
	assert gui.session.world_editor.save_map(path, 'resource-test')
	db = sqlite3.connect(os.path.join(path, 'resource-test.sqlite'))
	try:
		resources = set(db.execute('SELECT type, x, y FROM resource'))
	finally:
		db.close()
	assert (BUILDINGS.TREE, coords[0], coords[1]) in resources

	gui.cursor_click(*coords, 'right')
	assert world.full_map[coords].object is None


@editor_test
def test_real_click_places_tree(gui):
	"""A real screen click must target the tile under the cursor."""
	from horizons.constants import BUILDINGS

	world = gui.session.world
	screen_width = horizons.globals.fife.engine_settings.getScreenWidth()
	screen_height = horizons.globals.fife.engine_settings.getScreenHeight()

	def find_grass():
		for (x, y), tile in world.full_map.items():
			if tile.id != GROUND.DEFAULT_LAND[0] or tile.object is not None:
				continue
			neighbours = [world.full_map.get((x + dx, y + dy))
			              for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
			if not all(t is not None and t.id == GROUND.DEFAULT_LAND[0] for t in neighbours):
				continue
			screen = gui.session.view.cam.toScreenCoordinates(
				fife.ExactModelCoordinate(x + 0.5, y + 0.5))
			# keep the click inside the viewport and away from the right-side panel
			if 20 < screen.x < screen_width - 300 and 20 < screen.y < screen_height - 20:
				return (x, y), screen
		return None, None

	coords, screen = find_grass()
	assert coords is not None
	assert gui.session.world_editor.can_place_resource(BUILDINGS.TREE, coords), coords

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')

	gui.cursor_map_coords.disable()
	try:
		gui.cursor_press_button(int(screen.x), int(screen.y), 'left')
		gui.cursor_release_button(int(screen.x), int(screen.y), 'left')
	finally:
		gui.cursor_map_coords.enable()

	assert world.full_map[coords].object is not None


@editor_test
def test_place_tree_after_terrain_edit(gui):
	"""Terrain edits keep island bookkeeping usable for resource placement."""
	from horizons.constants import BUILDINGS

	world = gui.session.world
	coords = None
	for (x, y), tile in world.full_map.items():
		if tile.id != GROUND.DEFAULT_LAND[0] or tile.object is not None:
			continue
		if all(world.full_map.get((x + dx, y + dy)) is not None and
		       world.full_map[(x + dx, y + dy)].id == GROUND.DEFAULT_LAND[0]
		       for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
			coords = (x, y)
			break
	assert coords is not None

	gui.trigger('editor_settings/water')
	gui.find('editor_settings/brush_size_slider').slide(3)
	gui.cursor_click(*coords, 'left')

	gui.trigger('editor_settings/default_land')
	gui.cursor_click(*coords, 'left')

	assert world.full_map[coords].id == GROUND.DEFAULT_LAND[0], world.full_map[coords].id

	from horizons.util.shapes import Point
	island = world.get_island(Point(*coords))
	assert island is not None
	assert gui.session.world_editor.can_place_resource(BUILDINGS.TREE, coords), (
		island, world.full_map[coords].classes)

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	gui.cursor_click(*coords, 'left')

	assert world.full_map[coords].object is not None
	assert world.full_map[coords].object.id == BUILDINGS.TREE


@editor_test
def test_g_key_toggles_grid(gui):
	grid = gui.session.view.renderer['GridRenderer']
	before = grid.isEnabled()

	gui.press_key(gui.Key.G)
	assert grid.isEnabled() is not before

	gui.press_key(gui.Key.G)
	assert grid.isEnabled() is before


@editor_test
def test_place_tree_on_painted_water(gui):
	"""Grass painted next to an island must be usable for resource placement."""
	from horizons.constants import BUILDINGS

	world = gui.session.world
	coords = None
	for (x, y), tile in world.full_map.items():
		if tile.id > 0:
			continue
		neighbours = [world.full_map.get((x + dx, y + dy))
		              for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
		if any(t is not None and t.id > 0 for t in neighbours):
			coords = (x, y)
			break
	assert coords is not None

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)
	gui.cursor_click(*coords, 'left')

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	gui.cursor_click(*coords, 'left')

	assert world.full_map[coords].object is not None
	assert world.full_map[coords].object.id == BUILDINGS.TREE


@editor_test
def test_place_tree_on_new_island(gui):
	"""Land painted in open water gets an island and can carry resources."""
	from horizons.constants import BUILDINGS
	from horizons.util.shapes import Point

	world = gui.session.world
	coords = None
	for (x, y), tile in world.full_map.items():
		if tile.id > 0:
			continue
		if not (world.min_x + 8 < x < world.max_x - 8 and world.min_y + 8 < y < world.max_y - 8):
			continue
		if any(world.full_map.get((x + dx, y + dy)) is not None and
		       world.full_map[(x + dx, y + dy)].id > 0
		       for dx in range(-5, 6) for dy in range(-5, 6)):
			continue
		coords = (x, y)
		break
	assert coords is not None

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(5)
	gui.cursor_click(*coords, 'left')

	assert world.get_island(Point(*coords)) is not None

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	gui.cursor_click(*coords, 'left')

	assert world.full_map[coords].object is not None
	assert world.full_map[coords].object.id == BUILDINGS.TREE


@editor_test
def test_resource_stress_on_new_island(gui):
	"""Placing, removing and ticking resources on a painted island must not crash."""
	from horizons.util.shapes import Point

	world = gui.session.world
	coords = None
	for (x, y), tile in world.full_map.items():
		if tile.id > 0:
			continue
		if not (world.min_x + 8 < x < world.max_x - 8 and world.min_y + 8 < y < world.max_y - 8):
			continue
		if any(world.full_map.get((x + dx, y + dy)) is not None and
		       world.full_map[(x + dx, y + dy)].id > 0
		       for dx in range(-8, 9) for dy in range(-8, 9)):
			continue
		coords = (x, y)
		break
	assert coords is not None

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(6)
	gui.cursor_click(*coords, 'left')

	island = world.get_island(Point(*coords))
	assert island is not None

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	for dx in range(-3, 4):
		for dy in range(-3, 4):
			gui.cursor_click(coords[0] + dx, coords[1] + dy, 'left')

	gui.run(seconds=1)
	island.check_wild_animal_population()

	gui.cursor_click(*coords, 'right')
	gui.run(seconds=1)


@editor_test
def test_drawing_a_ring_fills_its_interior(gui):
	"""Painting an island outline must close the water holes inside it."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)
	for angle in range(0, 360, 15):
		x = int(round(30 + 8 * math.cos(math.radians(angle))))
		y = int(round(30 + 8 * math.sin(math.radians(angle))))
		gui.cursor_click(x, y, 'left')

	imap = gui.session.world_editor.intermediate_map
	cx, cy = imap._get_intermediate_coords((30, 30))
	for dx in range(-3, 4):
		for dy in range(-3, 4):
			assert imap._map[(cx + dx, cy + dy)] == 3, ((dx, dy), imap._map[(cx + dx, cy + dy)])


@editor_test
def test_ring_drawn_by_dragging_has_no_interior_holes(gui):
	"""Dragging a full circle must not leave water holes inside the island."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)

	points = [(int(round(40 + 20 * math.cos(math.radians(a)))),
	           int(round(40 + 20 * math.sin(math.radians(a))))) for a in range(0, 361, 5)]
	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')

	world = gui.session.world
	for x in range(31, 50):
		for y in range(31, 50):
			if (x - 40) ** 2 + (y - 40) ** 2 <= 10 * 10:
				# 0/1 are water, 2/5 are water-to-land transitions
				assert not is_water_tile(world.full_map[(x, y)]), (
					(x, y), world.full_map[(x, y)].id)


EMPTY_MAP = os.path.join(os.path.dirname(__file__), 'ingame', 'fixtures', 'empty-map.sqlite')
water_editor_test = gui_test(additional_cmdline=["--edit-map", EMPTY_MAP])


@water_editor_test
def test_ring_on_water_with_small_brush(gui):
	"""A circle drawn on an all-water 150x150 map must be a connected island."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(2)

	points = [(int(round(30 * math.cos(math.radians(a)))),
	           int(round(30 * math.sin(math.radians(a))))) for a in range(0, 361, 5)]
	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')

	world = gui.session.world
	water = [(x, y) for x in range(-20, 21) for y in range(-20, 21)
	         if x * x + y * y <= 20 * 20 and is_water_tile(world.full_map[(x, y)])]
	assert not water, (len(water), water[:10])


@editor_test
def test_painting_at_edge_grows_map(gui):
	"""Painting at the canvas border must extend the editable map."""
	world = gui.session.world
	before = (world.min_x, world.min_y, world.max_x, world.max_y)
	middle_y = (world.min_y + world.max_y) // 2

	gui.trigger('editor_settings/default_land')
	gui.cursor_click(before[0], middle_y, 'left')

	assert world.min_x == before[0] - 10
	assert world.map_dimensions.left == world.min_x
	assert (world.min_x, middle_y) in world.full_map


@editor_test
def test_tree_tool_on_water_does_not_crash(gui):
	"""Hovering and clicking the tree tool on water must be a no-op."""
	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')

	water = next(coords for coords, tile in gui.session.world.full_map.items() if tile.id <= 0)
	gui.cursor_move(*water)
	gui.cursor_click(*water, 'left')


@editor_test
def test_tree_tool_hover_over_water_with_real_coords(gui):
	"""Hovering water with the real camera mapping must not crash."""
	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')

	width = horizons.globals.fife.engine_settings.getScreenWidth()
	height = horizons.globals.fife.engine_settings.getScreenHeight()
	gui.cursor_map_coords.disable()
	try:
		checked = 0
		for coords, tile in gui.session.world.full_map.items():
			if tile.id > 0:
				continue
			screen = gui.session.view.cam.toScreenCoordinates(
				fife.ExactModelCoordinate(coords[0], coords[1]))
			if not (0 <= screen.x < width - 300 and 0 <= screen.y < height):
				continue
			print('hover water', coords, int(screen.x), int(screen.y), flush=True)
			gui.cursor_move(int(screen.x), int(screen.y))
			checked += 1
			if checked >= 200:
				break
		assert checked > 0
	finally:
		gui.cursor_map_coords.enable()


@editor_test
def test_editor_does_not_spawn_wild_animals(gui):
	"""The editor must not run the wild animal simulation."""
	from horizons.util.shapes import Point

	world = gui.session.world
	coords = None
	for (x, y), tile in world.full_map.items():
		if tile.id > 0:
			continue
		if not (world.min_x + 8 < x < world.max_x - 8 and world.min_y + 8 < y < world.max_y - 8):
			continue
		if any(world.full_map.get((x + dx, y + dy)) is not None and
		       world.full_map[(x + dx, y + dy)].id > 0
		       for dx in range(-5, 6) for dy in range(-5, 6)):
			continue
		coords = (x, y)
		break
	assert coords is not None

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(5)
	gui.cursor_click(*coords, 'left')

	island = world.get_island(Point(*coords))
	assert island is not None

	gui.session.ingame_gui._settings_tab.show_tab(1)
	gui.trigger('editor_resources/tree')
	gui.cursor_click(*coords, 'left')
	assert world.full_map[coords].object is not None

	island.check_wild_animal_population()
	assert not island.wild_animals


@water_editor_test
def test_ring_with_gap_leaves_holes(gui):
	"""Reproduce: a nearly closed circle leaves water inside."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(2)

	# stop 30 degrees early, like a human missing the start point
	points = [(int(round(30 * math.cos(math.radians(a)))),
	           int(round(30 * math.sin(math.radians(a))))) for a in range(0, 330, 5)]
	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')

	world = gui.session.world
	water = [(x, y) for x in range(-20, 21) for y in range(-20, 21)
	         if x * x + y * y <= 20 * 20 and is_water_tile(world.full_map[(x, y)])]
	print('interior water tiles:', len(water), water[:10], flush=True)
	assert water


def is_water_tile(tile):
	"""Water-ish ground: deep/shallow water, their coast transitions and fake water."""
	return tile.id <= 0 or tile.id in (1, 2, 5)


@water_editor_test
def test_spiral_fill_leaves_holes(gui):
	"""Reproduce: filling a circle by spiralling leaves water holes."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)

	points = []
	for radius in range(30, 4, -4):
		for angle in range(0, 360, 5):
			points.append((int(round(radius * math.cos(math.radians(angle)))),
			               int(round(radius * math.sin(math.radians(angle))))))

	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')

	world = gui.session.world
	bare = [(x, y, world.full_map[(x, y)].id) for x in range(-25, 26) for y in range(-25, 26)
	        if x * x + y * y <= 20 * 20 and world.full_map[(x, y)].id != 3]
	print('spiral non-solid interior:', len(bare), bare[:15], flush=True)
	assert not bare, len(bare)


SMALL_MAP = os.path.join(os.path.dirname(__file__), 'ingame', 'fixtures', 'empty-map-50.sqlite')
small_editor_test = gui_test(additional_cmdline=["--edit-map", SMALL_MAP])


@small_editor_test
def test_ring_on_small_fresh_map(gui):
	"""A circle on a fresh 50x50 map must be a solid island."""
	import math

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)

	points = [(int(round(15 * math.cos(math.radians(a)))),
	           int(round(15 * math.sin(math.radians(a))))) for a in range(0, 361, 5)]
	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')

	world = gui.session.world
	bare = [(x, y, world.full_map[(x, y)].id) for x in range(-10, 11) for y in range(-10, 11)
	        if x * x + y * y <= 10 * 10 and world.full_map[(x, y)].id != 3]
	print('small fresh map non-solid interior:', len(bare), bare[:15], flush=True)
	assert not bare, len(bare)


@water_editor_test
def test_solid_grass_pixels_are_green(gui):
	"""Correlate the framebuffer with the corner field: solid tiles must be green."""
	import math

	from PIL import Image

	gui.trigger('editor_settings/default_land')
	gui.find('editor_settings/brush_size_slider').slide(3)

	points = []
	for radius in range(20, 2, -3):
		for angle in range(0, 360, 10):
			points.append((int(round(radius * math.cos(math.radians(angle)))),
			               int(round(radius * math.sin(math.radians(angle))))))
	gui.cursor_move(*points[0])
	gui.cursor_press_button(*points[0], 'left')
	for point in points[1:]:
		gui.cursor.mouseDragged(gui._make_mouse_event(*point, 'left'))
	gui.cursor_release_button(*points[-1], 'left')
	gui.run()

	path = '/tmp/opencode/editor-correlation.png'
	horizons.globals.fife.engine.getRenderBackend().captureScreen(path)
	image = Image.open(path).convert('RGB')

	world = gui.session.world
	cam = gui.session.view.cam
	width, height = image.size
	sampled = 0
	bad = []
	for (x, y), tile in world.full_map.items():
		ix = x - world.min_x
		iy = y - world.min_y
		block = [gui.session.world_editor.intermediate_map._map.get((ix + dx, iy + dy))
		         for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))]
		if any(value is None for value in block) or min(block) < 3:
			continue
		screen = cam.toScreenCoordinates(fife.ExactModelCoordinate(x + 0.5, y + 0.5))
		px, py = int(screen.x), int(screen.y)
		if not (0 <= px < width - 300 and 0 <= py < height):
			continue
		sampled += 1
		r, g, b = image.getpixel((px, py))
		if g < b or g < 60:
			bad.append(((x, y), (r, g, b)))
	assert sampled > 100, sampled
	assert not bad, (len(bad), bad[:10])
