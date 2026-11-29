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

"""Regression test: a scrolled ScrollArea must hit-test its whole viewport."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_scrolled_list_hit_test(gui):
	gui.trigger('menu/settings_button')
	listbox = gui.find('settings_window/screen_resolution')
	area = listbox.parent
	real_area = area.real_widget

	max_scroll = real_area.getVerticalMaxScroll()
	assert max_scroll > 0, "resolution list must be scrollable"
	real_area.setVerticalScrollAmount(max_scroll)
	gui.run(seconds=0.2)

	height = real_area.getHeight()
	# Content is drawn at a negative Y offset once scrolled. Hit-testing in the
	# lower half of the viewport used to return None, so those rows were unclickable.
	for y in (height // 4, height // 2, height - 20):
		assert real_area.getWidgetAt(30, y) is not None, (
			f"ScrollArea did not hit-test its content at y={y} "
			f"(height={height}, scroll={real_area.getVerticalScrollAmount()})"
		)

	gui.trigger('settings_window/cancelButton')
