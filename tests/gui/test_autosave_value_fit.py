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

"""Regression test: the autosave interval value fits inside its row."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_autosave_interval_value_fits(gui):
	gui.trigger('menu/settings_button')
	gui.trigger('settings_window/game_settings_left')
	gui.run(seconds=0.3)

	value = gui.find('settings_window/autosaveinterval_value')
	row = value.parent
	vx, _ = value.real_widget.getAbsolutePosition()
	rx, _ = row.real_widget.getAbsolutePosition()
	assert vx + value.size[0] <= rx + row.size[0] - 2, (
		f"value ends at {vx + value.size[0]}, row at {rx + row.size[0]}"
	)
	gui.trigger('settings_window/cancelButton')
