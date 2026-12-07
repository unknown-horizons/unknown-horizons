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

# Gutter (in pixels) extruded around every image in the generated atlases.
# Prevents bleeding from neighbouring tiles when the atlas is filtered or
# mipmapped.
ATLAS_GUTTER = 4


def mipmap_level_cap_for_gutter(gutter):
	"""Maximum useful mipmap level for the given gutter size."""
	if gutter <= 0:
		return 0
	return gutter.bit_length() - 1
