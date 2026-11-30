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

"""Regression test: monitor names must not be cut off in the dropdown."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_monitor_dropdown_fits_names(gui):
	gui.trigger('menu/settings_button')
	listbox = gui.find('settings_window/display_select')
	area = listbox.parent
	real_area = area.real_widget
	font = listbox.real_widget.getFont()

	needed = max(font.getWidth(str(name)) for name in listbox.items)
	available = real_area.getWidth() - real_area.getScrollbarWidth()
	assert available >= needed, (
		f"monitor dropdown shows only {available}px of text, needs {needed}px "
		f"(items: {[str(n) for n in listbox.items]})"
	)

	gui.trigger('settings_window/cancelButton')
