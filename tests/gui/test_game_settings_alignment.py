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

"""Regression test: Game settings page alignment and right-edge consistency."""

from tests.gui import gui_test


def _right_edge(widget):
	x, _ = widget.real_widget.getAbsolutePosition()
	return x + widget.size[0]


@gui_test(timeout=60)
def test_game_settings_alignment(gui):
	gui.trigger('menu/settings_button')

	graphics_pane = gui.find('settings_window/graphics_left')
	monitor = gui.find('settings_window/display_select')
	graphics_x, _ = graphics_pane.real_widget.getAbsolutePosition()
	monitor_x, _ = monitor.real_widget.getAbsolutePosition()

	gui.trigger('settings_window/game_settings_left')
	gui.run(seconds=0.3)
	game_pane = gui.find('settings_window/game_left')
	slider = gui.find('settings_window/autosaveinterval')

	game_x, _ = game_pane.real_widget.getAbsolutePosition()
	slider_x, _ = slider.real_widget.getAbsolutePosition()
	graphics_gap = monitor_x - graphics_x
	game_gap = slider_x - game_x
	assert game_gap == graphics_gap, (
		f"Game page gap {game_gap}px does not match Graphics page gap {graphics_gap}px"
	)

	scroll_slider = gui.find('settings_window/scrollspeed')
	checkbox = gui.find('settings_window/uninterrupted_building')
	assert abs(_right_edge(scroll_slider) - _right_edge(checkbox)) <= 1, (
		f"slider ends at {_right_edge(scroll_slider)}, checkbox at {_right_edge(checkbox)}"
	)

	gui.trigger('settings_window/cancelButton')
