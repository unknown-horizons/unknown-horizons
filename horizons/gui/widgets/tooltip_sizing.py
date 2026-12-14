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

import math


def center_tile_count(target, leading, trailing, center):
	"""Number of center tiles so that leading + n * center + trailing >= target."""
	return max(1, math.ceil(max(0, target - leading - trailing) / center))


def clamp_center_tiles(count, limit, leading, trailing, center):
	"""Reduce count until the tiled size fits into limit, if that is possible."""
	max_count = max(1, (limit - leading - trailing) // center)
	return min(count, max_count)


def fit_label_width(text_width, available_width, minimum_width, slack=0):
	"""Width for a wrapping label: text width plus slack, clamped to available space.

	A label whose width equals the measured text width still wraps the longest
	line, because its usable text area is a few pixels narrower. ``slack``
	absorbs that difference.
	"""
	return max(minimum_width, min(text_width + slack, available_width))
