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

from PIL import Image

import horizons.globals

# Importing generate_atlases replaces horizons.globals.fife with its own minimal
# DummyFife. Restore the conftest dummy right away (module level) so that later
# test modules collected in the same process are unaffected.
_fife = horizons.globals.fife
import horizons.engine.generate_atlases as ga  # noqa: E402

horizons.globals.fife = _fife

from horizons.util.loaders.atlasconfig import (  # noqa: E402
	ATLAS_GUTTER,
	mipmap_level_cap_for_gutter,
)


def test_gutter_cap_helper():
	assert mipmap_level_cap_for_gutter(0) == 0
	assert mipmap_level_cap_for_gutter(1) == 0
	assert mipmap_level_cap_for_gutter(2) == 1
	assert mipmap_level_cap_for_gutter(4) == 2
	assert mipmap_level_cap_for_gutter(8) == 3


def test_metadata_version_bumped():
	assert ga.AtlasGenerator.current_version == 2


def test_atlas_has_transparent_background_and_extruded_gutters(tmp_path, monkeypatch):
	monkeypatch.setattr(ga.PATHS, 'ATLAS_FILES_DIR', str(tmp_path))
	source = tmp_path / 'sprite.png'
	top_left = (10, 20, 30, 255)
	top_right = (40, 50, 60, 255)
	bottom_left = (70, 80, 90, 255)
	bottom_right = (100, 110, 120, 255)
	img = Image.new('RGBA', (2, 2))
	img.putpixel((0, 0), top_left)
	img.putpixel((1, 0), top_right)
	img.putpixel((0, 1), bottom_left)
	img.putpixel((1, 1), bottom_right)
	img.save(source)

	book = ga.AtlasBook(0, 16, gutter=ATLAS_GUTTER)
	assert book.add(2, 2, str(source))
	entry = book.location[str(source)]
	assert (entry.x, entry.y) == (ATLAS_GUTTER, ATLAS_GUTTER)
	assert (entry.alloc_x, entry.alloc_y) == (0, 0)
	book.save()

	atlas = Image.open(book.path).convert('RGBA')
	# content origin
	assert atlas.getpixel((4, 4)) == top_left
	assert atlas.getpixel((5, 5)) == bottom_right
	# left/right gutters mirror the content columns
	assert atlas.getpixel((0, 4)) == top_left
	assert atlas.getpixel((0, 5)) == bottom_left
	assert atlas.getpixel((9, 4)) == top_right
	assert atlas.getpixel((9, 5)) == bottom_right
	# top/bottom gutters mirror the content rows, corners included
	assert atlas.getpixel((4, 0)) == top_left
	assert atlas.getpixel((5, 0)) == top_right
	assert atlas.getpixel((0, 0)) == top_left
	assert atlas.getpixel((9, 0)) == top_right
	assert atlas.getpixel((4, 9)) == bottom_left
	assert atlas.getpixel((5, 9)) == bottom_right
	assert atlas.getpixel((0, 9)) == bottom_left
	assert atlas.getpixel((9, 9)) == bottom_right
	# transparent background
	assert atlas.getpixel((15, 15))[3] == 0


def test_padding_counts_against_page_size(tmp_path):
	source = tmp_path / 'sprite.png'
	Image.new('RGBA', (2, 2), (1, 2, 3, 255)).save(source)
	book = ga.AtlasBook(0, 10, gutter=4)
	assert book.add(2, 2, str(source))          # 2 + 8 == 10
	assert not book.add(2, 2, str(source))      # no room for another padded tile
