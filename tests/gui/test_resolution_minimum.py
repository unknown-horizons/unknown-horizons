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

"""Regression test: the resolution list starts at 1024x768."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_resolution_list_minimum(gui):
	gui.trigger('menu/settings_button')
	items = [str(item) for item in gui.find('settings_window/screen_resolution').items]
	assert '800x600' not in items, items
	assert min(int(item.split('x')[0]) for item in items) >= 1024, items
	gui.trigger('settings_window/cancelButton')
