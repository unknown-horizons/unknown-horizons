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

"""Regression test: sliders must have a visible track background."""

from tests.gui import gui_test


@gui_test(timeout=60)
def test_sliders_have_visible_track(gui):
	gui.trigger('menu/settings_button')
	for name in ('volume_music', 'volume_effects', 'mousesensitivity'):
		widget = gui.find(f'settings_window/{name}')
		track = widget.real_widget.getBackgroundColor()
		assert track.a > 0 and track.r > 100, (
			f"{name} track background is not visible and light: "
			f"rgba({track.r}, {track.g}, {track.b}, {track.a})"
		)
	gui.trigger('settings_window/cancelButton')
