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

from horizons.gui.widgets.tooltip_sizing import (
	center_tile_count,
	clamp_center_tiles,
	fit_label_width,
)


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


def test_fit_label_width_leaves_slack_for_the_longest_line():
	# Exactly the text width would wrap, because the label's text area is narrower.
	assert fit_label_width(108, 350, 40, slack=12) == 120


def test_fit_label_width_respects_minimum_and_available_width():
	assert fit_label_width(10, 350, 40, slack=12) == 40
	assert fit_label_width(400, 350, 40, slack=12) == 350
