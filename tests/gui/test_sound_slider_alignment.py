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

"""Regression test: sound/mouse sliders end where the checkboxes do."""

from tests.gui import gui_test


def _right_edge(widget):
	x, _ = widget.real_widget.getAbsolutePosition()
	return x + widget.size[0]


@gui_test(timeout=60)
def test_sound_sliders_align_with_checkboxes(gui):
	gui.trigger('menu/settings_button')
	checkbox_right = _right_edge(gui.find('settings_window/enable_sound'))
	for name in ('volume_music', 'volume_effects', 'mousesensitivity'):
		slider_right = _right_edge(gui.find('settings_window/' + name))
		assert slider_right <= checkbox_right - 1, (
			f"{name} ends at {slider_right}, checkbox at {checkbox_right}"
		)
	gui.trigger('settings_window/cancelButton')
