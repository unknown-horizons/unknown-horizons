from horizons.gui.widgets.tooltip_sizing import center_tile_count, clamp_center_tiles


def test_minimum_one_tile():
	assert center_tile_count(0, 12, 12, 40) == 1
	assert center_tile_count(24, 12, 12, 40) == 1


def test_exact_tile_boundaries():
	assert center_tile_count(24 + 40, 12, 12, 40) == 1
	assert center_tile_count(24 + 80, 12, 12, 40) == 2


def test_just_over_tile_boundary():
	assert center_tile_count(24 + 40 + 1, 12, 12, 40) == 2
	assert center_tile_count(24 + 80 + 1, 12, 12, 40) == 3


def test_clamp_to_limit():
	# A limit of 104 fits exactly two center tiles: 12 + 2 * 40 + 12
	assert clamp_center_tiles(5, 104, 12, 12, 40) == 2


def test_clamp_never_below_one_tile():
	# Degenerate limit, smaller than caps plus one tile: still one tile.
	assert clamp_center_tiles(5, 10, 12, 12, 40) == 1
