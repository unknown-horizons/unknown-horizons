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

"""Regression test: the fullscreen checkbox sits beside its label."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_fullscreen_checkbox_beside_label(gui):
	gui.trigger('menu/settings_button')
	label = gui.find('settings_window/screen_fullscreen_text')
	checkbox = gui.find('settings_window/enable_fullscreen')
	lx, ly = label.real_widget.getAbsolutePosition()
	cx, cy = checkbox.real_widget.getAbsolutePosition()
	assert cx > lx + 50, f"checkbox x={cx} is not to the right of label x={lx}"
	assert abs(cy - ly) <= 4, f"checkbox y={cy} is not on the label row y={ly}"
	gui.trigger('settings_window/cancelButton')
